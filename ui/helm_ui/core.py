"""Shared server plumbing: the config in force, the route table, responses, state, subprocesses.

Every other module in helm_ui/ registers its endpoints with @route and is imported at
start-up by load_modules(), so a new screen's API needs no change to server.py.

Rules this file enforces for the whole UI (plans/helm-ui.md, "Security and privacy"):
- the config is fixed for the server's life and passed to every subprocess as HELM_CONFIG;
- subprocesses get an argument list (never a shell), sys.executable, cwd = repo root;
- the UI writes only under <output_dir>/.helm-ui/, never a .md file (drift-check reads every .md).
Standard library only.
"""

import datetime as dt
import importlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

UI = Path(__file__).resolve().parent.parent
REPO = UI.parent
SCRIPTS = REPO / "scripts"
STATIC = UI / "static"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

_scripts = {}


def load_script(name):
    """Import scripts/<name>.py (hyphenated names too) once, as the scripts import each other."""
    if name not in _scripts:
        spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_ui", SCRIPTS / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _scripts[name] = mod
    return _scripts[name]


cc = load_script("check-config")


# -- errors and responses ----------------------------------------------------

class HttpError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


class Response:
    def __init__(self, body=b"", status=200, content_type="application/json; charset=utf-8", headers=None):
        self.body = body if isinstance(body, bytes) else str(body).encode("utf-8")
        self.status, self.content_type, self.headers = status, content_type, dict(headers or {})


def json_response(obj, status=200):
    return Response(json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"), status)


class Stream:
    """A Server-Sent Events response: `events` yields (event name, JSON-able data) pairs."""

    def __init__(self, events):
        self.events = events


# -- the route table ---------------------------------------------------------

ROUTES = []  # (method, compiled pattern, handler, examples)


def route(method, pattern, examples=None):
    """Register `handler(ctx, req)` for METHOD and a full-match regex on the path.
    Named groups become req.params. `examples(ctx)` lists concrete paths for a pattern
    with groups, so --smoke can call it."""
    def wrap(fn):
        ROUTES.append((method, re.compile(pattern), fn, examples))
        return fn
    return wrap


def find_route(method, path):
    allowed = False
    for m, pat, fn, _ in ROUTES:
        hit = pat.fullmatch(path)
        if hit:
            if m == method:
                return fn, hit.groupdict()
            allowed = True
    if allowed:
        raise HttpError(405, "method not allowed")
    raise HttpError(404, "not found")


def load_modules():
    """Import every helm_ui module so their @route calls run (sorted, once)."""
    for f in sorted((UI / "helm_ui").glob("*.py")):
        if f.stem != "__init__":
            importlib.import_module(f"helm_ui.{f.stem}")


class Request:
    def __init__(self, method, path, query, params, body=b"", headers=None):
        self.method, self.path, self.query, self.params = method, path, query, params
        self.body, self.headers = body, headers or {}

    def arg(self, name, default=None):
        return self.query.get(name, default)

    def json(self):
        if not self.body:
            return {}
        try:
            data = json.loads(self.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise HttpError(400, "body is not JSON") from None
        if not isinstance(data, dict):
            raise HttpError(400, "body must be a JSON object")
        return data


# -- the config in force -----------------------------------------------------

def same_path(a, b):
    return os.path.normcase(str(Path(a).resolve())) == os.path.normcase(str(Path(b).resolve()))


class Context:
    """The config in force and what follows from it. Fixed for the server's life."""

    def __init__(self, config_arg=None):
        path, how = cc.choose_config(config_arg)
        self.config_path = Path(path).resolve()
        self.how = how  # cli / env / local / example
        if same_path(self.config_path, cc.EXAMPLE_CONFIG):
            self.label = "example"
        elif same_path(self.config_path, cc.LOCAL_CONFIG):
            self.label = "local"
        else:
            self.label = cc.shown(self.config_path)
        self.config_error = None
        try:
            self.config = tomllib.loads(self.config_path.read_bytes().decode("utf-8-sig"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
            self.config, self.config_error = {}, f"can't read the config: {e}"
        self.today = self._today()
        self.output_dir = cc.resolve_path(self.config.get("output_dir") or ".untracked/").resolve()
        self.state_dir = self.output_dir / ".helm-ui"
        self.real_data = cc.real_data_reasons(self.config, self.config_path) if not self.config_error else []

    def _today(self):
        t = self.config.get("today")
        if isinstance(t, dt.datetime):
            return t.date()
        if isinstance(t, dt.date):
            return t
        if isinstance(t, str) and t:
            try:
                return dt.date.fromisoformat(t[:10])
            except ValueError:
                pass
        return dt.date.today()

    @property
    def auto_checks(self):
        """Re-checks and live figures run on page load only for test data (decision 2)."""
        return not self.real_data

    def summary(self):
        return {"label": self.label, "path": cc.shown(self.config_path), "how": self.how,
                "today": self.today.isoformat(), "output_dir": cc.shown(self.output_dir),
                "real_data": self.real_data, "auto_checks": self.auto_checks, "error": self.config_error}

    # -- subprocesses --

    def env(self):
        env = {**os.environ, "HELM_CONFIG": str(self.config_path), "PYTHONIOENCODING": "utf-8"}
        return env

    def run_python(self, args, timeout=120):
        """Run `python <args>` from the repo root with the config in force. Returns CompletedProcess."""
        return subprocess.run([sys.executable, *map(str, args)], cwd=REPO, env=self.env(), capture_output=True,
                              text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                              timeout=timeout)

    # -- files --

    def output_path(self, rel):
        """The file `rel` (a path relative to output_dir) if it is inside output_dir and not in .helm-ui/;
        else HttpError 404. Never a path outside output_dir, whatever `..` or links it has."""
        if not rel or "\x00" in rel:
            raise HttpError(404, "no such report")
        p = (self.output_dir / rel).resolve()
        try:
            p.relative_to(self.output_dir)
        except ValueError:
            raise HttpError(404, "no such report") from None
        if p == self.state_dir or self.state_dir in p.parents or not p.is_file():
            raise HttpError(404, "no such report")
        return p

    def rel(self, path):
        return Path(path).resolve().relative_to(self.output_dir).as_posix()

    def _state_path(self, rel):
        p = (self.state_dir / rel).resolve()
        if self.state_dir.resolve() not in p.parents:
            raise ValueError(f"state path {rel!r} is outside .helm-ui/")
        if p.suffix.lower() == ".md":
            raise ValueError("the UI never writes a .md file (drift-check reads every .md under output_dir)")
        return p

    def write_state(self, rel, data):
        """Write JSON to <output_dir>/.helm-ui/<rel> atomically (os.replace). Each write has its own temp
        file, writers to one path take turns (a lock per path), and os.replace is retried for a moment on
        PermissionError: Windows refuses it while another process (a reader, antivirus) has the file open."""
        text = json.dumps(data, indent=2, ensure_ascii=False, default=str)
        with _state_lock(self.state_dir / rel):  # before resolving: resolve() mid-replace can go wrong on Windows
            p = self._state_path(rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(f"{p.name}.{os.getpid()}-{_uuid.uuid4().hex[:12]}.tmp")
            try:
                tmp.write_text(text, encoding="utf-8")
                _retry(lambda: os.replace(tmp, p))
            finally:
                try:
                    tmp.unlink()
                except OSError:
                    pass
            _note_own_write(p)
        return p

    def append_state(self, rel, line):
        """Append one JSON line to <output_dir>/.helm-ui/<rel>."""
        text = json.dumps(line, ensure_ascii=False, default=str) + "\n"
        with _state_lock(self.state_dir / rel):
            p = self._state_path(rel)
            p.parent.mkdir(parents=True, exist_ok=True)

            def write():
                with open(p, "a", encoding="utf-8") as f:
                    f.write(text)
            _retry(write)
            _note_own_write(p)
        return p

    def read_state(self, rel, default=None):
        """The JSON at <output_dir>/.helm-ui/<rel>, or `default` when it is missing or can't be read."""
        try:
            with _state_lock(self.state_dir / rel):
                p = self._state_path(rel)
                return json.loads(_retry(lambda: p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return default


# -- state files: one writer at a time per path, retries, the UI's own writes --
# (used by Context.write_state / append_state / read_state above)

import threading as _threading  # noqa: E402
import time as _time  # noqa: E402
import uuid as _uuid  # noqa: E402

_state_locks = {}
_state_locks_guard = _threading.Lock()
_own_writes = {}  # resolved path -> (mtime_ns, size) just after the UI's last write to it


def _state_lock(path):
    """A process-wide lock for one state file (re-entrant, so a reader inside a writer is fine)."""
    key = os.path.normcase(os.path.abspath(path))  # no disk access, so it can't race a writer
    with _state_locks_guard:
        return _state_locks.setdefault(key, _threading.RLock())


def _retry(fn, tries=40, pause=0.05):
    """fn(), retried for about two seconds while Windows says PermissionError (the file is open elsewhere)."""
    for i in range(tries):
        try:
            return fn()
        except PermissionError:
            if i == tries - 1:
                raise
            _time.sleep(pause)


def _note_own_write(path):
    try:
        st = os.stat(path)
    except OSError:
        return
    with _state_locks_guard:
        _own_writes[os.path.normcase(str(path))] = (st.st_mtime_ns, st.st_size)


def own_write(path):
    """(mtime_ns, size) of the UI's last write to `path` in this process, or None. A state file whose
    stat matches this was last written by the UI itself, not by something else."""
    with _state_locks_guard:
        return _own_writes.get(os.path.normcase(str(path)))
