"""Phase 2: run a skill through headless Claude Code and check what it writes.

plans/helm-ui.md, "Phase 2: running a skill". One run at a time. A run is planned
(refusals and an approval card), then started from the plan id. The server spawns

    claude -p "/<skill> <args>" --output-format stream-json --verbose --permission-mode dontAsk
      --permission-prompts none --setting-sources project --strict-mcp-config
      --allowedTools Read Glob Grep "Bash(python scripts/<name>.py *)"... [Bash(<run>) ...] "Edit(<output_dir rule>/**)"
      --disallowedTools WebFetch WebSearch PowerShell "Edit(<output_dir rule>/.helm-ui/**)"
      --max-budget-usd <cap> --session-id <uuid> --model <model> [--add-dir <output_dir>]

(each flag checked against Claude Code 2.1.332 in task 2.0), appends every stream-json
event to <output_dir>/.helm-ui/runs/<id>.jsonl, finds the reports it wrote by diffing an
output_dir snapshot, and runs claims-check and drift-check on each (share-check too when
the arguments had --share). The record is <output_dir>/.helm-ui/runs/<id>.json.

The run's processes live in a Windows Job Object (kill-on-close) or, elsewhere, their own
process group, so Cancel, the time limit and the end of the run kill everything it
started. A pid is trusted only together with its creation time (pids are reused).

HELM_UI_CLAUDE=<path to a Python script> replaces `claude` (the tests' fake). The
prompt is only "/<skill> <args>": never a `private` path or anything else.
Standard library only.
"""

import ctypes
import datetime as dt
import hashlib
import json
import math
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
import unicodedata
import uuid
from pathlib import Path

from . import core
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
# An argument hint's placeholder left in the arguments: <slug|id>, [team|all], [start end]
PLACEHOLDER = re.compile(r"<[^<>]*>|\[[^\[\]]*\]")
MIN_BUDGET, MAX_BUDGET = 0.01, 50.0
# Characters an argument line may not hold: controls (Cc, which has DEL and U+0085), line and
# paragraph separators (Zl, Zp: U+2028, U+2029) and invisible formatting (Cf: bidi overrides,
# zero-width characters), so the approval card shows the one line that runs.
NOT_IN_ARGS = ("Cc", "Zl", "Zp", "Cf")
PLAN_TTL = 15 * 60
RUN_ID = re.compile(r"[0-9A-Za-z-]{1,64}")
READER_GRACE = 10  # seconds to wait for the output readers once every process of the run is gone
WIN = os.name == "nt"

_lock = threading.Lock()
_plans = {}   # plan id -> plan
_active = {}  # run id -> Run (at most one running)


# -- settings and claude -------------------------------------------------------

def _num(x):
    """x as a finite float, or None (a bool, a word, NaN or infinity is not a number here)."""
    if isinstance(x, bool) or x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _valid(key, value):
    """The setting's value if it is usable, else None."""
    if key == "budget_usd":
        v = _num(value)
        return v if v is not None and MIN_BUDGET <= v <= MAX_BUDGET else None
    if key == "timeout_minutes":
        v = _num(value)
        return (int(v) if v == int(v) else v) if v is not None and v > 0 else None
    if key == "model":
        return value.strip() if isinstance(value, str) and MODEL_NAME.match(value.strip()) else None
    return None


def settings(ctx):
    """[runs] from ui/home.toml (committed defaults), then .helm-ui/settings.json "runs" (Marc's own).
    Each value is checked when read: one that isn't usable is ignored, with a line in "notes"."""
    out, notes = dict(DEFAULTS), []
    layers = []
    try:
        layers.append(("ui/home.toml [runs]", tomllib.loads((UI / "home.toml").read_text(encoding="utf-8")).get("runs")))
    except (OSError, tomllib.TOMLDecodeError):
        pass
    own = ctx.read_state("settings.json", {})
    if own is not None and not isinstance(own, dict):
        notes.append(".helm-ui/settings.json is not a JSON object: ignored")
    elif own:
        layers.append((".helm-ui/settings.json \"runs\"", own.get("runs")))
    for where, layer in layers:
        if layer is None:
            continue
        if not isinstance(layer, dict):
            notes.append(f"{where} is not a table: ignored")
            continue
        for key in DEFAULTS:
            if key not in layer:
                continue
            v = _valid(key, layer[key])
            if v is None:
                notes.append(f"{where}: {key} = {json.dumps(layer[key], default=str)} is not usable; "
                             f"using {out[key]}")
            else:
                out[key] = v
    out["notes"] = notes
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


# -- the config file, as it is now ------------------------------------------------

def config_now(ctx):
    """(sha256 of the config file's bytes, the parsed config or None, an error or None), read now.
    The server's ctx.config is its start-up copy; `claude` and check-config read the file itself."""
    try:
        data = Path(ctx.config_path).read_bytes()
    except OSError as e:
        return None, None, f"can't read the config: {e}"
    sha = hashlib.sha256(data).hexdigest()
    try:
        cfg = tomllib.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        return sha, None, f"can't read the config: {e}"
    return sha, cfg, None


def config_checks(ctx, keys, cfg, err):
    """Reasons to refuse a run of a skill reading `keys`, against the config file as it is now
    (cfg, err from config_now): MCP sources, check-config errors, W1 on a key it reads, a moved output_dir."""
    reasons = []
    if ctx.config_error:
        reasons.append(ctx.config_error)
    if err:
        reasons.append(err)
    cfg = cfg if isinstance(cfg, dict) else {}
    sources = cfg.get("sources") if isinstance(cfg.get("sources"), dict) else {}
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
                       + "; ".join(str(w.get("message", "")) for w in hit))
    # No "output_dir changed since start" refusal: core.Context re-reads the config when it changes,
    # so the UI already watches the folder the config names now, which is the folder the run writes to.
    return reasons, kinds, sources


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
        data = None
    if not isinstance(data, dict):
        return [{"code": "UI", "key": None, "message": f"check-config gave no JSON: {(r.stderr or r.stdout)[-300:]}"}], []
    errors = [e for e in data.get("errors") or [] if isinstance(e, dict)]
    return errors, [w for w in data.get("warnings") or [] if isinstance(w, dict) and w.get("code") == "W1"]


def _rule_root(ctx):
    """output_dir as a permission-rule path: (/rel inside the repo, or //c/abs outside, outside?)."""
    out = ctx.output_dir
    try:
        rel = out.relative_to(REPO.resolve()).as_posix()
        return f"/{rel}", False
    except ValueError:
        pass
    p = out.as_posix()
    if WIN and len(p) > 1 and p[1] == ":":
        p = "/" + p[0].lower() + p[2:]
    return f"/{p}", True


def edit_rule(ctx):
    """The Edit(...) permission rule that lets a run write only inside output_dir (task 2.0)."""
    root, outside = _rule_root(ctx)
    return f"Edit({root}/**)", outside


def state_rule(ctx):
    """The Edit(...) deny rule for the UI's own state under output_dir/.helm-ui/ (deny wins over allow)."""
    root, _ = _rule_root(ctx)
    return f"Edit({root}/.helm-ui/**)"


SCRIPT_FILE = re.compile(r"^[A-Za-z0-9_-]+\.py$")


def script_rules(folder=None):
    """One Bash allow rule per script in scripts/: `Bash(python scripts/<name>.py *)`, built from the
    folder, sorted. Not the wildcard `Bash(python scripts/*)`: a real run (Claude Code 2.1.332) showed it
    lets `python scripts/../x.py` through, while a per-script rule denies that and every other escape
    tried (plans/helm-ui.md, "The command"). The rule also matches the bare `python scripts/<name>.py`.
    A file name with any other character (a space, a bracket) gets no rule, so no name can change a rule's shape."""
    folder = Path(folder) if folder else core.SCRIPTS
    names = sorted(p.name for p in folder.glob("*.py") if p.is_file() and SCRIPT_FILE.match(p.name))
    return [f"Bash(python scripts/{n} *)" for n in names]


def build_command(ctx, skill, args, model, budget, session_id, keys, sources=None):
    """The argv for one run. The prompt is only /<skill> <args>. `sources` is the config's [sources]
    as checked (default: the server's start-up copy)."""
    argv = claude_argv() or ["claude"]
    rule, outside = edit_rule(ctx)
    allowed = ["Read", "Glob", "Grep", *script_rules()]
    if sources is None:
        sources = ctx.config.get("sources") or {}
    for k in keys:
        src = sources.get(k) or {}
        if isinstance(src, dict) and src.get("kind") == "command" and isinstance(src.get("run"), str) and src["run"]:
            allowed.append(f"Bash({src['run']})")
    allowed.append(rule)
    prompt = f"/{skill} {args}".strip()
    cmd = [*argv, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "dontAsk", "--permission-prompts", "none",
           "--setting-sources", "project", "--strict-mcp-config",
           "--allowedTools", *allowed,
           "--disallowedTools", "WebFetch", "WebSearch", "PowerShell", state_rule(ctx),
           "--append-system-prompt", RUN_RULES,
           "--max-budget-usd", f"{float(budget):g}", "--session-id", session_id, "--model", model]
    if outside:
        cmd += ["--add-dir", str(ctx.output_dir)]
    return cmd


def _text(value, name):
    """A request field that must be text: "" when missing, else HttpError 400 for anything but a string."""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise HttpError(400, f"{name} must be text")
    return value


def plan(ctx, skill, args="", model=None, budget=None):
    """An approval card for one run, or {"refused": True, "reasons": [...]}. Nothing runs yet."""
    s = settings(ctx)
    reasons = []
    skill = _text(skill, "skill").strip()
    args = _text(args, "arguments").strip()
    if not SKILL_NAME.match(skill) or not (cc.SKILLS_DIR / skill / "SKILL.md").is_file():
        raise HttpError(404, f"no skill {skill!r}")
    if len(args) > 500 or any(unicodedata.category(ch) in NOT_IN_ARGS for ch in args):
        raise HttpError(400, "arguments must be one line of at most 500 characters, with no line breaks, "
                             "control or invisible formatting characters")
    model = (_text(model, "model") or s["model"]).strip()
    if not MODEL_NAME.match(model):
        raise HttpError(400, f"bad model name {model!r}")
    budget = budget if budget not in (None, "") else s["budget_usd"]
    if isinstance(budget, bool) or not isinstance(budget, (int, float, str)):
        raise HttpError(400, "budget must be a number of dollars")
    try:
        budget = float(budget)
    except ValueError:
        raise HttpError(400, "budget must be a number of dollars") from None
    if not math.isfinite(budget) or not MIN_BUDGET <= budget <= MAX_BUDGET:
        raise HttpError(400, f"budget must be at least ${MIN_BUDGET:g} and at most ${MAX_BUDGET:g}")
    if PLACEHOLDER.search(args):
        reasons.append("the arguments still hold placeholder syntax from the skill's hint (<…> or […]): "
                       "put real values in their place")
    status = claude_status(ctx)
    if not status.get("available"):
        reasons.append(status.get("reason"))
    other = running() or live_orphan(ctx)
    if other:
        reasons.append("another run is going: one run at a time")
    keys = skill_keys(skill)
    sha, cfg, err = config_now(ctx)
    found, kinds, sources = config_checks(ctx, keys, cfg, err)
    reasons += found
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
    cmd = build_command(ctx, skill, args, model, budget, session_id, keys, sources)
    card = {"skill": skill, "args": args, "config": ctx.label, "config_path": cc.shown(ctx.config_path),
            "config_sha256": sha, "tier": tier, "keys": keys, "budget_usd": budget, "model": model,
            "timeout_minutes": s["timeout_minutes"], "settings_notes": s["notes"], "session_id": session_id,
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


# -- processes --------------------------------------------------------------------

def _pid(x):
    """x as a pid, or None when it can't be one (a word, a bool, a huge number)."""
    if isinstance(x, bool) or not isinstance(x, int):
        return None
    return x if 0 < x < 2 ** 31 else None


if WIN:
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)  # its own copy: argtypes don't leak to other modules
    _k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    _k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    _k32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    _k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]

    class _IoCounters(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("ReadOperationCount", "WriteOperationCount",
                                                      "OtherOperationCount", "ReadTransferCount",
                                                      "WriteTransferCount", "OtherTransferCount")]

    class _BasicLimits(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class _ExtendedLimits(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", _BasicLimits), ("IoInfo", _IoCounters),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    _QUERY_LIMITED = 0x1000          # PROCESS_QUERY_LIMITED_INFORMATION
    _SET_QUOTA_TERMINATE = 0x0101    # PROCESS_SET_QUOTA | PROCESS_TERMINATE
    _KILL_ON_JOB_CLOSE = 0x2000      # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    _EXTENDED_LIMIT_INFO = 9         # JobObjectExtendedLimitInformation


class Job:
    """Every process of one run, so they can be killed together, even one whose parent has exited
    (taskkill /T follows parent pids and misses it). Windows: a Job Object with kill-on-close, so
    closing it (or the server dying) kills what is left. Elsewhere: the run's process group."""

    def __init__(self, proc):
        self.pid = proc.pid
        self.handle = None
        if not WIN:
            return
        h = _k32.CreateJobObjectW(None, None)
        if not h:
            raise ctypes.WinError(ctypes.get_last_error())
        info = _ExtendedLimits()
        info.BasicLimitInformation.LimitFlags = _KILL_ON_JOB_CLOSE
        ok = _k32.SetInformationJobObject(h, _EXTENDED_LIMIT_INFO, ctypes.byref(info), ctypes.sizeof(info))
        ph = _k32.OpenProcess(_SET_QUOTA_TERMINATE, False, proc.pid) if ok else None
        if not ok or not ph or not _k32.AssignProcessToJobObject(h, ph):
            err = ctypes.get_last_error()
            if ph:
                _k32.CloseHandle(ph)
            _k32.CloseHandle(h)
            raise ctypes.WinError(err)
        _k32.CloseHandle(ph)
        self.handle = h

    def kill(self):
        if WIN:
            if self.handle:
                _k32.TerminateJobObject(self.handle, 1)
            return
        try:
            os.killpg(self.pid, signal.SIGKILL)  # start_new_session: the group id is the first pid
        except (ProcessLookupError, PermissionError, OSError):
            pass

    def close(self):
        if WIN and self.handle:
            _k32.CloseHandle(self.handle)  # kill-on-close: anything still in the job dies here
            self.handle = None


def kill_tree(pid):
    """Kill a process and everything it started: taskkill /T on Windows, the process group on POSIX.
    The fallback when a run has no Job, and the way to stop an orphan (checked with same_process first)."""
    pid = _pid(pid)
    if not pid:
        return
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
    pid = _pid(pid)
    if not pid:
        return False
    if WIN:
        h = _k32.OpenProcess(_QUERY_LIMITED, False, pid)
        if not h:
            return False
        code = wintypes.DWORD()
        ok = _k32.GetExitCodeProcess(h, ctypes.byref(code))
        _k32.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def process_created(pid):
    """When the process with this pid started, as an opaque number (Windows: FILETIME ticks; Linux:
    clock ticks after boot; elsewhere `ps` lstart text), or None. With the pid it names one process:
    a pid can be reused, a (pid, created) pair can't."""
    pid = _pid(pid)
    if not pid:
        return None
    if WIN:
        h = _k32.OpenProcess(_QUERY_LIMITED, False, pid)
        if not h:
            return None
        try:
            times = [wintypes.FILETIME() for _ in range(4)]
            if not _k32.GetProcessTimes(h, *[ctypes.byref(t) for t in times]):
                return None
            return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        finally:
            _k32.CloseHandle(h)
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
        return int(stat.rsplit(")", 1)[1].split()[19])
    except (OSError, IndexError, ValueError):
        pass
    try:
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def same_process(pid, created):
    """Is `pid` alive and still the process that started at `created`? No creation time: not provable, so no."""
    if created is None or not pid_alive(pid):
        return False
    return process_created(pid) == created


# -- snapshots --------------------------------------------------------------------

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


def state_snapshot(ctx):
    """rel path -> (mtime_ns, size) for every file under output_dir/.helm-ui/."""
    out = {}
    if not ctx.state_dir.is_dir():
        return out
    for p in ctx.state_dir.rglob("*"):
        try:
            if p.is_file():
                st = p.stat()
                out[p.relative_to(ctx.state_dir).as_posix()] = (st.st_mtime_ns, st.st_size)
        except OSError:
            continue
    return out


def changed(before, after):
    return sorted(k for k, v in after.items() if before.get(k) != v)


# -- events -----------------------------------------------------------------------

def _short(x, n=300):
    try:
        text = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        text = repr(x)
    return text[:n]


def summarise(event):
    """A short, display-ready line for one stream-json event (None to skip it). Never raises: a line
    of an unexpected shape comes back as raw text."""
    try:
        return _summarise(event)
    except Exception:  # noqa: BLE001 - an odd line must never stop the reader or the run page
        return {"kind": "raw", "text": _short(event)}


def _summarise(event):
    if not isinstance(event, dict):
        return {"kind": "raw", "text": _short(event)}
    t = event.get("type")
    if t == "raw":
        return {"kind": "raw", "text": _short(event.get("text", ""))}
    if t == "system" and event.get("subtype") == "init":
        return {"kind": "start", "text": f"Claude Code {_short(event.get('claude_code_version', ''), 40)}"
                                         f" · {_short(event.get('model', ''), 80)}"
                                         f" · {_short(event.get('permissionMode', ''), 40)}"}
    if t == "assistant":
        out = []
        msg = event.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        for c in content if isinstance(content, list) else []:
            if isinstance(c, str):
                if c.strip():
                    out.append({"kind": "text", "text": c.strip()[:2000]})
            elif not isinstance(c, dict):
                continue
            elif c.get("type") == "text" and isinstance(c.get("text"), str) and c["text"].strip():
                out.append({"kind": "text", "text": c["text"].strip()[:2000]})
            elif c.get("type") == "tool_use":
                inp = c.get("input") if isinstance(c.get("input"), dict) else {}
                what = inp.get("command") or inp.get("file_path") or inp.get("pattern") or inp.get("skill") or ""
                out.append({"kind": "tool", "tool": _short(c.get("name") or "", 80), "text": _short(what)})
        return out or None
    if t == "user":
        out = []
        msg = event.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        for c in content if isinstance(content, list) else []:
            if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("is_error"):
                text = _short(c.get("content"))
                out.append({"kind": "denied" if "denied" in text else "tool-error", "text": text})
        return out or None
    if t == "result":
        return {"kind": "result", "text": f"{_short(event.get('subtype') or '', 60)} · ${_num(event.get('total_cost_usd')) or 0:.4f}"
                                          f" · {_short(event.get('terminal_reason') or '', 60)}"}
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
        self.result = None     # the final stream-json result event (a dict)
        self.stopped = None    # "cancelled" / "timed out" when the UI stopped it
        self.stderr = []
        self.proc = None
        self.job = None
        self.readers = []
        self.done = False
        self.config_sha = p.get("config_sha256")
        self.record = {
            "id": self.id, "skill": p["skill"], "args": p["args"], "config": p["config"],
            "config_path": p["config_path"], "config_sha256": self.config_sha, "model": p["model"],
            "budget_usd": p["budget_usd"], "timeout_minutes": p["timeout_minutes"], "session_id": p["session_id"],
            "command": p["command"], "tier": p["tier"], "status": "running", "started": now_iso(),
            "ended": None, "pid": None, "pid_created": None, "exit_code": None, "cost_usd": None,
            "terminal_reason": None, "denials": [], "files": [], "checks": {}, "last_text": "", "stderr_tail": "",
            "warnings": [], "state_changed": [], "config_changed": False,
            "resume": f"claude --resume {p['session_id']}",
        }
        self.cmd = p["cmd"]
        self.before = snapshot(ctx)
        self.before_state = state_snapshot(ctx)

    def save(self):
        self.ctx.write_state(f"runs/{self.id}.json", self.record)

    def push(self, item):
        with self.cond:
            self.events.append(item)
            self.cond.notify_all()

    def warn(self, text):
        self.record["warnings"].append(text)
        self.push({"kind": "warning", "text": text})

    def start(self):
        kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WIN else {"start_new_session": True}
        self.proc = subprocess.Popen(self.cmd, cwd=REPO, env=self.ctx.env(), stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
        try:
            self.job = Job(self.proc)
        except OSError as e:
            self.job = None
            self.warn(f"could not put the run in a job object ({e}); Cancel falls back to taskkill /T")
        self.record["pid"] = self.proc.pid
        self.record["pid_created"] = process_created(self.proc.pid)
        if self.stopped:  # cancelled while it was starting
            self.kill_all()
        self.save()
        self.readers = [threading.Thread(target=self._read_err, daemon=True),
                        threading.Thread(target=self._read_out, daemon=True)]
        for th in self.readers:
            th.start()
        threading.Thread(target=self._watch, daemon=True).start()

    def _read_err(self):
        try:
            for raw in self.proc.stderr:
                self.stderr.append(raw.decode("utf-8", "replace").rstrip())
                del self.stderr[:-40]
        except (OSError, ValueError):
            pass

    def _read_out(self):
        try:
            for raw in self.proc.stdout:
                try:
                    self._line(raw)
                except Exception as e:  # noqa: BLE001 - keep reading whatever one line does
                    self.push({"kind": "raw", "text": f"(a line the UI could not handle: {e})"})
        except (OSError, ValueError):
            pass

    def _line(self, raw):
        line = raw.decode("utf-8", "replace").strip()
        if not line:
            return
        try:
            event = json.loads(line)
        except ValueError:
            event = {"type": "raw", "text": line[:2000]}
        self.ctx.append_state(f"runs/{self.id}.jsonl", event)
        if isinstance(event, dict) and event.get("type") == "result":
            self.result = event
        s = summarise(event)
        for item in s if isinstance(s, list) else [s] if s else []:
            if item["kind"] == "text":
                self.record["last_text"] = item["text"]
            self.push(item)

    def _watch(self):
        code = None
        try:
            limit = (_num(self.record.get("timeout_minutes")) or DEFAULTS["timeout_minutes"]) * 60
            deadline = time.monotonic() + limit
            while True:
                try:
                    code = self.proc.wait(timeout=max(0.05, min(1.0, deadline - time.monotonic())))
                    break
                except subprocess.TimeoutExpired:
                    if time.monotonic() >= deadline and not self.stopped:
                        self.stop("timed out")
            # `claude` has exited. Anything it left behind (a background command, a grandchild) goes now:
            # it could hold stdout open, and the readers, and so the run, would never end.
            self.kill_all()
            end = time.monotonic() + READER_GRACE
            for th in self.readers:
                th.join(timeout=max(0.0, end - time.monotonic()))
            for th, pipe in zip(self.readers, (self.proc.stderr, self.proc.stdout)):
                if th.is_alive():  # closing a pipe a thread is reading would block: leave it to the daemon
                    self.warn("the run's output was still open after every process had ended; stopped reading it")
                    continue
                try:
                    pipe.close()
                except OSError:
                    pass
        except Exception as e:  # noqa: BLE001 - the run must still end
            self.warn(f"the UI hit an error while watching the run: {e!r}")
            try:
                self.kill_all()
            except Exception:  # noqa: BLE001
                pass
        finally:
            self.finish(code)

    def kill_all(self):
        """Kill every process this run started (the job), whether or not `claude` itself is still there."""
        if self.job:
            try:
                self.job.kill()
                return
            except OSError:
                pass
        if self.proc is not None and self.proc.poll() is None:
            kill_tree(self.proc.pid)

    def stop(self, why):
        if self.done:
            return
        if self.proc is None or self.proc.poll() is None:
            if not self.stopped:
                self.stopped = why
                self.push({"kind": "stop", "text": why})
        if self.proc is not None:
            self.kill_all()

    def finish(self, code):
        """Wrap the run up. Whatever fails here, the run ends with a status and leaves _active."""
        rec = self.record
        try:
            self._wrap_up(code)
        except Exception as e:  # noqa: BLE001
            self.warn(f"the UI hit an error while wrapping up the run: {e}")
            rec["status"] = "failed"
        finally:
            if rec.get("status") == "running":
                rec["status"] = "failed"
            rec["ended"] = rec.get("ended") or now_iso()
            self.done = True
            if self.job:
                try:
                    self.job.close()
                except OSError:
                    pass
            try:
                self.save()
            except Exception as e:  # noqa: BLE001 - leave _active even when the record can't be written
                print(f"helm-ui: could not save run record {self.id}: {e}", file=sys.stderr)
            self.push({"kind": "done", "text": rec["status"]})
            with _lock:
                _active.pop(self.id, None)
            with self.cond:
                self.cond.notify_all()

    def _wrap_up(self, code):
        rec = self.record
        res = self.result if isinstance(self.result, dict) else {}
        rec["exit_code"] = code
        rec["ended"] = now_iso()
        for step in (self._check_state, self._check_config):  # each on its own: one failing doesn't skip the other
            try:
                step()
            except Exception as e:  # noqa: BLE001
                self.warn(f"the UI could not finish a safety check: {e}")
        rec["cost_usd"] = _num(res.get("total_cost_usd"))
        reason = res.get("terminal_reason")
        rec["terminal_reason"] = reason if isinstance(reason, str) else None
        rec["denials"] = denials(res.get("permission_denials"))
        if res.get("result") and isinstance(res.get("result"), str):
            rec["last_text"] = res["result"][:2000]
        rec["stderr_tail"] = "\n".join(self.stderr[-15:])
        after = snapshot(self.ctx)
        rec["files"] = changed(self.before, after)
        rec["deleted"] = sorted(k for k in self.before if k not in after)
        if rec["deleted"]:
            self.warn("the run deleted Markdown files that were in output_dir before it started: "
                      + ", ".join(rec["deleted"]))
        _audience, why = share_request(rec["args"])
        if why and rec["files"]:
            self.warn(why)
        checks = {}
        for f in rec["files"]:
            try:
                checks[f] = check_report(self.ctx, f, rec["args"])
            except Exception as e:  # noqa: BLE001
                bad = {"ok": False, "exit": None, "output": f"the check could not run: {e}"}
                checks[f] = {"claims": bad, "drift": dict(bad)}
            if checks[f]["claims"].get("other_config"):
                self.warn(f"{f} names another config ({checks[f]['claims'].get('config') or 'none'}), not the "
                          "one this run used: its Checks were not re-run (as on the report's own page)")
        rec["checks"] = checks
        rec["status"] = status_of(rec, res, self.stopped)

    def _check_state(self):
        """security.md #2: the run may not write the UI's own state (share passes, claims caches, run
        records). The command denies it; this catches what got through. A file under .helm-ui/ that
        changed during the run and that the UI didn't write itself is listed; a cache one is deleted
        (the UI works it out again), anything else (settings.json, another run's record) is kept and flagged."""
        mine = {f"runs/{self.id}.json", f"runs/{self.id}.jsonl"}
        suspects = []
        for rel, st in state_snapshot(self.ctx).items():
            if rel in mine or rel.endswith(".tmp") or self.before_state.get(rel) == st:
                continue
            if core.own_write((self.ctx.state_dir / rel).resolve()) == st:
                continue
            suspects.append(rel)
        removed = []
        for rel in suspects:
            if rel.split("/", 1)[0] in ("share", "cache"):
                try:
                    (self.ctx.state_dir / rel).unlink()
                    removed.append(rel)
                except OSError:
                    pass
        self.record["state_changed"] = sorted(suspects)
        if suspects:
            kept = [r for r in suspects if r not in removed]
            self.warn("files under .helm-ui/ changed during the run and the UI did not write them: "
                      + ", ".join(sorted(suspects))
                      + (f". Deleted the cached ones ({', '.join(sorted(removed))}); they are worked out again"
                         if removed else "")
                      + (f". Kept, check them by hand: {', '.join(sorted(kept))}" if kept else ""))

    def _check_config(self):
        sha, _, _ = config_now(self.ctx)
        if self.config_sha and sha != self.config_sha:
            self.record["config_changed"] = True
            self.warn("the config file changed while the run was going: the run may have read the new "
                      "version, not the one that was checked; plan it again to be sure")


def denials(items):
    """result.permission_denials as [{tool, input}], whatever shape the items have."""
    out = []
    for d in items if isinstance(items, list) else []:
        if isinstance(d, dict):
            inp = d.get("tool_input")
            what = (inp.get("file_path") or inp.get("command") or "") if isinstance(inp, dict) else (inp or "")
            out.append({"tool": _short(d.get("tool_name") or "", 80), "input": _short(what)})
        else:
            out.append({"tool": _short(d, 80), "input": ""})
    return out


AUDIENCES = ("leads", "manager")


def share_request(args):
    """(audience, why) for a run's arguments: the --share audience share-check will check, and why it
    won't be checked when the arguments ask for it but can't be followed (no audience, one share-check
    doesn't know, quotes that don't close). (None, None) when there is no --share."""
    try:
        parts = shlex.split(args)
    except ValueError:
        if "--share" in args:
            return None, "--share was given but the arguments can't be split (a quote isn't closed), so share-check was not run"
        return None, None
    for i, a in enumerate(parts):
        if a == "--share":
            if i + 1 >= len(parts):
                return None, "--share was given with no audience, so share-check was not run"
            audience = parts[i + 1]
        elif a.startswith("--share="):
            audience = a.split("=", 1)[1]
        else:
            continue
        if audience in AUDIENCES:
            return audience, None
        return None, (f"--share {audience}: share-check knows only {' and '.join(AUDIENCES)}, "
                      "so it was not run; the report is not checked as shareable")
    return None, None


def share_audience(args):
    return share_request(args)[0]


def _report_config(ctx, path):
    """(the header's Config value, whether it is the config in force) for a report, or None for a
    file with no report header or one that can't be read (claims-check then says what is wrong)."""
    import report_parts as rp  # scripts/ is on sys.path (core puts it there)
    try:
        parsed = rp.read_report(path)
    except rp.ReportError:
        return None
    if not (parsed.get("config") or parsed.get("tier")):
        return None
    return parsed.get("config"), bool(parsed.get("config")) and rp.config_matches(parsed["config"], str(ctx.config_path))


def check_report(ctx, rel, args):
    """claims-check and drift-check on one written report (share-check when the run had --share).
    A report whose `Config:` is not the config in force gets no claims re-check, as on its own page
    (report_parts.config_matches): its claims result says other_config instead."""
    path = ctx.output_dir / rel
    out = {}
    header = _report_config(ctx, path)
    if header is not None and not header[1]:
        out["claims"] = {"ok": None, "other_config": True, "config": header[0], "exit": None,
                         "output": f"built with config '{header[0] or '(none)'}', not the one in force: "
                                   "its Checks are not re-run with this one"}
    for name, extra in (("claims", []), ("drift", [])):
        if name in out:
            continue
        r = ctx.run_python([f"scripts/{name}-check.py", path, *extra], timeout=900)
        out[name] = {"ok": r.returncode == 0, "exit": r.returncode, "output": (r.stdout + r.stderr)[-3000:]}
    audience = share_audience(args)
    if audience in AUDIENCES:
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
    if any((not c["claims"]["ok"] and not c["claims"].get("other_config")) or not c["drift"]["ok"] for c in checks):
        return "report has check failures"
    if any("share" in c and not c["share"]["ok"] for c in checks):
        return "not shareable"
    if rec["denials"]:
        return "finished with denials"
    return "done"


def running():
    """The run this server is running, or None (see live_orphan for one from before a restart)."""
    with _lock:
        return next(iter(_active.values()), None)


def live_orphan(ctx):
    """The record of a run from before a server restart whose process is still alive (checked by pid
    and creation time), or None. It counts as running: one run at a time."""
    for rec in records(ctx):
        if rec.get("orphaned"):
            return rec
    return None


def start(ctx, plan_id):
    if not isinstance(plan_id, str):
        plan_id = ""
    with _lock:
        _prune_plans()
        p = _plans.get(plan_id)
        if p is None:
            raise HttpError(404, "no such plan (plans expire after 15 minutes): plan the run again")
        if _active:
            raise HttpError(409, "another run is going: one run at a time")
    if live_orphan(ctx):
        raise HttpError(409, "another run is going (one started before the UI restarted): cancel it first")
    sha, cfg, err = config_now(ctx)
    if sha != p.get("config_sha256"):
        with _lock:
            _plans.pop(plan_id, None)
        raise HttpError(409, "the config changed since this plan: plan the run again")
    found, _, _ = config_checks(ctx, p["keys"], cfg, err)
    if found:
        with _lock:
            _plans.pop(plan_id, None)
        raise HttpError(409, "the config no longer passes the checks: " + "; ".join(found))
    with _lock:
        p = _plans.pop(plan_id, None)
        if p is None:
            raise HttpError(404, "no such plan (plans expire after 15 minutes): plan the run again")
        if _active:
            _plans[plan_id] = p
            raise HttpError(409, "another run is going: one run at a time")
        run = Run(ctx, p)
        _active[run.id] = run
    try:
        run.start()
    except Exception as e:  # noqa: BLE001 - a run that can't start must not stay in _active
        run.kill_all()
        run.done = True
        if run.job:
            run.job.close()
        run.record.update(status="failed", ended=now_iso(), last_text=f"could not start claude: {e}")
        try:
            run.save()
        finally:
            with _lock:
                _active.pop(run.id, None)
    return run.record


# -- records ----------------------------------------------------------------------

_UNREADABLE = object()


def records(ctx):
    """Every run record, newest first. A `running` record no live run owns is `orphaned` when its
    process is still alive and is the same process (pid and creation time); otherwise it becomes
    `interrupted` (written once). A record that can't be read is listed as `broken`; it never
    stops the list loading."""
    folder = ctx.state_dir / "runs"
    out = []
    live = {r.id for r in list(_active.values())}
    for f in sorted(folder.glob("*.json"), reverse=True) if folder.is_dir() else []:
        try:
            rec = ctx.read_state(f"runs/{f.name}", _UNREADABLE)
            if not isinstance(rec, dict):
                out.append({"id": f.stem, "status": "broken", "skill": None, "args": "",
                            "broken": "the record can't be read as a JSON object"})
                continue
            if not isinstance(rec.get("id"), str) or not RUN_ID.fullmatch(rec["id"]):
                rec["id"] = f.stem  # an older or damaged record: its file name is its id (links and GET use it)
            if rec.get("status") == "running" and rec.get("id") not in live:
                if same_process(rec.get("pid"), rec.get("pid_created")):
                    rec["orphaned"] = True
                else:
                    rec["status"] = "interrupted"
                    rec["ended"] = rec.get("ended") or now_iso()
                    rec.pop("orphaned", None)
                    try:
                        ctx.write_state(f"runs/{f.name}", rec)
                    except (OSError, ValueError):
                        pass  # shown as interrupted anyway; written next time
            out.append(rec)
        except Exception as e:  # noqa: BLE001
            out.append({"id": f.stem, "status": "broken", "skill": None, "args": "",
                        "broken": f"{type(e).__name__}: {e}"})
    return out


def record(ctx, run_id):
    if not RUN_ID.fullmatch(run_id or ""):
        raise HttpError(404, "no such run")
    for rec in records(ctx):
        if rec.get("id") == run_id:
            return rec
    raise HttpError(404, "no such run")


def event_log(ctx, run_id, limit=2000):
    """The summarised events of a finished run, read back from its .jsonl. A line that isn't JSON is
    skipped; one of an unexpected shape is shown as raw text."""
    path = ctx.state_dir / "runs" / f"{run_id}.jsonl"
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                s = summarise(event)
                out.extend(s if isinstance(s, list) else [s] if s else [])
    except OSError:
        pass
    return out[-limit:]


# -- endpoints --------------------------------------------------------------------

@route("GET", "/api/runs/status")
def api_status(ctx, req):
    r = running()
    return {"claude": claude_status(ctx), "settings": settings(ctx),
            "running": r.record if r else live_orphan(ctx)}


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
    if rec.get("orphaned"):
        if same_process(rec.get("pid"), rec.get("pid_created")):  # checked again just before the kill
            kill_tree(rec["pid"])
            rec.update(status="cancelled", ended=now_iso())
            rec.pop("orphaned", None)
            ctx.write_state(f"runs/{rid}.json", rec)
            return {"ok": True}
        rec.update(status="interrupted", ended=rec.get("ended") or now_iso())
        rec.pop("orphaned", None)
        ctx.write_state(f"runs/{rid}.json", rec)
        raise HttpError(409, "that run's process is gone: marked interrupted")
    raise HttpError(409, "that run is not running")


@route("GET", r"/api/runs/(?P<id>[0-9A-Za-z-]+)/events")
def api_events(ctx, req):
    """SSE: the run's progress lines from index `from`, then `done` with the record."""
    rid = req.params["id"]
    live = _active.get(rid)
    raw = req.arg("from", "0") or "0"
    if not raw.isascii() or not raw.isdigit():
        raise HttpError(400, "from must be a whole number of lines, 0 or more")
    start_at = int(raw)
    rec = None if live else record(ctx, rid)  # an unknown run is a 404 here, before the stream's 200

    def gen():
        if not live:
            for item in event_log(ctx, rid)[start_at:]:
                yield "line", item
            yield "done", rec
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
