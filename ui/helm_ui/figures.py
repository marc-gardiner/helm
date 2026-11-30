"""Figure explorer and fact history (plans/helm-ui.md, "Figure explorer", "Fact history").

Importable (Home's pinned figures call run() and fact()) and served as:

    GET  /api/figures                       the scripts whose --help offers --json
    GET  /api/figures/run?script=&args=     a script's --json: from the cache, run only for test data
    POST /api/figures/run {script, args, refresh}   an explicit run (always allowed)
    GET  /api/facts/<fact id>               the fact across every report's Figures table

Rules: a script is run as an argument list (no shell) from scripts/ only; a write flag or
redirect is refused with the test claims-check.py uses for a Check (check_command, which
calls check-config's command_file_write), and so is --config (the config is fixed for the
server's life). Results are cached under <output_dir>/.helm-ui/cache/figures/ by script,
args, script mtime and config mtime, for TTL seconds. With a config that reads real data
nothing runs on page load: the GET gives the cache or "not run yet" (decision 2).
Fact history reads Figures tables with report_parts and classifies changes by
drift-check.compare()'s rules; it computes no figure. Standard library only.
"""

import datetime as dt
import hashlib
import json
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import core
from .core import SCRIPTS, HttpError, load_script, route  # core puts scripts/ on sys.path

import report_parts as rp  # noqa: E402  (scripts/report_parts.py)

TTL = 300  # seconds a cached --json result stays fresh (plans/helm-ui.md, "Checks and caching")
NOT_FIGURE = {"check-config"}  # offers --json but checks a config; reads no source data
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")  # a script name: no path, no dot, no snake_case helper
UI_FLAGS = {"--json", "--fact", "--facts", "-h", "--help"}  # the UI adds --json / --fact itself
TIERS = ("private", "internal", "shareable")
UNKNOWN_TIER = "unknown, treated as private"

claims = load_script("claims-check")
cc = load_script("check-config")


def now_iso():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


# -- the script list ----------------------------------------------------------

_help = {}  # name -> (mtime_ns, parsed help)
_help_lock = threading.Lock()


def parse_help(text):
    """{usage, description, flags[]} from argparse --help text. Each flag is
    {name, flags[], help, positional}."""
    lines = text.splitlines()
    i, usage = 0, []
    while i < len(lines) and (not usage or lines[i].startswith(" ")) and lines[i].strip():
        usage.append(lines[i].strip())
        i += 1
    desc, section, flags = [], None, []
    for line in lines[i:]:
        if re.match(r"^\S.*:$", line):
            section = line[:-1].lower()
            continue
        if section is None:
            desc.append(line.strip())
            continue
        m = re.match(r"^ {2}(\S.*?)(?:\s{2,}(.*))?$", line)
        if m:
            name = m.group(1).strip()
            flags.append({"name": name, "flags": re.findall(r"(?<![\w-])--?[A-Za-z][\w-]*", name.split(" {")[0]),
                          "help": (m.group(2) or "").strip(), "positional": section.startswith("positional")})
        elif line.startswith("   ") and flags:
            flags[-1]["help"] = (flags[-1]["help"] + " " + line.strip()).strip()
    for f in flags:
        if f["positional"]:
            f["flags"] = []
        f["refused"] = next((why for why in (flag_refusal(x) for x in f["flags"]) if why), None)
        f["added_by_ui"] = any(x in UI_FLAGS for x in f["flags"])
    usage_text = re.sub(r"\s+", " ", " ".join(usage)).removeprefix("usage: ")
    description = re.sub(r"\s+", " ", " ".join(desc)).strip()
    required = required_args(usage_text)
    return {"usage": usage_text, "description": description, "flags": flags, "required": required,
            "needs": needs_text(required)}


def required_args(usage):
    """What argparse's usage line says must be given: [[alternative, ...], ...], one list per
    requirement. `(--person P | --meeting M | --list)` is one requirement with three alternatives;
    a bare positional (`report`) or a flag outside brackets is one with one. [...] is optional."""
    text = usage.split(" ", 1)[1] if " " in usage else ""  # drop the program name
    out, depth, i, tokens = [], 0, 0, []
    while i < len(text):
        ch = text[i]
        if ch in "[(" and depth == 0:
            close = "]" if ch == "[" else ")"
            j, d = i, 0
            while j < len(text):
                if text[j] in "[(":
                    d += 1
                elif text[j] in "])":
                    d -= 1
                    if d == 0:
                        break
                j += 1
            if ch == "(" and text[j:j + 1] == close:
                alts = [a.strip().split(" ")[0] for a in text[i + 1:j].split("|") if a.strip()]
                if alts:
                    out.append(alts)
            i = j + 1
            continue
        if ch.isspace():
            i += 1
            continue
        j = i
        while j < len(text) and not text[j].isspace() and text[j] not in "[(":
            j += 1
        tokens.append(text[i:j])
        i = j
    k = 0
    while k < len(tokens):
        t = tokens[k]
        if t.startswith("-"):
            out.append([t])
            if k + 1 < len(tokens) and not tokens[k + 1].startswith("-"):
                k += 1  # its metavar
        elif t not in ("...",):
            out.append([t])
        k += 1
    return out


def needs_text(required):
    """"one of --person, --meeting or --list" for required_args()' output, or None."""
    parts = []
    for alts in required or []:
        names = [a if a.startswith("-") else f"the {a} argument" for a in alts]
        parts.append(names[0] if len(names) == 1 else
                     "one of " + ", ".join(names[:-1]) + " or " + names[-1])
    return " and ".join(parts) or None


def _script_help(ctx, path):
    mtime = path.stat().st_mtime_ns
    with _help_lock:
        hit = _help.get(path.stem)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        r = ctx.run_python([f"scripts/{path.name}", "--help"], timeout=60)
        text = r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        text = ""
    parsed = parse_help(text) if "--json" in text else None
    with _help_lock:
        _help[path.stem] = (mtime, parsed)
    return parsed


def list_scripts(ctx):
    """Every script in scripts/ whose --help offers --json (not check-config, not the snake_case
    helpers), as {name, description, usage, flags[]}, sorted by name. --help is cached by file mtime."""
    paths = [p for p in sorted(SCRIPTS.glob("*.py")) if NAME.fullmatch(p.stem) and p.stem not in NOT_FIGURE]
    with ThreadPoolExecutor(max_workers=8) as pool:
        helps = list(pool.map(lambda p: _script_help(ctx, p), paths))
    return [{"name": p.stem, **h} for p, h in zip(paths, helps) if h]


def script_names(ctx):
    return {s["name"] for s in list_scripts(ctx)}


# -- refusing what must not run ----------------------------------------------

def flag_refusal(arg):
    """Why one argument is refused (a write flag, --config), or None."""
    name = str(arg).split("=", 1)[0].lower()
    if len(name) > 2 and name.startswith("--") and "--config".startswith(name):
        return "--config is refused: the config is fixed for the UI session (restart the UI to switch)"
    w = cc.command_file_write(str(arg))
    if w:
        return f"refused: '{w}' writes a file, and the UI is read-only"
    return None


def ui_flag_refusal(arg):
    """Why an argument typed in the explorer is refused because the UI adds that flag itself:
    --fact/--facts (and argparse's shortenings of them) would change the output's shape to one
    bare value, which the explorer would show as "No facts". None when allowed."""
    name = str(arg).split("=", 1)[0].lower()
    if len(name) >= 4 and name.startswith("--fa") and ("--fact".startswith(name) or "--facts".startswith(name)):
        return ("--fact is refused here: the explorer shows every fact. Use the fact filter under the "
                "result, or a fact's link for its history")
    return None


def outside_file(ctx, arg):
    """Why an argument naming a file outside the repo and output_dir is refused (a script such as
    goal-check prints from the file it reads, so the browser must not be able to point it anywhere)."""
    value = str(arg).split("=", 1)[1] if str(arg).startswith("--") and "=" in str(arg) else str(arg)
    if not value or value.startswith("-"):
        return None
    if value[:2] in ("\\\\", "//", "\\/", "/\\"):
        # a UNC path (\\host\share, \\?\, \\.\): refused by its text, before touching the
        # filesystem, so the server itself never opens a connection to that host
        return f"refused: '{value}' is a network or device path"
    try:
        p = Path(value) if Path(value).is_absolute() else core.REPO / value
        if not p.exists():
            return None
        p = p.resolve()
    except (OSError, ValueError):
        return None
    for root in (core.REPO.resolve(), ctx.output_dir):
        if p == root or root in p.parents:
            return None
    return f"refused: '{value}' is outside the repo and output_dir"


def refusal(ctx, script, args, extra=()):
    """Why `python scripts/<script>.py <args>` must not run, or None. The same test claims-check.py
    applies to a Check (check_command: a script in scripts/, no write flag or redirect), plus: a known
    figure script by bare name, an argument list of strings, and no --config."""
    if not isinstance(script, str) or not script:
        return "name a script (?script=<name>&args=<JSON list>)"
    if not NAME.fullmatch(script):
        return f"'{script}' is not a script name: give the bare name, no path or .py"
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        return "args must be a list of strings"
    if any("\x00" in a or "\n" in a or "\r" in a for a in args):
        return "an argument holds a control character"
    if script not in script_names(ctx):
        return f"'{script}' is not a figure script in scripts/ (one whose --help offers --json)"
    for a in args:
        why = ui_flag_refusal(a)
        if why:
            return why
    for a in [*args, *extra]:
        why = flag_refusal(a)
        if why:
            return why
        why = outside_file(ctx, a)
        if why:
            return why
    command = " ".join([f"python scripts/{script}.py", *args, *extra])
    argv, why = claims.check_command(command)
    if argv is None:
        return f"refused: {why}"
    return None


# -- running, with the cache ---------------------------------------------------

def _cache_rel(ctx, kind, script, args):
    cfg_mtime = ctx.config_path.stat().st_mtime_ns if ctx.config_path.is_file() else 0
    script_mtime = (SCRIPTS / f"{script}.py").stat().st_mtime_ns
    key = json.dumps([kind, script, args, str(ctx.config_path), cfg_mtime, script_mtime])
    return f"cache/figures/{hashlib.sha256(key.encode('utf-8')).hexdigest()[:32]}.json"


def _result(script, args, command, **kw):
    out = {"script": script, "args": args, "command": command, "json": None, "facts": {}, "tier": None,
           "tier_note": None, "sources_read": [], "ran_at": None, "cached": False, "stale": False,
           "not_run": False, "refused": False, "error": None, "exit_code": None, "needs_args": None}
    out.update(kw)
    return out


def needs_message(what):
    return f"Needs {what}. Type it above and press Run."


def needs_from_failure(help_, code, message):
    """What a script run with no arguments said it needs, from its error text, or None: argparse's
    `error: ...` line (exit 2), or a last line naming one of the script's own flags (a script that
    checks its arguments itself, such as code-pain-match's "give --map ...")."""
    lines = [ln.strip() for ln in (message or "").splitlines() if ln.strip()]
    if not lines or not code:
        return None
    last = lines[-1]
    if code == 2 and "error: " in last:
        return last.split("error: ", 1)[1]
    own = {x for f in (help_ or {}).get("flags", []) if not f["added_by_ui"] and not f["refused"] for x in f["flags"]}
    if any(re.search(rf"(?<![\w-]){re.escape(x)}(?![\w-])", last) for x in own):
        return re.sub(r"^[\w.-]+(?:\.py)?: ", "", last)
    return None


def script_help(ctx, script):
    """The parsed --help of one figure script (cached), or None."""
    path = SCRIPTS / f"{script}.py"
    return _script_help(ctx, path) if NAME.fullmatch(script or "") and path.is_file() else None


def tier_fields(data):
    """(tier, tier_note) from a script's JSON: its `tier`; "unknown" (treated as private) when the
    JSON has none or an unknown word; None when the run read no source (sources_read is [])."""
    if not isinstance(data, dict) or "tier" not in data:
        return "unknown", UNKNOWN_TIER
    t = data["tier"]
    if t in TIERS:
        return t, None
    if t is None and data.get("sources_read") == []:
        return None, "no source read"
    return "unknown", UNKNOWN_TIER


def _execute(ctx, script, args, flag_args, timeout):
    argv = [f"scripts/{script}.py", *args, *flag_args]
    started = time.time()
    try:
        r = ctx.run_python(argv, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"timed out after {timeout} s", None, started
    except OSError as e:
        return None, f"could not start: {e}", None, started
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).strip()
        return r.stdout, f"exit {r.returncode}: {msg[-1500:]}", r.returncode, started
    return r.stdout, None, 0, started


def run(ctx, script, args=(), refresh=False, allow_run=True, ttl=TTL, timeout=120):
    """A figure script's --json, as
        {script, args, command, json, facts, tier, tier_note, sources_read, ran_at, cached, stale,
         not_run, refused, error, exit_code}
    `json` is the whole output (facts included), or None. `cached` is True when the result came
    from <output_dir>/.helm-ui/cache/; `stale` when that cache is older than `ttl` seconds (served
    only because running is not allowed). `not_run` is True when nothing is cached and running is
    not allowed. A refused script or argument gives refused True and the reason in `error`; it is
    never run. Never raises for a bad script or argument, so a caller can show "unknown"."""
    args = list(args) if isinstance(args, (list, tuple)) else args
    args = [a for a in args if a != "--json"] if isinstance(args, list) else args
    command = " ".join(["python", f"scripts/{script}.py", *map(str, args if isinstance(args, list) else []), "--json"])
    why = refusal(ctx, script, args)
    if why:
        return _result(script, args, command, refused=True, error=why)
    help_ = script_help(ctx, script)
    if not args and help_ and help_.get("needs"):
        # its usage line names a required argument: running it bare only prints argparse's error
        return _result(script, args, command, not_run=True, needs_args=needs_message(help_["needs"]))
    rel = _cache_rel(ctx, "json", script, args)
    hit = ctx.read_state(rel)
    fresh = bool(hit) and time.time() - hit.get("ran_ts", 0) < ttl
    if hit and (fresh and not refresh or not allow_run):
        out = {k: v for k, v in hit.items() if k != "ran_ts"}
        return {**out, "cached": True, "stale": not fresh}
    if not allow_run:
        return _result(script, args, command, not_run=True)
    stdout, error, code, started = _execute(ctx, script, args, ["--json"], timeout)
    data = None
    if stdout is not None and error is None:
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError:
            error = "the script printed no JSON"
    tier, note = tier_fields(data)
    facts = data.get("facts") if isinstance(data, dict) and isinstance(data.get("facts"), dict) else {}
    sources = data.get("sources_read") if isinstance(data, dict) and isinstance(data.get("sources_read"), list) else []
    needs = None
    if not args and error and code:
        said = needs_from_failure(help_, code, error.split(": ", 1)[1] if ": " in error else error)
        needs = needs_message(f"arguments: {said.rstrip('.')}") if said else None
    out = _result(script, args, command, json=data, facts=facts, tier=tier, tier_note=note,
                  sources_read=sources, ran_at=now_iso(), error=error, exit_code=code, needs_args=needs)
    ctx.write_state(rel, {**out, "ran_ts": started})
    return out


def fact(ctx, script, args, fact_id, refresh=False, allow_run=True, ttl=TTL, timeout=120):
    """One value through the script's `--fact <id>`, as
        {script, args, command, fact, value, ran_at, cached, stale, not_run, refused, error}
    Cached and refused as run() is. `value` is what the script printed (trimmed), or None."""
    args = list(args) if isinstance(args, (list, tuple)) else args
    command = " ".join(["python", f"scripts/{script}.py", *map(str, args if isinstance(args, list) else []),
                        "--fact", str(fact_id)])
    base = {"script": script, "args": args, "command": command, "fact": fact_id, "value": None,
            "ran_at": None, "cached": False, "stale": False, "not_run": False, "refused": False, "error": None}
    if not isinstance(fact_id, str) or not fact_id or fact_id.startswith("-") or any(c.isspace() for c in fact_id):
        return {**base, "refused": True, "error": "a fact id is one word that does not start with '-'"}
    why = refusal(ctx, script, args, extra=("--fact", fact_id))
    if why:
        return {**base, "refused": True, "error": why}
    rel = _cache_rel(ctx, "fact", script, [*args, fact_id])
    hit = ctx.read_state(rel)
    fresh = bool(hit) and time.time() - hit.get("ran_ts", 0) < ttl
    if hit and (fresh and not refresh or not allow_run):
        return {**{k: v for k, v in hit.items() if k != "ran_ts"}, "cached": True, "stale": not fresh}
    if not allow_run:
        return {**base, "not_run": True}
    stdout, error, _code, started = _execute(ctx, script, args, ["--fact", fact_id], timeout)
    out = {**base, "value": stdout.strip() if stdout is not None and error is None else None,
           "ran_at": now_iso(), "error": error}
    ctx.write_state(rel, {**out, "ran_ts": started})
    return out


# -- fact history ----------------------------------------------------------------

_parsed = {}  # path -> ((mtime_ns, size), parsed report or None)


def reports(ctx):
    """[(path, parsed)] for every .md under output_dir (any depth, as drift-check reads them), not
    .helm-ui/; parsed is None for a file that isn't readable text. Parses are cached by mtime + size."""
    out = []
    if not ctx.output_dir.is_dir():
        return out
    state = ctx.state_dir.resolve()
    root = ctx.output_dir.resolve()
    for p in sorted(ctx.output_dir.rglob("*.md")):
        if not p.is_file():
            continue
        real = p.resolve()
        if state in real.parents or root not in real.parents:
            continue  # .helm-ui/, or reached through a link or junction to a folder outside output_dir
        st = p.stat()
        sig = (st.st_mtime_ns, st.st_size)
        hit = _parsed.get(p)
        if hit is None or hit[0] != sig:
            try:
                parsed = rp.read_report(p)
            except rp.ReportError:
                parsed = None
            hit = (sig, parsed)
            _parsed[p] = hit
        out.append((p, hit[1]))
    return out


def _rows(parsed, fact_id):
    return [r for r in (parsed or {}).get("figures", []) if r.get("fact_id", "") == fact_id]


def fact_history(ctx, fact_id):
    """Every report under output_dir whose Figures table has `fact_id`, newest As of first:
        {report, title, as_of, value, figure, source, check, tier, config, status,
         contradictions[], changes[]}
    `report` is the path relative to output_dir (the report id). `value` is the report's first row
    for the fact, as drift-check takes it. status is CONTRADICTION when drift-check.compare() on
    that report would list one for this fact (an earlier-or-same report, same As of or a date
    missing, different value), else CHANGED when it would list a change (an earlier As of,
    different value), else None. contradictions/changes are [{report, as_of, value}]."""
    cited = [(p, parsed, rows) for p, parsed in reports(ctx) if (rows := _rows(parsed, fact_id))]
    out = []
    for p, parsed, rows in cited:
        a, value = parsed["as_of"], rows[0].get("value", "")
        contradictions, changes = [], []
        for other, oparsed, orows in cited:
            if other.resolve() == p.resolve():
                continue
            b = oparsed["as_of"]
            if a and b and b > a:
                continue  # a later report: compare() doesn't call it earlier
            for row in orows:
                if rp.same_value(value, row.get("value", "")):
                    continue
                hit = {"report": ctx.rel(other), "as_of": b, "value": row.get("value", "")}
                (contradictions if not (a and b) or a == b else changes).append(hit)
        row = rows[0]
        out.append({"report": ctx.rel(p), "title": parsed.get("title"), "as_of": a, "value": value,
                    "figure": row.get("figure"), "source": row.get("source"), "check": row.get("check"),
                    "explore": explore_target(row.get("check"), fact_id),
                    "tier": parsed.get("tier"), "config": parsed.get("config"),
                    "status": "CONTRADICTION" if contradictions else "CHANGED" if changes else None,
                    "contradictions": contradictions, "changes": changes})
    out.sort(key=lambda e: e["report"])
    out.sort(key=lambda e: e["as_of"] or "", reverse=True)
    return out


def explore_target(check, fact_id):
    """{script, args} to open a Figures row's Check in the explorer (its --fact pair dropped), or None
    when the Check isn't one claims-check.py would run."""
    if not check:
        return None
    argv, _why = claims.check_command(check)
    if argv is None:
        return None
    rest, args = argv[2:], []
    i = 0
    while i < len(rest):
        if rest[i] == "--fact":
            i += 2
            continue
        if not rest[i].startswith("--fact="):
            args.append(rest[i])
        i += 1
    return {"script": Path(argv[1]).stem, "args": args}


def live_values(ctx, fact_id):
    """[{script, args, value, ran_at, stale, tier}] for every figure-script run in the explorer's cache
    whose facts hold `fact_id`, from the cache only (nothing runs, so real data is safe). Only entries
    the cache would still serve for the config and script as they are now; stale: older than the TTL."""
    folder = ctx.state_dir / "cache" / "figures"
    out = []
    for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        hit = ctx.read_state(f"cache/figures/{f.name}")
        if not isinstance(hit, dict) or not isinstance(hit.get("facts"), dict) or fact_id not in hit["facts"]:
            continue
        script, args = hit.get("script"), hit.get("args")
        if not isinstance(script, str) or not NAME.fullmatch(script) or not isinstance(args, list):
            continue
        try:
            if _cache_rel(ctx, "json", script, args) != f"cache/figures/{f.name}":
                continue  # written for an older config or script: not what the explorer would show now
        except OSError:
            continue
        out.append({"script": script, "args": args, "value": hit["facts"][fact_id], "ran_at": hit.get("ran_at"),
                    "stale": time.time() - (hit.get("ran_ts") or 0) >= TTL, "tier": hit.get("tier")})
    return out


def reports_citing(ctx, fact_id):
    """[{report, title, as_of, tier}] for every report whose Figures table has `fact_id`."""
    return [{"report": ctx.rel(p), "title": parsed.get("title"), "as_of": parsed.get("as_of"),
             "tier": parsed.get("tier")}
            for p, parsed in reports(ctx) if _rows(parsed, fact_id)]


# -- endpoints ---------------------------------------------------------------------

def _args_param(raw):
    if raw in (None, ""):
        return []
    try:
        args = json.loads(raw)
    except json.JSONDecodeError:
        return raw  # refusal() says "args must be a list of strings"
    return args


@route("GET", r"/api/figures")
def get_scripts(ctx, req):
    return {"scripts": list_scripts(ctx), "auto_checks": ctx.auto_checks, "ttl": TTL}


@route("GET", r"/api/figures/run")
def get_run(ctx, req):
    """From the cache; runs only when the config reads test data (decision 2)."""
    return run(ctx, req.arg("script", ""), _args_param(req.arg("args")), allow_run=ctx.auto_checks)


@route("POST", r"/api/figures/run")
def post_run(ctx, req):
    body = req.json()
    return run(ctx, body.get("script", ""), body.get("args", []), refresh=bool(body.get("refresh")),
               allow_run=True)


def _example_facts(ctx):
    for _p, parsed in reports(ctx):
        for row in (parsed or {}).get("figures", []):
            if row.get("fact_id"):
                return [f"/api/facts/{row['fact_id']}"]
    return ["/api/facts/no.such-fact"]


@route("GET", r"/api/facts/(?P<id>.+)", examples=_example_facts)
def get_fact(ctx, req):
    fact_id = req.params["id"]
    if "\x00" in fact_id:
        raise HttpError(404, "no such fact")
    return {"fact_id": fact_id, "history": fact_history(ctx, fact_id), "citing": reports_citing(ctx, fact_id),
            "live": live_values(ctx, fact_id)}
