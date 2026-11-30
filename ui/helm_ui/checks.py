"""Trust status for reports: claims re-checks, drift and share checks (plans/helm-ui.md, task 1.4).

- **Claims:** claims-check's run_checks() per report, in one background worker with a few
  lanes (each Check is a subprocess; a large report has ~70). Cached in
  <output_dir>/.helm-ui/cache/claims/ by report hash + config path + config mtime. Per-row
  status words are claims-check's own: ok, wrong, refused, error, duplicate, unchecked.
  A report whose `Config:` isn't the config in force is never re-checked ("other config").
- **Drift:** drift-check's compare() over every report, in process (no subprocess), cached
  on all reports' mtimes and sizes.
- **Share:** share-check.py as a subprocess (it runs the checks.leak command source); every
  reason it prints is kept. A pass is stored with the file's sha256, and the Markdown is
  handed out for copying only while the file still has that hash. Private reports get no
  share action. The UI never edits a report.
- **Real-data rule (decision 2):** when the config reads real data (ctx.auto_checks is False),
  a GET never starts a check: it returns the last cached result with its time, and only
  POST /api/recheck... runs one. With test data, opening a report queues its checks.

The overall claims result matches claims-check.py's exit code: "ok" (exit 0) or "failing"
(exit 1); drift's matches drift-check.py's (without --strict). Writes only under .helm-ui/.
Standard library only.
"""

import collections
import datetime as dt
import hashlib
import threading

from . import reports
from .core import HttpError, load_script, route

claims_check = load_script("claims-check")
drift_check = load_script("drift-check")

AUDIENCES = ("leads", "manager")
FAILING = ("wrong", "refused", "error", "duplicate")
STATUS_WORDS = ("ok", "wrong", "refused", "error", "duplicate", "unchecked")
LANES = 3  # reports checked at once; each runs its rows one after another

_share_lock = threading.Lock()


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _name(rid):
    return hashlib.sha1(rid.encode("utf-8")).hexdigest()[:24]


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _config_mtime(ctx):
    try:
        return ctx.config_path.stat().st_mtime_ns
    except OSError:
        return None


# -- claims ---------------------------------------------------------------------

class Worker:
    """The claims worker for one server: a queue of report ids and LANES daemon threads.
    Opened reports go to the front; the browser's bulk queue goes to the back."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.cond = threading.Condition()
        self.todo = collections.deque()
        self.states = {}  # id -> "queued" | "checking"
        self.started = 0  # checks begun (tests use it to prove a GET started none)
        self.threads = []

    def submit(self, rid, front=False):
        with self.cond:
            if rid in self.states:
                if front and self.states[rid] == "queued" and rid in self.todo:
                    self.todo.remove(rid)
                    self.todo.appendleft(rid)
                return self.states[rid]
            self.states[rid] = "queued"
            (self.todo.appendleft if front else self.todo.append)(rid)
            while len(self.threads) < LANES:
                t = threading.Thread(target=self._loop, name=f"helm-claims-{len(self.threads)}", daemon=True)
                self.threads.append(t)
                t.start()
            self.cond.notify()
            return "queued"

    def state(self, rid):
        with self.cond:
            return self.states.get(rid)

    def busy(self):
        with self.cond:
            return len(self.states)

    def _loop(self):
        while True:
            with self.cond:
                while not self.todo:
                    self.cond.wait()
                rid = self.todo.popleft()
                self.states[rid] = "checking"
                self.started += 1
            try:
                run_claims(self.ctx, rid)
            except Exception:  # noqa: BLE001  one bad report must not stop the worker
                pass
            finally:
                with self.cond:
                    self.states.pop(rid, None)


_workers_lock = threading.Lock()


def worker(ctx, create=True):
    with _workers_lock:
        w = getattr(ctx, "_claims_worker", None)
        if w is None and create:
            w = Worker(ctx)
            ctx._claims_worker = w
        return w


def _claims_cache(rid):
    return f"cache/claims/{_name(rid)}.json"


def _row_records(results):
    rows = []
    for status, row, detail in results:
        rows.append({"line": row.get("line"), "fact_id": row.get("fact_id", ""), "value": row.get("value", ""),
                     "check": row.get("check", ""), "status": status,
                     "live": detail if status in ("ok", "wrong") else None,
                     "detail": "" if status in ("ok", "wrong") else detail})
    return rows


def _claims_record(ctx, rid, sha, mtime):
    """Run claims-check's run_checks() on one report now (in this thread) and return the record."""
    path = reports.report_path(ctx, rid)
    record = {"id": rid, "key": {"sha256": sha, "config_path": str(ctx.config_path), "config_mtime": mtime},
              "checked_at": now()}
    try:
        parsed, results = claims_check.run_checks(path, ctx.config_path)
    except claims_check.rp.ReportError as e:
        record.update({"result": "failing", "counts": {"error": 1}, "rows": [], "problems": [str(e)]})
        return record
    counts = {s: 0 for s in STATUS_WORDS}
    for status, _row, _detail in results:
        counts[status] = counts.get(status, 0) + 1
    problems = list(parsed["figures_problems"])
    counts["error"] += len(problems)
    failing = bool(problems) or any(counts.get(s) for s in FAILING)
    record.update({"result": "failing" if failing else "ok", "counts": counts, "rows": _row_records(results),
                   "problems": problems})
    return record


def run_claims(ctx, rid):
    """Re-check one report's figures and cache the result (the worker calls this)."""
    path = reports.report_path(ctx, rid)
    sha = _sha(path)
    record = _claims_record(ctx, rid, sha, _config_mtime(ctx))
    if _sha(path) != sha:
        record["stale"] = True  # the file changed while it was checked
    ctx.write_state(_claims_cache(rid), record)
    return record


def _runnable(entry_rows):
    return any(claims_check.check_command(r.get("check", ""))[0] for r in entry_rows if r.get("check"))


def claims_status(ctx, e, start=False, front=False):
    """The claims status of one index entry `e`.

    {state, result, checked_at, stale, counts, rows, problems, message}
    state: checked | queued | checking | not checked | stale | no figures | other config | unreadable
    result: "ok" / "failing" (claims-check.py's exit 0 / 1) or None when not known.
    `start` queues a re-check when the cache is missing or out of date, and only when the
    config reads test data (decision 2)."""
    out = {"state": None, "result": None, "checked_at": None, "stale": False, "counts": {}, "rows": [],
           "problems": [], "message": ""}
    if e.get("error"):
        out.update(state="unreadable", result="failing", problems=[e["error"]],
                   message="claims-check can't read this file")
        return out
    if not e["figures_found"]:
        out.update(state="no figures", result="ok", message="no Figures table - nothing to check")
        return out
    if not e["config_matches"]:
        out.update(state="other config",
                   message=(f"built with config '{e['config']}', not the one in force; its Checks are not re-run"
                            if e["config"] else "the header names no config; its Checks are not re-run"))
        return out
    key = {"sha256": e["sha256"], "config_path": str(ctx.config_path), "config_mtime": _config_mtime(ctx)}
    w = worker(ctx, create=False)
    running = w.state(e["id"]) if w else None
    cached = ctx.read_state(_claims_cache(e["id"]))
    current = bool(cached) and cached.get("key") == key and not cached.get("stale")
    if cached:
        out.update({k: cached.get(k) for k in ("result", "checked_at", "counts", "rows", "problems")})
        out["stale"] = not current
    if running:
        out["state"] = running
    elif current:
        out["state"] = "checked"
    elif not cached and not _runnable_rows(ctx, e):
        # no row has a Check that would run: work it out now, no subprocess (nothing to wait for)
        rec = _claims_record(ctx, e["id"], e["sha256"], key["config_mtime"])
        out.update({k: rec.get(k) for k in ("result", "checked_at", "counts", "rows", "problems")})
        out["state"] = "checked"
    elif start and ctx.auto_checks:
        out["state"] = worker(ctx).submit(e["id"], front=front)
    else:
        out["state"] = "stale" if cached else "not checked"
        if not ctx.auto_checks:
            out["message"] = "real data: checks run only when you press Re-check"
    return out


def _runnable_rows(ctx, e):
    try:
        parsed = claims_check.rp.read_report(reports.report_path(ctx, e["id"]))
    except (claims_check.rp.ReportError, HttpError):
        return False
    return _runnable(parsed["figures"])


def recheck(ctx, e):
    """Queue a re-check of one report, whatever its cache says (POST only)."""
    if not e["figures_found"]:
        raise HttpError(409, "no Figures table - nothing to check")
    if not e["config_matches"]:
        raise HttpError(409, "built with another config; its Checks are not re-run with this one")
    return worker(ctx).submit(e["id"], front=True)


# -- drift ------------------------------------------------------------------------

def drift_all(ctx, entries=None, compute=True):
    """{id: {result, contradictions, changes, problems}} for every report, from drift-check's
    compare(); cached on every file's mtime and size. With compute=False, the cache only."""
    entries = reports.index(ctx) if entries is None else entries
    sig = [[e["id"], e["mtime_ns"], e["size"]] for e in entries]
    cache = getattr(ctx, "_drift_cache", None)
    if cache and cache["signature"] == sig:
        return cache
    if not compute:
        disk = ctx.read_state("cache/drift.json")
        if disk and disk.get("signature") == sig:
            ctx._drift_cache = disk
            return disk
        return None
    with _workers_lock:
        lock = getattr(ctx, "_drift_lock", None) or threading.Lock()
        ctx._drift_lock = lock
    with lock:
        cache = getattr(ctx, "_drift_cache", None)
        if cache and cache["signature"] == sig:
            return cache
        out = {}
        for e in entries:
            out[e["id"]] = drift_one(ctx, e)
        cache = {"signature": sig, "checked_at": now(), "reports": out}
        ctx._drift_cache = cache
        try:
            ctx.write_state("cache/drift.json", cache)
        except OSError:
            pass
        return cache


def _hit(ctx, fact, this_value, earlier_value, path, as_of):
    try:
        rid = ctx.rel(path)
    except ValueError:
        rid = str(path)
    return {"fact_id": fact, "value": this_value, "earlier_value": earlier_value, "earlier_id": rid,
            "earlier_as_of": as_of}


def drift_one(ctx, e):
    try:
        path = reports.report_path(ctx, e["id"])
        contradictions, changes = drift_check.compare(path, ctx.output_dir)
    except drift_check.rp.ReportError as err:
        return {"result": "failing", "contradictions": [], "changes": [], "problems": [str(err)]}
    except HttpError:
        return {"result": "failing", "contradictions": [], "changes": [], "problems": ["file is gone"]}
    problems = list(e.get("figures_problems") or [])
    return {"result": "failing" if problems or contradictions else "ok",
            "contradictions": [_hit(ctx, *c) for c in contradictions],
            "changes": [_hit(ctx, *c) for c in changes], "problems": problems}


# -- share --------------------------------------------------------------------------

def _share_cache(rid, audience):
    return f"share/{_name(rid)}-{audience}.json"


def run_share(ctx, e, audience):
    """Run share-check.py <report> --share <audience> as a subprocess; store and return the record."""
    if audience not in AUDIENCES:
        raise HttpError(400, f"audience must be one of {', '.join(AUDIENCES)}")
    if not e["share_offered"]:
        raise HttpError(409, "private reports have no share action" if e["tier"] == "private"
                        else "only a report with a header can be share-checked")
    path = reports.report_path(ctx, e["id"])
    before = _sha(path)
    r = ctx.run_python(["scripts/share-check.py", str(path), "--share", audience])
    after = _sha(path)
    lines = (r.stdout or "").splitlines()
    reasons, leak = [], []
    for line in lines:
        s = line.strip()
        if s.startswith("FAIL"):
            reasons.append(s[4:].strip())
        elif line.startswith("        ") and s:
            leak.append(s)  # the leak check's own output, printed indented under it
    if r.returncode != 0 and not reasons:  # it stopped before its FAIL lines (unreadable file, bad config)
        said = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        reasons.append(said[-1] if said else f"share-check exited {r.returncode}")
    passed = r.returncode == 0 and before == after
    if before != after:
        reasons.append("the file changed while it was checked; check it again")
    record = {"id": e["id"], "audience": audience, "passed": passed, "exit_code": r.returncode,
              "reasons": reasons, "leak_output": leak, "output": (r.stdout or "") + (r.stderr or ""),
              "sha256": before, "checked_at": now()}
    with _share_lock:
        ctx.write_state(_share_cache(e["id"], audience), record)
    return _share_view(record, after)


def _share_view(record, current_sha):
    if not record:
        return None
    out = dict(record)
    out["current"] = record.get("sha256") == current_sha
    out["copy_allowed"] = bool(record.get("passed")) and out["current"]
    return out


def share_status(ctx, e):
    out = {"offered": e["share_offered"], "reason": "" if e["share_offered"] else
           ("private reports have no share action" if e["tier"] == "private" else "no report header")}
    for a in AUDIENCES:
        out[a] = _share_view(ctx.read_state(_share_cache(e["id"], a)), e["sha256"])
    return out


def share_text(ctx, e, audience):
    """The report's Markdown, only while it still matches a passed share-check for `audience`."""
    if audience not in AUDIENCES:
        raise HttpError(400, f"audience must be one of {', '.join(AUDIENCES)}")
    rec = ctx.read_state(_share_cache(e["id"], audience))
    path = reports.report_path(ctx, e["id"])
    raw = path.read_bytes()
    if not e["share_offered"] or not rec or not rec.get("passed") \
            or rec.get("sha256") != hashlib.sha256(raw).hexdigest():
        raise HttpError(409, f"no passing share-check for the {audience} on this version of the file")
    return raw.decode("utf-8-sig")


# -- for the browser and Home ------------------------------------------------------

def statuses(ctx, entries, start=False):
    """{id: {"claims": {state, result, checked_at, counts}, "drift": {result, contradictions, changes}}}
    for index entries. `start` (with test data only) queues reports whose claims aren't cached."""
    drift = drift_all(ctx, entries)
    out = {}
    for e in entries:
        c = claims_status(ctx, e, start=start)
        d = (drift["reports"].get(e["id"]) or {}) if drift else {}
        out[e["id"]] = {
            "claims": {k: c[k] for k in ("state", "result", "checked_at", "counts", "stale")},
            "drift": {"result": d.get("result"), "contradictions": len(d.get("contradictions") or []),
                      "changes": len(d.get("changes") or []), "checked_at": drift["checked_at"] if drift else None},
        }
    return out


def failing(ctx):
    """Reports whose claims or drift status is not clean, from the caches only: no check is
    started (Home's "Checks failing" panel). Drift is worked out in process if not cached
    (it runs nothing)."""
    entries = [e for e in reports.index(ctx) if e["is_report"]]
    drift = drift_all(ctx, entries)
    rows = []
    for e in entries:
        c = claims_status(ctx, e, start=False)
        d = drift["reports"].get(e["id"], {}) if drift else {}
        if c["result"] == "failing" or d.get("result") == "failing":
            rows.append({"id": e["id"], "title": e["title"], "skill": e["skill"], "as_of": e["as_of"],
                         "claims": {k: c[k] for k in ("state", "result", "checked_at", "counts")},
                         "drift": {"result": d.get("result"), "contradictions": len(d.get("contradictions") or []),
                                   "changes": len(d.get("changes") or [])}})
    return rows


# -- endpoints ----------------------------------------------------------------------

def _ids(ctx):
    return [e["id"] for e in reports.index(ctx)][:3]


def _entry(ctx, req):
    return reports.entry(ctx, req.params["id"])


@route("GET", r"/api/checks/(?P<id>.+)", examples=lambda ctx: [f"/api/checks/{i}" for i in _ids(ctx)])
def get_checks(ctx, req):
    e = _entry(ctx, req)
    entries = reports.index(ctx)
    drift = drift_all(ctx, entries)
    return {"id": e["id"], "auto_checks": ctx.auto_checks, "real_data": ctx.real_data,
            "config_matches": e["config_matches"],
            "claims": claims_status(ctx, e, start=ctx.auto_checks, front=True),
            "drift": dict(drift["reports"].get(e["id"]) or {}, checked_at=drift["checked_at"]),
            "share": share_status(ctx, e)}


@route("POST", r"/api/recheck/(?P<id>.+)")
def post_recheck(ctx, req):
    e = _entry(ctx, req)
    recheck(ctx, e)
    return {"id": e["id"], "claims": claims_status(ctx, e)}


@route("POST", r"/api/recheck")
def post_recheck_all(ctx, req):
    queued = 0
    for e in reports.index(ctx):
        if e["figures_found"] and e["config_matches"] and not e.get("error"):
            worker(ctx).submit(e["id"])
            queued += 1
    return {"queued": queued}


@route("POST", r"/api/share/(?P<id>.+)")
def post_share(ctx, req):
    e = _entry(ctx, req)
    return run_share(ctx, e, (req.json().get("audience") or "").strip())


@route("GET", r"/api/share-text/(?P<id>.+)")
def get_share_text(ctx, req):
    e = _entry(ctx, req)
    return {"id": e["id"], "audience": req.arg("audience"), "markdown": share_text(ctx, e, req.arg("audience"))}


@route("GET", r"/api/drift")
def get_drift(ctx, req):
    return drift_all(ctx)


@route("GET", r"/api/checks-summary")
def get_checks_summary(ctx, req):
    """Cache only: never starts a claims check (for Home)."""
    w = worker(ctx, create=False)
    return {"auto_checks": ctx.auto_checks, "failing": failing(ctx), "checking": w.busy() if w else 0}
