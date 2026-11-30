"""Phase 2: run a skill through headless Claude Code and check what it writes.

plans/helm-ui.md, "Phase 2: running a skill". One run at a time. A run is planned
(refusals and an approval card), then started from the plan id. The server spawns

    claude -p "/<skill> <args>" --output-format stream-json --verbose --permission-mode dontAsk
      --permission-prompts none --setting-sources project --strict-mcp-config
      --allowedTools Read Glob Grep "Bash(python scripts/*)" [Bash(<run>) ...] "Edit(<output_dir rule>/**)"
      --disallowedTools WebFetch WebSearch --max-budget-usd <cap> --session-id <uuid> --model <model>
      [--add-dir <output_dir>]

(each flag checked against Claude Code 2.1.332 in task 2.0), appends every stream-json
event to <output_dir>/.helm-ui/runs/<id>.jsonl, finds the reports it wrote by diffing an
output_dir snapshot, and runs claims-check and drift-check on each (share-check too when
the arguments had --share). The record is <output_dir>/.helm-ui/runs/<id>.json.

HELM_UI_CLAUDE=<path to a Python script> replaces `claude` (the tests' fake). The
prompt is only "/<skill> <args>": never a `private` path or anything else.
Standard library only.
"""

import ctypes
import datetime as dt
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import tomllib
import uuid
from pathlib import Path

from .core import REPO, UI, HttpError, Stream, cc, route

FAKE_ENV = "HELM_UI_CLAUDE"
# Fixed text appended to the system prompt of every run (no data in it). Without it the first real run
# (task 2.5) reached for PowerShell and for `cd ...; python ... | head`, which the allow list denies.
RUN_RULES = ("You are running non-interactively, started from the Helm UI. Only these tools work: Read, Glob "
             "and Grep; Write and Edit inside the report folder; and Bash for one command of the form "
             "`python scripts/<name>.py <args>`, run from the current directory. Use one command per Bash "
             "call, with no `cd`, no pipes, no `&&` or `;`, and no redirects; any other command is denied. "
             "Read files with the Read tool, not cat, head or Get-Content. Write the report with the Write tool.")
DEFAULTS = {"budget_usd": 3.0, "model": "opus", "timeout_minutes": 20}
SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.\-\[\]]*$")
PLAN_TTL = 15 * 60
WIN = os.name == "nt"

_lock = threading.Lock()
_plans = {}   # plan id -> plan
_active = {}  # run id -> Run (at most one running)


# -- settings and claude -------------------------------------------------------

def settings(ctx):
    """[runs] from ui/home.toml (committed defaults), then .helm-ui/settings.json "runs" (Marc's own)."""
    out = dict(DEFAULTS)
    try:
        out.update(tomllib.loads((UI / "home.toml").read_text(encoding="utf-8")).get("runs") or {})
    except (OSError, tomllib.TOMLDecodeError):
        pass
    own = ctx.read_state("settings.json", {}) or {}
    out.update(own.get("runs") or {})
    return out


def claude_argv():
    """The argv prefix that starts Claude Code, or None when it isn't installed."""
    fake = os.environ.get(FAKE_ENV)
    if fake:
        return [sys.executable, fake]
    exe = shutil.which("claude")
    return [exe] if exe else None


def claude_status(ctx):
    """Is Claude Code installed and signed in? Asks `claude --version` and `claude auth status`
    (no model call). Phase 1 works whatever this says."""
    argv = claude_argv()
    if not argv:
        return {"available": False, "reason": "`claude` is not on PATH: install Claude Code to run skills"}
    try:
        v = subprocess.run([*argv, "--version"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60, stdin=subprocess.DEVNULL, cwd=REPO)
        a = subprocess.run([*argv, "auth", "status"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60, stdin=subprocess.DEVNULL, cwd=REPO)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"available": False, "reason": f"`claude` did not answer: {e}"}
    try:
        logged_in = bool(json.loads(a.stdout).get("loggedIn"))
    except (json.JSONDecodeError, AttributeError):
        logged_in = False
    out = {"available": logged_in, "version": v.stdout.strip(), "logged_in": logged_in,
           "fake": bool(os.environ.get(FAKE_ENV))}
    if not logged_in:
        out["reason"] = "Claude Code is not signed in: run `claude` in a terminal and /login"
    return out


# -- planning -------------------------------------------------------------------

def skill_keys(skill):
    """The source keys a skill reads ("Data it reads", groups expanded)."""
    path = cc.SKILLS_DIR / skill / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    keys = cc.load_source_keys()
    out = []
    refs, _unparsed = cc.skill_refs(text)
    for ref in refs:
        for k in cc.expand_ref(ref, keys):
            if k not in out:
                out.append(k)
    return out


def check_config(ctx):
    """(errors, W1 warnings) from `check-config.py --json` on the config in force, as finding dicts
    ({code, key, skill, message}). A run that can't be read is one error."""
    r = ctx.run_python(["scripts/check-config.py", "--json", "--config", ctx.config_path], timeout=180)
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return [{"code": "UI", "key": None, "message": f"check-config gave no JSON: {(r.stderr or r.stdout)[-300:]}"}], []
    return data.get("errors") or [], [w for w in data.get("warnings") or [] if w.get("code") == "W1"]


def edit_rule(ctx):
    """The Edit(...) permission rule that lets a run write only inside output_dir (task 2.0)."""
    out = ctx.output_dir
    try:
        rel = out.relative_to(REPO.resolve()).as_posix()
        return f"Edit(/{rel}/**)", False
    except ValueError:
        pass
    p = out.as_posix()
    if WIN and len(p) > 1 and p[1] == ":":
        p = "/" + p[0].lower() + p[2:]
    return f"Edit(/{p}/**)", True


def build_command(ctx, skill, args, model, budget, session_id, keys):
    """The argv for one run. The prompt is only /<skill> <args>."""
    argv = claude_argv() or ["claude"]
    rule, outside = edit_rule(ctx)
    allowed = ["Read", "Glob", "Grep", "Bash(python scripts/*)"]
    sources = ctx.config.get("sources") or {}
    for k in keys:
        src = sources.get(k) or {}
        if isinstance(src, dict) and src.get("kind") == "command" and src.get("run"):
            allowed.append(f"Bash({src['run']})")
    allowed.append(rule)
    prompt = f"/{skill} {args}".strip()
    cmd = [*argv, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "dontAsk", "--permission-prompts", "none",
           "--setting-sources", "project", "--strict-mcp-config",
           "--allowedTools", *allowed, "--disallowedTools", "WebFetch", "WebSearch", "PowerShell",
           "--append-system-prompt", RUN_RULES,
           "--max-budget-usd", f"{float(budget):g}", "--session-id", session_id, "--model", model]
    if outside:
        cmd += ["--add-dir", str(ctx.output_dir)]
    return cmd


def plan(ctx, skill, args="", model=None, budget=None):
    """An approval card for one run, or {"refused": True, "reasons": [...]}. Nothing runs yet."""
    s = settings(ctx)
    reasons = []
    skill = (skill or "").strip()
    args = (args or "").strip()
    if not SKILL_NAME.match(skill) or not (cc.SKILLS_DIR / skill / "SKILL.md").is_file():
        raise HttpError(404, f"no skill {skill!r}")
    if len(args) > 500 or any(ord(ch) < 32 for ch in args):
        raise HttpError(400, "arguments must be one line of at most 500 characters")
    model = (model or s["model"]).strip()
    if not MODEL_NAME.match(model):
        raise HttpError(400, f"bad model name {model!r}")
    try:
        budget = float(budget if budget not in (None, "") else s["budget_usd"])
    except (TypeError, ValueError):
        raise HttpError(400, "budget must be a number of dollars") from None
    if not 0 < budget <= 50:
        raise HttpError(400, "budget must be more than $0 and at most $50")
    status = claude_status(ctx)
    if not status.get("available"):
        reasons.append(status.get("reason"))
    if running():
        reasons.append("another run is going: one run at a time")
    if ctx.config_error:
        reasons.append(ctx.config_error)
    keys = skill_keys(skill)
    sources = ctx.config.get("sources") or {}
    kinds = {k: ((sources.get(k) or {}).get("kind") if isinstance(sources.get(k), dict) else None) or "none"
             for k in keys}
    mcp = [k for k, kind in kinds.items() if kind == "mcp"]
    if mcp:
        reasons.append(f"it reads MCP sources ({', '.join(mcp)}): run it in a terminal session (decision 5)")
    errors, w1 = check_config(ctx)
    if errors:
        reasons.append(f"check-config has {len(errors)} error(s): "
                       + "; ".join(f"[{e.get('code')}] {e.get('message')}" for e in errors[:5]))
    hit = [w for w in w1 if w.get("key") in keys]
    if hit:
        reasons.append("check-config W1 (a write word in a command) on a source this skill reads: "
                       + "; ".join(w.get("message", "") for w in hit))
    try:
        ctx.state_dir.mkdir(parents=True, exist_ok=True)
        probe = ctx.state_dir / f".probe-{uuid.uuid4().hex}"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
    except OSError as e:
        reasons.append(f"output_dir is not writable: {e}")
    meta = cc.load_source_meta()
    read = [k for k in keys if kinds[k] != "none"]
    tier = cc.strictest_tier([(meta.get(k) or {}).get("tier") or "private" for k in read]) if read else None
    session_id = str(uuid.uuid4())
    cmd = build_command(ctx, skill, args, model, budget, session_id, keys)
    card = {"skill": skill, "args": args, "config": ctx.label, "config_path": cc.shown(ctx.config_path),
            "tier": tier, "keys": keys, "budget_usd": budget, "model": model,
            "timeout_minutes": s["timeout_minutes"], "session_id": session_id,
            "command": [Path(cmd[0]).name, *cmd[1:]] if not os.environ.get(FAKE_ENV) else ["(fake claude)", *cmd[2:]],
            "note": "This calls the model through Claude Code: what the skill reads is sent to the model, "
                    "as when you run the skill in a terminal session."}
    if reasons:
        return {"refused": True, "reasons": [r for r in reasons if r], **card}
    pid = uuid.uuid4().hex
    with _lock:
        _prune_plans()
        _plans[pid] = {**card, "cmd": cmd, "made": time.time()}
    return {"refused": False, "plan_id": pid, **card}


def _prune_plans():
    now = time.time()
    for k in [k for k, p in _plans.items() if now - p["made"] > PLAN_TTL]:
        del _plans[k]


# -- process tree ----------------------------------------------------------------

def kill_tree(pid):
    """Kill a process and everything it started: taskkill /T on Windows, the process group on POSIX."""
    if WIN:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
        return
    try:
        os.killpg(os.getpgid(pid), signal.SIGTERM)
        time.sleep(0.5)
        os.killpg(os.getpgid(pid), signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass


def pid_alive(pid):
    if not pid:
        return False
    if WIN:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
        k32.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


# -- snapshot ---------------------------------------------------------------------

def snapshot(ctx):
    """path -> (mtime_ns, size) for every .md under output_dir except .helm-ui/."""
    out = {}
    if not ctx.output_dir.is_dir():
        return out
    for p in ctx.output_dir.rglob("*.md"):
        if ctx.state_dir in p.parents:
            continue
        try:
            st = p.stat()
        except OSError:
            continue
        out[p.resolve().relative_to(ctx.output_dir).as_posix()] = (st.st_mtime_ns, st.st_size)
    return out


def changed(before, after):
    return sorted(k for k, v in after.items() if before.get(k) != v)


# -- events -----------------------------------------------------------------------

def summarise(event):
    """A short, display-ready line for one stream-json event (None to skip it)."""
    t = event.get("type")
    if t == "system" and event.get("subtype") == "init":
        return {"kind": "start", "text": f"Claude Code {event.get('claude_code_version', '')} · {event.get('model', '')}"
                                         f" · {event.get('permissionMode', '')}"}
    if t == "assistant":
        out = []
        for c in (event.get("message") or {}).get("content") or []:
            if c.get("type") == "text" and c.get("text", "").strip():
                out.append({"kind": "text", "text": c["text"].strip()[:2000]})
            elif c.get("type") == "tool_use":
                inp = c.get("input") or {}
                what = inp.get("command") or inp.get("file_path") or inp.get("pattern") or inp.get("skill") or ""
                out.append({"kind": "tool", "tool": c.get("name"), "text": str(what)[:300]})
        return out or None
    if t == "user":
        out = []
        content = (event.get("message") or {}).get("content")
        for c in content if isinstance(content, list) else []:
            if c.get("type") == "tool_result" and c.get("is_error"):
                text = c.get("content")
                text = text if isinstance(text, str) else json.dumps(text)[:300]
                out.append({"kind": "denied" if "denied" in text else "tool-error", "text": text[:300]})
        return out or None
    if t == "result":
        return {"kind": "result", "text": f"{event.get('subtype')} · ${event.get('total_cost_usd') or 0:.4f}"
                                          f" · {event.get('terminal_reason', '')}"}
    return None


# -- a run ------------------------------------------------------------------------

def now_iso():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


class Run:
    def __init__(self, ctx, p):
        self.ctx = ctx
        self.id = dt.datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        self.events = []       # summarised lines for the progress view
        self.cond = threading.Condition()
        self.result = None     # the final stream-json result event
        self.stopped = None    # "cancelled" / "timed out" when the UI stopped it
        self.stderr = []
        self.record = {
            "id": self.id, "skill": p["skill"], "args": p["args"], "config": p["config"],
            "config_path": p["config_path"], "model": p["model"], "budget_usd": p["budget_usd"],
            "timeout_minutes": p["timeout_minutes"], "session_id": p["session_id"],
            "command": p["command"], "tier": p["tier"], "status": "running", "started": now_iso(),
            "ended": None, "pid": None, "exit_code": None, "cost_usd": None, "terminal_reason": None,
            "denials": [], "files": [], "checks": {}, "last_text": "", "stderr_tail": "",
            "resume": f"claude --resume {p['session_id']}",
        }
        self.cmd = p["cmd"]
        self.before = snapshot(ctx)

    def save(self):
        self.ctx.write_state(f"runs/{self.id}.json", self.record)

    def push(self, item):
        with self.cond:
            self.events.append(item)
            self.cond.notify_all()

    def start(self):
        kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WIN else {"start_new_session": True}
        self.proc = subprocess.Popen(self.cmd, cwd=REPO, env=self.ctx.env(), stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
        self.record["pid"] = self.proc.pid
        self.save()
        self.readers = [threading.Thread(target=self._read_err, daemon=True),
                        threading.Thread(target=self._read_out, daemon=True)]
        for th in self.readers:
            th.start()
        threading.Thread(target=self._watch, daemon=True).start()

    def _read_err(self):
        for raw in self.proc.stderr:
            self.stderr.append(raw.decode("utf-8", "replace").rstrip())
            del self.stderr[:-40]

    def _read_out(self):
        for raw in self.proc.stdout:
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                event = {"type": "raw", "text": line[:2000]}
            self.ctx.append_state(f"runs/{self.id}.jsonl", event)
            if event.get("type") == "result":
                self.result = event
            s = summarise(event)
            for item in s if isinstance(s, list) else [s] if s else []:
                if item["kind"] == "text":
                    self.record["last_text"] = item["text"]
                self.push(item)

    def _watch(self):
        limit = float(self.record["timeout_minutes"]) * 60
        try:
            code = self.proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            self.stop("timed out")
            code = self.proc.wait()
        for th in self.readers:  # let the readers drain what the process wrote
            th.join(timeout=10)
        for pipe in (self.proc.stdout, self.proc.stderr):
            try:
                pipe.close()
            except OSError:
                pass
        self.finish(code)

    def stop(self, why):
        if self.proc.poll() is None:
            self.stopped = why
            self.push({"kind": "stop", "text": why})
            kill_tree(self.proc.pid)

    def finish(self, code):
        rec, res = self.record, self.result or {}
        rec["exit_code"] = code
        rec["ended"] = now_iso()
        rec["cost_usd"] = res.get("total_cost_usd")
        rec["terminal_reason"] = res.get("terminal_reason")
        rec["denials"] = [{"tool": d.get("tool_name"),
                           "input": str((d.get("tool_input") or {}).get("file_path")
                                        or (d.get("tool_input") or {}).get("command") or "")[:300]}
                          for d in res.get("permission_denials") or []]
        if res.get("result") and isinstance(res.get("result"), str):
            rec["last_text"] = res["result"][:2000]
        rec["stderr_tail"] = "\n".join(self.stderr[-15:])
        rec["files"] = changed(self.before, snapshot(self.ctx))
        rec["checks"] = {f: check_report(self.ctx, f, rec["args"]) for f in rec["files"]}
        rec["status"] = status_of(rec, res, self.stopped)
        self.save()
        self.push({"kind": "done", "text": rec["status"]})
        with _lock:
            _active.pop(self.id, None)


def share_audience(args):
    try:
        parts = shlex.split(args)
    except ValueError:
        parts = args.split()
    for i, a in enumerate(parts):
        if a == "--share" and i + 1 < len(parts):
            return parts[i + 1]
        if a.startswith("--share="):
            return a.split("=", 1)[1]
    return None


def check_report(ctx, rel, args):
    """claims-check and drift-check on one written report (share-check when the run had --share)."""
    path = ctx.output_dir / rel
    out = {}
    for name, extra in (("claims", []), ("drift", [])):
        r = ctx.run_python([f"scripts/{name}-check.py", path, *extra], timeout=900)
        out[name] = {"ok": r.returncode == 0, "exit": r.returncode, "output": (r.stdout + r.stderr)[-3000:]}
    audience = share_audience(args)
    if audience in ("leads", "manager"):
        r = ctx.run_python(["scripts/share-check.py", path, "--share", audience], timeout=300)
        out["share"] = {"ok": r.returncode == 0, "exit": r.returncode, "audience": audience,
                        "output": (r.stdout + r.stderr)[-3000:]}
    return out


def status_of(rec, res, stopped):
    """The run's status word (plans/helm-ui.md, "Failure modes")."""
    if stopped:
        return stopped
    if res.get("subtype") == "error_max_budget_usd" or res.get("terminal_reason") == "budget_exhausted":
        return "budget reached"
    if not res:
        return "failed"
    if res.get("is_error") or rec["exit_code"] not in (0, None):
        return "failed"
    if not rec["files"]:
        return "no report"
    checks = rec["checks"].values()
    if any(not c["claims"]["ok"] or not c["drift"]["ok"] for c in checks):
        return "report has check failures"
    if any("share" in c and not c["share"]["ok"] for c in checks):
        return "not shareable"
    if rec["denials"]:
        return "finished with denials"
    return "done"


def running():
    with _lock:
        return next(iter(_active.values()), None)


def start(ctx, plan_id):
    with _lock:
        _prune_plans()
        p = _plans.pop(plan_id or "", None)
        if p is None:
            raise HttpError(404, "no such plan (plans expire after 15 minutes): plan the run again")
        if _active:
            raise HttpError(409, "another run is going: one run at a time")
        run = Run(ctx, p)
        _active[run.id] = run
    try:
        run.start()
    except OSError as e:
        with _lock:
            _active.pop(run.id, None)
        run.record.update(status="failed", ended=now_iso(), last_text=f"could not start claude: {e}")
        run.save()
    return run.record


# -- records ----------------------------------------------------------------------

def records(ctx):
    """Every run record, newest first. A `running` record no live run owns becomes `interrupted`
    when its pid is gone (a server restart); with the pid still alive it is marked `orphaned`."""
    folder = ctx.state_dir / "runs"
    out = []
    live = {r.id for r in list(_active.values())}
    for f in sorted(folder.glob("*.json"), reverse=True) if folder.is_dir() else []:
        rec = ctx.read_state(f"runs/{f.name}")
        if not isinstance(rec, dict):
            continue
        if rec.get("status") == "running" and rec.get("id") not in live:
            if pid_alive(rec.get("pid")):
                rec["orphaned"] = True
            else:
                rec["status"] = "interrupted"
                rec["ended"] = rec.get("ended") or now_iso()
                ctx.write_state(f"runs/{f.name}", rec)
        out.append(rec)
    return out


def record(ctx, run_id):
    if not re.fullmatch(r"[0-9A-Za-z-]{1,64}", run_id or ""):
        raise HttpError(404, "no such run")
    for rec in records(ctx):
        if rec.get("id") == run_id:
            return rec
    raise HttpError(404, "no such run")


def event_log(ctx, run_id, limit=2000):
    """The summarised events of a finished run, read back from its .jsonl."""
    path = ctx.state_dir / "runs" / f"{run_id}.jsonl"
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    s = summarise(json.loads(line))
                except json.JSONDecodeError:
                    continue
                out.extend(s if isinstance(s, list) else [s] if s else [])
    except OSError:
        pass
    return out[-limit:]


# -- endpoints --------------------------------------------------------------------

@route("GET", "/api/runs/status")
def api_status(ctx, req):
    r = running()
    return {"claude": claude_status(ctx), "settings": settings(ctx), "running": r.record if r else None}


@route("POST", "/api/runs/plan")
def api_plan(ctx, req):
    b = req.json()
    return plan(ctx, b.get("skill"), b.get("args", ""), b.get("model"), b.get("budget_usd"))


@route("POST", "/api/runs")
def api_start(ctx, req):
    return start(ctx, req.json().get("plan_id"))


@route("GET", "/api/runs")
def api_list(ctx, req):
    return {"runs": records(ctx)}


def _examples(ctx):
    recs = records(ctx)
    return [f"/api/runs/{recs[0]['id']}"] if recs else []


@route("GET", r"/api/runs/(?P<id>[0-9A-Za-z-]+)", examples=_examples)
def api_record(ctx, req):
    rid = req.params["id"]
    rec = record(ctx, rid)
    live = _active.get(rid)
    return {"record": rec, "events": list(live.events) if live else event_log(ctx, rid), "live": bool(live)}


@route("POST", r"/api/runs/(?P<id>[0-9A-Za-z-]+)/cancel")
def api_cancel(ctx, req):
    rid = req.params["id"]
    live = _active.get(rid)
    if live:
        live.stop("cancelled")
        return {"ok": True}
    rec = record(ctx, rid)
    if rec.get("orphaned") and pid_alive(rec.get("pid")):
        kill_tree(rec["pid"])
        rec.update(status="cancelled", ended=now_iso())
        rec.pop("orphaned", None)
        ctx.write_state(f"runs/{rid}.json", rec)
        return {"ok": True}
    raise HttpError(409, "that run is not running")


@route("GET", r"/api/runs/(?P<id>[0-9A-Za-z-]+)/events")
def api_events(ctx, req):
    """SSE: the run's progress lines from index `from`, then `done` with the record."""
    rid = req.params["id"]
    live = _active.get(rid)
    start_at = int(req.arg("from", "0") or 0)

    def gen():
        if not live:
            for item in event_log(ctx, rid)[start_at:]:
                yield "line", item
            yield "done", record(ctx, rid)
            return
        i = start_at
        while True:
            with live.cond:
                while i >= len(live.events) and live.id in _active:
                    live.cond.wait(timeout=15)
                    if i >= len(live.events):
                        break
                batch = live.events[i:]
            for item in batch:
                yield "line", item
            i += len(batch)
            if live.id not in _active and i >= len(live.events):
                yield "done", live.record
                return
            if not batch:
                yield "ping", {}

    return Stream(gen())
