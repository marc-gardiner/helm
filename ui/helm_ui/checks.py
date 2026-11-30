"""Trust status for reports: claims re-checks, drift and share checks (plans/helm-ui.md, task 1.4).

- **Claims:** claims-check's run_checks() rules per report, in one background worker with a few
  lanes (each Check is a subprocess; a large report has ~70). Cached in
  <output_dir>/.helm-ui/cache/claims/ by report hash + config path + config mtime. Per-row
  status words are claims-check's own: ok, wrong, refused, error, duplicate, unchecked.
  A report whose `Config:` isn't the config in force is never re-checked ("other config").
  Before a Check runs, its arguments get the figure explorer's test (figures.outside_file),
  and network (UNC) and drive-relative paths are refused by their text, so opening a report
  can't make a script read a file outside the repo and output_dir or open a network
  connection. A refused Check shows as "refused" with the reason and never runs.
- **Drift:** drift-check's compare() rules applied in one pass over every .md under output_dir
  (each file read once, not once per report), in process (no subprocess), cached on every .md
  file's path, mtime and size. Home and the Reports screen share the one cache.
- **Share:** share-check.py as a subprocess (it runs the checks.leak command source); every
  reason it prints is kept. A pass is stored with the file's sha256 and the config's path and
  mtime, and the Markdown is handed out for copying only while the file still has that hash
  and the config is the one it passed under. Private reports get no share action. The UI
  never edits a report.
- **Real-data rule (decision 2):** when the config reads real data (ctx.auto_checks is False),
  a GET never starts a check: it returns the last cached result with its time, and only
  POST /api/recheck... runs one. With test data, opening a report queues its checks. The
  config is re-read when it changes (core.Context); a queued check nobody asked for is
  dropped once the config reads real data.

The overall claims result matches claims-check.py's exit code: "ok" (exit 0) or "failing"
(exit 1); drift's matches drift-check.py's (without --strict). Writes only under .helm-ui/.
Standard library only.
"""

import collections
import datetime as dt
import hashlib
import os
import re
import subprocess
import threading

from . import figures, reports
from .core import REPO, HttpError, load_script, route

claims_check = load_script("claims-check")
drift_check = load_script("drift-check")
rp = claims_check.rp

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


def config_key(ctx):
    """What a cached claims or share result is tied to besides the file: the config's path and mtime."""
    return {"config_path": str(ctx.config_path), "config_mtime": _config_mtime(ctx)}


# -- the argument test every Check passes before it runs ------------------------------

NETWORK_PATH = re.compile(r"^[\\/]{2}")  # \\host\share, //host/share, \\?\..., \\.\...
DRIVE_RELATIVE = re.compile(r"^[A-Za-z]:(?![\\/])")  # C:x or C: (relative to that drive's current folder)


def _values(arg):
    """The texts in one argument that could name a file: the argument and, for name=value, the value."""
    arg = str(arg)
    return [arg, arg.split("=", 1)[1]] if "=" in arg else [arg]


def argument_refusal(ctx, argv):
    """Why a Check's argument list (claims-check's check_command argv) must not run from the UI,
    or None. Network and drive-relative paths are refused by their text, before anything touches
    the filesystem (on Windows a UNC path opens an SMB connection). Then every argument gets the
    figure explorer's own test, figures.outside_file (a file outside the repo and output_dir)."""
    for arg in argv[2:]:
        for value in _values(arg):
            v = value.strip().strip("\"'")
            if NETWORK_PATH.match(v):
                return f"refused: '{value}' is a network or device path; the UI never opens one"
            if DRIVE_RELATIVE.match(v):
                return f"refused: '{value}' is a drive-relative path; name a file inside the repo or output_dir"
        why = figures.outside_file(ctx, arg)
        if why:
            return why
    return None


def command_for(ctx, check):
    """(argv, None) for a Check the UI will run, or (None, reason): claims-check's check_command,
    then argument_refusal."""
    argv, why = claims_check.check_command(check)
    if argv is None:
        return None, why
    why = argument_refusal(ctx, argv)
    if why:
        return None, why
    return argv, None


def run_report_checks(ctx, path, timeout=120):
    """claims-check's run_checks() with the UI's argument test in front of every Check:
    (parsed, [(status, row, detail)]), one per Figures row, with claims-check's status words and
    its comparison (report_parts.same_value). A Check the test refuses is "refused" with the
    reason and never runs."""
    parsed = rp.read_report(path)
    env = ctx.env()
    results, seen = [], {}
    for row in parsed["figures"]:
        fact, value, check = row.get("fact_id", ""), row.get("value", ""), row.get("check", "")
        if fact in seen and not rp.same_value(seen[fact], value):
            results.append(("duplicate", row, f"also given as {seen[fact]}"))
        seen.setdefault(fact, value)
        if not check:
            results.append(("unchecked", row, ""))
            continue
        argv, why = command_for(ctx, check)
        if argv is None:
            results.append(("refused", row, why))
            continue
        try:
            r = subprocess.run(argv, cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", env=env, timeout=timeout, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired) as e:
            results.append(("error", row, str(e)))
            continue
        if r.returncode != 0:
            results.append(("error", row, f"exit {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"))
            continue
        got = r.stdout.strip()
        results.append(("ok" if rp.same_value(value, got) else "wrong", row, got))
    return parsed, results


# -- claims ---------------------------------------------------------------------

class Worker:
    """The claims worker for one server: a queue of report ids and LANES daemon threads.
    Opened reports go to the front; the browser's bulk queue goes to the back. A check queued
    on page load (not asked for by a POST) is dropped when its turn comes if the config now
    reads real data."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.cond = threading.Condition()
        self.todo = collections.deque()
        self.states = {}  # id -> "queued" | "checking"
        self.explicit = set()  # ids asked for by a POST: they run whatever the data
        self.started = 0  # checks begun (tests use it to prove a GET started none)
        self.dropped = 0  # queued checks dropped because the config came to read real data
        self.threads = []

    def submit(self, rid, front=False, explicit=False):
        with self.cond:
            if explicit:
                self.explicit.add(rid)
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
                asked = rid in self.explicit
                self.explicit.discard(rid)
                if not asked and not self.ctx.auto_checks:
                    self.states.pop(rid, None)  # nothing runs on page load with real data
                    self.dropped += 1
                    continue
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
    """Run the report's Checks now (in this thread) and return the record."""
    path = reports.report_path(ctx, rid)
    record = {"id": rid, "key": {"sha256": sha, "config_path": str(ctx.config_path), "config_mtime": mtime},
              "checked_at": now()}
    try:
        parsed, results = run_report_checks(ctx, path)
    except rp.ReportError as e:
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


def _runnable(ctx, entry_rows):
    return any(command_for(ctx, r.get("check", ""))[0] for r in entry_rows if r.get("check"))


def claims_status(ctx, e, start=False, front=False):
    """The claims status of one index entry `e`.

    {state, result, checked_at, stale, counts, rows, problems, message}
    state: checked | queued | checking | not checked | stale | no figures | other config | unreadable
    result: "ok" / "failing" (claims-check.py's exit 0 / 1) or None when not known.
    stale: the result shown is from an earlier version of the file or config.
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
    key = {"sha256": e["sha256"], **config_key(ctx)}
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
        parsed = rp.read_report(reports.report_path(ctx, e["id"]))
    except (rp.ReportError, HttpError):
        return False
    return _runnable(ctx, parsed["figures"])


def recheck(ctx, e):
    """Queue a re-check of one report, whatever its cache says (POST only)."""
    if e.get("error"):
        raise HttpError(409, e["error"])
    if not e["figures_found"]:
        raise HttpError(409, "no Figures table - nothing to check")
    if not e["config_matches"]:
        raise HttpError(409, "built with another config; its Checks are not re-run with this one")
    return worker(ctx).submit(e["id"], front=True, explicit=True)


# -- drift ------------------------------------------------------------------------

_drift_parsed = {}  # path -> ((mtime_ns, size), parsed report or the ReportError text, resolved path)
_drift_parsed_lock = threading.Lock()


def drift_files(ctx):
    """[(path, id, (mtime_ns, size))] for every .md drift-check reads under output_dir (any depth),
    in compare()'s order (sorted paths)."""
    root = ctx.output_dir
    if not root.is_dir():
        return []
    out = []
    real_root = root.resolve()
    for p in sorted(root.rglob("*.md")):
        try:
            if not p.is_file() or real_root not in p.resolve().parents:
                continue  # reached through a link or junction to a folder outside output_dir (drift-check skips it too)
            st = p.stat()
        except OSError:
            continue
        out.append((p, p.relative_to(root).as_posix(), (st.st_mtime_ns, st.st_size)))
    return out


def _where(path):
    try:
        return os.path.normcase(str(path.resolve()))
    except OSError:
        return os.path.normcase(str(path))


def _parse_for_drift(path, sig):
    """(read_report() of one file or the error text it raises, the file's resolved path), cached by
    (mtime_ns, size). The index's parse is used when it has read the same version, so a file is
    read once per change, not once by the index and again here."""
    key = str(path)
    with _drift_parsed_lock:
        hit = _drift_parsed.get(key)
    if hit and hit[0] == sig:
        return hit[1], hit[2]
    parsed = reports.parsed_for(path, sig)
    if parsed is None:
        try:
            parsed = rp.read_report(path)
        except rp.ReportError as e:
            parsed = str(e)
    where = _where(path)
    with _drift_parsed_lock:
        _drift_parsed[key] = (sig, parsed, where)
    return parsed, where


def _forget_parses(root, keep):
    root = str(root)
    with _drift_parsed_lock:
        for k in [k for k in _drift_parsed if k.startswith(root) and k not in keep]:
            _drift_parsed.pop(k, None)


def drift_pass(files):
    """{id: {result, contradictions, changes, problems}} for every file in `files` (drift_files()),
    by drift-check's compare() rules, reading each file once: for each report, every other
    readable file holding one of its facts (first value per fact), not later than it (As of), with
    a different value (report_parts.same_value) is a CONTRADICTION when the As of dates are equal
    or one is missing, else a CHANGE. Hits are in compare()'s order (file, then row)."""
    parsed, where = [], []
    for path, _rid, sig in files:
        one, at = _parse_for_drift(path, sig)
        parsed.append(one)
        where.append(at)
    postings = collections.defaultdict(list)  # fact id -> [(file index, row index, value, value trimmed)]
    for i, p in enumerate(parsed):
        if isinstance(p, dict):
            for j, row in enumerate(p["figures"]):
                v = row.get("value", "")
                postings[row.get("fact_id", "")].append((i, j, v, str(v).strip()))
    out = {}
    for i, (_path, rid, _sig) in enumerate(files):
        this = parsed[i]
        if not isinstance(this, dict):
            out[rid] = {"result": "failing", "contradictions": [], "changes": [], "problems": [this]}
            continue
        facts = {}
        for row in this["figures"]:
            facts.setdefault(row.get("fact_id", ""), row.get("value", ""))
        a = this["as_of"]
        hits = []
        for fact, value in facts.items():
            trimmed = str(value).strip()
            for k, j, other_value, other_trimmed in postings.get(fact, ()):
                if k == i or where[k] == where[i]:
                    continue
                b = parsed[k]["as_of"]
                if a and b and b > a:
                    continue  # a later report: not "earlier"
                if trimmed == other_trimmed or rp.same_value(value, other_value):
                    continue  # equal text is always the same value; same_value for 12 vs 12.0
                hits.append((k, j, fact, value, other_value, b))
        hits.sort(key=lambda h: (h[0], h[1]))
        contradictions, changes = [], []
        for k, _j, fact, value, other_value, b in hits:
            hit = {"fact_id": fact, "value": value, "earlier_value": other_value, "earlier_id": files[k][1],
                   "earlier_as_of": b}
            (contradictions if not (a and b) or a == b else changes).append(hit)
        problems = list(this["figures_problems"])
        out[rid] = {"result": "failing" if problems or contradictions else "ok",
                    "contradictions": contradictions, "changes": changes, "problems": problems}
    return out


def drift_all(ctx, entries=None, compute=True):
    """{signature, checked_at, reports: {id: {result, contradictions, changes, problems}}} for every
    .md under output_dir, cached on every .md file's id, mtime and size (the files drift-check
    reads, header or not), so Home and Reports share one key. `entries` is ignored (kept for
    callers). With compute=False, the cache only (None when it is out of date)."""
    files = drift_files(ctx)
    sig = [[rid, s[0], s[1]] for _p, rid, s in files]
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
        cache = {"signature": sig, "checked_at": now(), "reports": drift_pass(files)}
        _forget_parses(ctx.output_dir, {str(p) for p, _rid, _s in files})
        ctx._drift_cache = cache
        try:
            ctx.write_state("cache/drift.json", cache)
        except OSError:
            pass
        return cache


def drift_one(ctx, e):
    """Drift for one index entry (from the shared cache)."""
    return (drift_all(ctx)["reports"].get(e["id"])
            or {"result": "failing", "contradictions": [], "changes": [], "problems": ["file is gone"]})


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
    before, config_before = _sha(path), config_key(ctx)
    r = ctx.run_python(["scripts/share-check.py", str(path), "--share", audience])
    after, config_after = _sha(path), config_key(ctx)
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
    passed = r.returncode == 0 and before == after and config_before == config_after
    if before != after:
        reasons.append("the file changed while it was checked; check it again")
    if config_before != config_after:
        reasons.append("the config changed while it was checked; check it again")
    record = {"id": e["id"], "audience": audience, "passed": passed, "exit_code": r.returncode,
              "reasons": reasons, "leak_output": leak, "output": (r.stdout or "") + (r.stderr or ""),
              "sha256": before, "config": config_before, "checked_at": now()}
    with _share_lock:
        ctx.write_state(_share_cache(e["id"], audience), record)
    return _share_view(ctx, record, after)


def _share_view(ctx, record, current_sha):
    """The stored record plus: current (the file and the config are the ones it ran under),
    copy_allowed (passed and current) and changed ("" | "file" | "config")."""
    if not record:
        return None
    out = dict(record)
    same_file = record.get("sha256") == current_sha
    same_config = record.get("config") == config_key(ctx)
    out["current"] = same_file and same_config
    out["changed"] = "" if out["current"] else ("file" if not same_file else "config")
    out["copy_allowed"] = bool(record.get("passed")) and out["current"]
    return out


def share_status(ctx, e):
    out = {"offered": e["share_offered"], "reason": "" if e["share_offered"] else
           ("private reports have no share action" if e["tier"] == "private" else
            e["error"] if e.get("error") else "no report header")}
    for a in AUDIENCES:
        out[a] = _share_view(ctx, ctx.read_state(_share_cache(e["id"], a)), e["sha256"])
    return out


def share_text(ctx, e, audience):
    """The report's Markdown, only while it still matches a passed share-check for `audience`
    run under the config in force (same path and mtime)."""
    if audience not in AUDIENCES:
        raise HttpError(400, f"audience must be one of {', '.join(AUDIENCES)}")
    rec = ctx.read_state(_share_cache(e["id"], audience))
    path = reports.report_path(ctx, e["id"])
    raw = path.read_bytes()
    if not e["share_offered"] or not rec or not rec.get("passed") \
            or rec.get("sha256") != hashlib.sha256(raw).hexdigest():
        raise HttpError(409, f"no passing share-check for the {audience} on this version of the file")
    if rec.get("config") != config_key(ctx):
        raise HttpError(409, f"the share-check for the {audience} ran under another config or before the config "
                             "changed; check it again")
    return raw.decode("utf-8-sig")


# -- for the browser and Home ------------------------------------------------------

def statuses(ctx, entries, start=False):
    """{id: {"claims": {state, result, checked_at, counts, stale}, "drift": {result, contradictions, changes}}}
    for index entries. `start` (with test data only) queues reports whose claims aren't cached."""
    drift = drift_all(ctx)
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


def _brief(e):
    return {"id": e["id"], "title": e["title"], "skill": e["skill"], "as_of": e["as_of"]}


def panel(ctx, start=False):
    """Home's "Checks failing" panel:
        {failing: [row], not_checked: [brief], stale: [brief], checking, reports, auto_checks}
    failing: reports whose claims or drift result is failing (a not-UTF-8 file too). A row's
    claims.stale is True when that result is from an earlier version of the file or config.
    not_checked: never checked; stale: last check passed but the file or config changed since.
    checking: reports queued or being checked now. `start` queues the reports whose claims are
    missing or out of date, with test data only (as the Reports screen does)."""
    entries = [e for e in reports.index(ctx) if e["is_report"] or e.get("error")]
    drift = drift_all(ctx)
    rows, not_checked, stale = [], [], []
    for e in entries:
        c = claims_status(ctx, e, start=start)
        d = drift["reports"].get(e["id"], {}) if drift else {}
        if c["result"] == "failing" or d.get("result") == "failing":
            rows.append({**_brief(e), "error": e.get("error"),
                         "claims": {k: c[k] for k in ("state", "result", "checked_at", "counts", "stale")},
                         "drift": {"result": d.get("result"), "contradictions": len(d.get("contradictions") or []),
                                   "changes": len(d.get("changes") or [])}})
        elif c["state"] == "not checked":
            not_checked.append(_brief(e))
        elif c["state"] == "stale":
            stale.append(_brief(e))
    w = worker(ctx, create=False)
    return {"failing": rows, "not_checked": not_checked, "stale": stale, "checking": w.busy() if w else 0,
            "reports": len(entries), "auto_checks": ctx.auto_checks}


def failing(ctx):
    """The failing rows of panel(), from the caches only: no check is started."""
    return panel(ctx)["failing"]


# -- endpoints ----------------------------------------------------------------------

def _ids(ctx):
    return [e["id"] for e in reports.index(ctx)][:3]


def _entry(ctx, req):
    return reports.entry(ctx, req.params["id"])


@route("GET", r"/api/checks/(?P<id>.+)", examples=lambda ctx: [f"/api/checks/{i}" for i in _ids(ctx)])
def get_checks(ctx, req):
    e = _entry(ctx, req)
    drift = drift_all(ctx)
    return {"id": e["id"], "auto_checks": ctx.auto_checks, "real_data": ctx.real_data,
            "config_matches": e["config_matches"], "error": e.get("error"),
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
            worker(ctx).submit(e["id"], explicit=True)
            queued += 1
    return {"queued": queued}


@route("POST", r"/api/share/(?P<id>.+)")
def post_share(ctx, req):
    e = _entry(ctx, req)
    audience = req.json().get("audience")
    if not isinstance(audience, str):
        raise HttpError(400, f"audience must be one of {', '.join(AUDIENCES)}")
    return run_share(ctx, e, audience.strip())


@route("GET", r"/api/share-text/(?P<id>.+)")
def get_share_text(ctx, req):
    e = _entry(ctx, req)
    return {"id": e["id"], "audience": req.arg("audience"), "markdown": share_text(ctx, e, req.arg("audience"))}


@route("GET", r"/api/drift")
def get_drift(ctx, req):
    return drift_all(ctx)


@route("GET", r"/api/checks-summary")
def get_checks_summary(ctx, req):
    """Home's Checks failing panel, from the caches only: never starts a claims check (Home polls it)."""
    return panel(ctx, start=False)
