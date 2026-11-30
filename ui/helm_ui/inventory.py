"""Inventory: what Helm reads (sources), what it can do (skills), the figure scripts, and config health.

Everything here is built from files that already exist, so a new key, skill, mode or
script shows up with no change to this code (plans/helm-ui.md, "Discovery"):

    sources(ctx)        one row per docs/SOURCES.md key, plus E3 rows for config keys it doesn't define
    skills(ctx)         one entry per .claude/skills/*/SKILL.md
    skill(ctx, name)    one skill, with the source rows for the keys it reads
    scripts(ctx)        the scripts in scripts/ whose --help offers --json (check-config excluded)
    config_health(ctx)  check-config.py --json: {errors, warnings}, each {code, key, skill, message}

Metadata only: a source's files are listed and dated, never opened. Results are cached by
the mtimes of the config, docs/SOURCES.md, docs/FEATURES.md, each SKILL.md and each script;
script --help output is also kept in <output_dir>/.helm-ui/cache/. Callers get a copy, so
they may change what they get back.

Another SOURCES.md or skills folder (for tests, like check-config's --sources / --skills):
set `ctx.sources_doc` / `ctx.skills_dir`, or HELM_UI_SOURCES / HELM_UI_SKILLS in the
environment. Standard library only. Read-only.
"""

import concurrent.futures
import copy
import datetime as dt
import json
import os
import re
import threading
import time
import tomllib
from pathlib import Path

from .core import REPO, SCRIPTS, HttpError, cc, route

FEATURES_DOC = REPO / "docs" / "FEATURES.md"
HELP_CACHE = "cache/script-help.json"
FILE_KINDS = ("file", "glob", "docs")
MAX_FILES_LISTED = 50
FILES_TTL = 15        # seconds a source's file listing is reused (data files change on their own)
HEALTH_TTL = 60       # seconds check-config's result is reused when nothing it reads has changed
NOT_FIGURE_SCRIPTS = {"check-config"}  # has --json, but it is a check, not a figure script

PILLAR_HEADING = re.compile(r"^## Pillar (\d+)\s*[—–-]\s*(.+?)\s*$")
PILLAR_ROW = re.compile(r"^\|\s*\*\*([A-Za-z0-9_-]+)\*\*\s*\|")
GROUP_ROW = re.compile(r"^\|\s*`([^`]+\.\*)`\s*\|")
SCRIPT_REF = re.compile(r"\bpython3?\s+scripts/([\w.-]+)\.py\b")
FRONT_KEY = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
HELP_SECTION = re.compile(r"^\S.*:\s*$")
SKILL_NAME = r"[A-Za-z0-9_-]+"


# -- where things are --------------------------------------------------------

def sources_doc(ctx):
    p = getattr(ctx, "sources_doc", None) or os.environ.get("HELM_UI_SOURCES") or cc.SOURCES_DOC
    return Path(p).resolve()


def skills_dir(ctx):
    p = getattr(ctx, "skills_dir", None) or os.environ.get("HELM_UI_SKILLS") or cc.SKILLS_DIR
    return Path(p).resolve()


def _stat(p):
    try:
        st = os.stat(p)
        return (str(p), st.st_mtime_ns, st.st_size)
    except OSError:
        return (str(p), None, None)


def _iso(ts):
    return dt.datetime.fromtimestamp(ts).isoformat(timespec="seconds") if ts is not None else None


# -- a small cache: one entry per (name, ctx), refreshed when its stamp changes --

_cache, _locks = {}, {}
_glock = threading.Lock()


def _cached(name, stamp, build, ttl=None, refresh=False):
    with _glock:
        lock = _locks.setdefault(name, threading.Lock())
    with lock:  # one build at a time per entry, so parallel requests don't repeat a subprocess
        hit = _cache.get(name)
        fresh = hit and hit[0] == stamp and (ttl is None or time.monotonic() - hit[1] < ttl)
        if fresh and not refresh:
            return hit[2]
        value = build()
        _cache[name] = (stamp, time.monotonic(), value)
        return value


def _ident(ctx):
    return (str(ctx.config_path), str(sources_doc(ctx)), str(skills_dir(ctx)))


def _config(ctx):
    """The config file as it is now ({} if it doesn't parse: config_health says why)."""
    def build():
        try:
            data = tomllib.loads(Path(ctx.config_path).read_bytes().decode("utf-8-sig"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            return {}
        return data if isinstance(data, dict) else {}
    return _cached(("config", str(ctx.config_path)), _stat(ctx.config_path), build)


def _config_sources(cfg):
    s = cfg.get("sources")
    return {k: v for k, v in s.items()} if isinstance(s, dict) else {}


def _str_list(v):
    return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


# -- docs/SOURCES.md ---------------------------------------------------------

def _sources_doc_parts(doc):
    """keys, meta, groups ({"finops.*": [...]}) and a one-paragraph summary per key."""
    keys = cc.load_source_keys(doc)
    meta = cc.load_source_meta(doc)
    text = Path(doc).read_text(encoding="utf-8")
    group_names, summary, key, para, in_groups = [], {}, None, [], False
    for line in text.splitlines():
        if line.startswith("## "):
            in_groups = line.strip().lower() == "## groups"
            key = None
            continue
        g = GROUP_ROW.match(line)
        if in_groups and g:
            group_names.append(g.group(1))
        m = cc.KEY_HEADING.match(line)
        if m:
            key, para = m.group(1), []
            continue
        if key is None or key in summary:
            continue
        s = line.strip()
        if not s:
            if para:
                summary[key] = " ".join(para)
            continue
        if s.startswith(("Mock:", "Tier:", "Drop fields:", "#", "-", "|")) or s.endswith(":"):
            if para:
                summary[key] = " ".join(para)
            continue
        para.append(s)
    groups = {g: cc.expand_ref(g, keys) for g in group_names}
    return keys, meta, groups, summary


def _doc_parts(ctx):
    doc = sources_doc(ctx)
    return _cached(("doc", str(doc)), _stat(doc), lambda: _sources_doc_parts(doc))


# -- skills ------------------------------------------------------------------

def front_matter(text):
    """name / argument-hint / description … from a SKILL.md's leading --- block (a YAML subset:
    plain or quoted values, and `>` / `|` blocks)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out, styles, key = {}, {}, None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = FRONT_KEY.match(line)
        if m and not line[:1].isspace():
            key, val = m.group(1), m.group(2).strip()
            if val[:1] in (">", "|") and val.rstrip("+-") in (">", "|"):
                styles[key], out[key] = val[0], []
            else:
                styles.pop(key, None)
                if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                    val = val[1:-1].replace('\\"', '"') if val[0] == '"' else val[1:-1].replace("''", "'")
                out[key] = val
        elif key in styles:
            out[key].append(line.strip())
    for k, style in styles.items():
        out[k] = (" " if style == ">" else "\n").join(out[k]).strip()
    return out


def modes(hint):
    """The top-level `|` alternatives of an argument-hint ("review | draft <slug|id>" → two);
    a `|` inside [], <>, () or {} belongs to one alternative."""
    if not hint:
        return []
    parts, depth, cur = [], 0, []
    for ch in hint:
        if ch in "[<({":
            depth += 1
        elif ch in "]>)}":
            depth = max(0, depth - 1)
        if ch == "|" and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur).strip())
    return [p for p in parts if p]


def _pillars():
    """skill → {number, title} from the `## Pillar N — Title` tables in docs/FEATURES.md."""
    def build():
        out, pillar = {}, None
        try:
            text = FEATURES_DOC.read_text(encoding="utf-8")
        except OSError:
            return {}
        for line in text.splitlines():
            h = PILLAR_HEADING.match(line)
            if h:
                pillar = {"number": int(h.group(1)), "title": h.group(2)}
                continue
            if line.startswith("## "):
                pillar = None
                continue
            r = PILLAR_ROW.match(line)
            if pillar and r:
                out.setdefault(r.group(1), dict(pillar))
        return out
    return _cached(("pillars",), _stat(FEATURES_DOC), build)


def _skill_entry(f, keys, meta, cfg_sources, pillars):
    name = f.parent.name
    try:
        text = f.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        text = None
    fm = front_matter(text or "")
    refs = cc.skill_refs(text)[0] if text is not None else []
    expanded, unknown = [], []
    for ref in refs:
        got = cc.expand_ref(ref, keys)
        if got:
            expanded.extend(got)
        else:
            unknown.append(ref)
    skill_keys = list(dict.fromkeys(expanded))
    key_tiers = {k: (meta.get(k) or {}).get("tier") for k in skill_keys}
    # A key whose tier docs/SOURCES.md doesn't give counts as private (scripts/read_log.py).
    tier = cc.strictest_tier([t or "private" for t in key_tiers.values()])
    kinds = {k: (cfg_sources.get(k) or {}).get("kind") if isinstance(cfg_sources.get(k), dict) else None
             for k in skill_keys}
    mcp_keys = [k for k, kind in kinds.items() if kind == "mcp"]
    hint = fm.get("argument-hint", "")
    return {
        "name": fm.get("name") or name,
        "dir": name,
        "path": cc.shown(f),
        "argument_hint": hint,
        "description": fm.get("description", ""),
        "pillar": pillars.get(name) or pillars.get(fm.get("name", "")),
        "modes": modes(hint),
        "refs": list(dict.fromkeys(refs)),
        "keys": skill_keys,
        "unknown_refs": list(dict.fromkeys(unknown)),
        "key_tiers": key_tiers,
        "key_kinds": kinds,
        "tier": tier,
        "may_read_private": tier == "private",
        "scripts": list(dict.fromkeys(SCRIPT_REF.findall(text or ""))),
        "mcp_keys": mcp_keys,
        "uses_mcp": bool(mcp_keys),
        "readable": text is not None,
        "reports": [],  # filled by the reports lane
    }


def _skills_base(ctx):
    doc, sdir = sources_doc(ctx), skills_dir(ctx)
    files = cc.skill_files(sdir)
    stamp = (_stat(ctx.config_path), _stat(doc), _stat(FEATURES_DOC), tuple(_stat(f) for f in files))

    def build():
        keys, meta, _groups, _summary = _doc_parts(ctx)
        cfg_sources = _config_sources(_config(ctx))
        pillars = _pillars()
        return [_skill_entry(f, keys, meta, cfg_sources, pillars) for f in files]
    return _cached(("skills",) + _ident(ctx), stamp, build)


def _with_findings(skill_list, health):
    for s in skill_list:
        s["findings"] = [{"level": lvl[:-1], **{k: v for k, v in f.items() if k != "skill"}}
                         for lvl in ("errors", "warnings") for f in health.get(lvl, [])
                         if f.get("skill") in (s["name"], s["dir"])]
    return skill_list


def skills(ctx, refresh=False):
    """Every skill, sorted by pillar then name. Each: name, dir, path, argument_hint, description,
    pillar {number, title} or null, modes, refs (as written), keys (groups expanded), unknown_refs,
    key_tiers, key_kinds, tier (strictest; an unknown tier counts as private), may_read_private,
    scripts, mcp_keys, uses_mcp, readable, reports ([] here), findings (check-config, by skill)."""
    out = copy.deepcopy(_skills_base(ctx))
    _with_findings(out, config_health(ctx, refresh=refresh))
    out.sort(key=lambda s: ((s["pillar"] or {}).get("number", 99), s["name"]))
    return out


def skill(ctx, name, refresh=False):
    """One skill (as in skills()) plus `sources`: the source rows (as in sources()) for its keys."""
    found = next((s for s in skills(ctx, refresh) if name in (s["name"], s["dir"])), None)
    if found is None:
        return None
    rows = {r["key"]: r for r in sources(ctx)["sources"]}
    found["sources"] = [rows[k] for k in found["keys"] if k in rows]
    return found


# -- sources -----------------------------------------------------------------

def _files(ctx, key, src):
    """Files a file/glob/docs source matches now: (count, first paths shown, newest mtime)."""
    stamp = (json.dumps(src, sort_keys=True, default=str),)

    def build():
        paths = cc.resolve_files(src)
        newest = None
        for p in paths:
            try:
                m = p.stat().st_mtime
            except OSError:
                continue
            newest = m if newest is None or m > newest else newest
        return {"file_count": len(paths), "files": [cc.shown(p) for p in paths[:MAX_FILES_LISTED]],
                "newest_file": _iso(newest)}
    return _cached(("files", str(ctx.config_path), key), stamp, build, ttl=FILES_TTL)


def _source_row(key, defined, src, meta, groups, summary, readers):
    src = src if isinstance(src, dict) else None
    m = meta.get(key) or {}
    return {
        "key": key,
        "defined": defined,               # has a section in docs/SOURCES.md
        "in_config": src is not None,
        "group": next((g for g, members in groups.items() if key in members), None),
        "namespace": key.split(".")[0],
        "kind": src.get("kind") if src else None,
        "path": src.get("path") if src else None,
        "run": src.get("run") if src else None,
        "server": src.get("server") if src else None,
        "notes": src.get("notes") if src else None,
        "fields": src.get("fields") if src and isinstance(src.get("fields"), dict) else None,
        "tier": m.get("tier"),
        "drop_fields": m.get("drop_fields"),
        "meta_errors": list(m.get("errors") or []),
        "summary": summary.get(key, ""),
        "skills": sorted(readers.get(key, [])),
        "file_count": None, "files": [], "newest_file": None,
        "findings": [],
    }


def sources(ctx, refresh=False):
    """{config, sources_doc, sources: [row …], groups, context, private, health: {errors, warnings}}.

    A row: key, defined, in_config, group, namespace, kind, path, run, server, notes, fields,
    tier, drop_fields, meta_errors, summary, skills (that read it), file_count / files (first 50,
    repo-relative when inside the repo) / newest_file (file, glob and docs kinds only; else
    null / [] / null), findings [{level, code, key, message}] from check-config. Rows follow
    docs/SOURCES.md order; config keys it doesn't define follow, with defined = false (E3)."""
    keys, meta, groups, summary = _doc_parts(ctx)
    cfg = _config(ctx)
    cfg_sources = _config_sources(cfg)
    readers = {}
    for s in _skills_base(ctx):
        for k in s["keys"]:
            readers.setdefault(k, []).append(s["name"])
    rows = [_source_row(k, True, cfg_sources.get(k), meta, groups, summary, readers) for k in keys]
    rows += [_source_row(k, False, v, meta, groups, summary, readers)
             for k, v in cfg_sources.items() if k not in keys]
    for row in rows:
        src = cfg_sources.get(row["key"])
        if isinstance(src, dict) and src.get("kind") in FILE_KINDS and isinstance(src.get("path"), str):
            row.update(_files(ctx, row["key"], src))
    health = config_health(ctx, refresh=refresh)
    by_key = {r["key"]: r for r in rows}
    for lvl in ("errors", "warnings"):
        for f in health.get(lvl, []):
            if f.get("key") in by_key and not f.get("skill"):
                by_key[f["key"]]["findings"].append({"level": lvl[:-1], "code": f["code"], "key": f["key"],
                                                     "message": f["message"]})
    return {
        "config": {"label": ctx.label, "path": cc.shown(ctx.config_path)},
        "sources_doc": cc.shown(sources_doc(ctx)),
        "sources": copy.deepcopy(rows),
        "groups": copy.deepcopy(groups),
        "context": _str_list(cfg.get("context")),
        "private": _str_list(cfg.get("private")),
        "health": {"errors": len(health.get("errors", [])), "warnings": len(health.get("warnings", [])),
                   "checked_at": health.get("checked_at")},
    }


# -- config health -----------------------------------------------------------

def config_health(ctx, refresh=False):
    """check-config.py --json for the config in force: {config, errors, warnings, exit_code,
    checked_at}; each finding {code, key, skill, message}. A run that fails to give JSON comes
    back as one error with code "UI"."""
    doc, sdir = sources_doc(ctx), skills_dir(ctx)
    files = cc.skill_files(sdir)
    stamp = (_stat(ctx.config_path), _stat(doc), tuple(_stat(f) for f in files),
             tuple(_stat(f) for f in sorted(cc.TEMPLATES_DIR.glob("*.md"))))

    def build():
        args = ["scripts/check-config.py", "--json", "--quiet", "--config", str(ctx.config_path)]
        if os.path.normcase(str(doc)) != os.path.normcase(str(Path(cc.SOURCES_DOC).resolve())):
            args += ["--sources", str(doc)]
        if os.path.normcase(str(sdir)) != os.path.normcase(str(Path(cc.SKILLS_DIR).resolve())):
            args += ["--skills", str(sdir)]
        now = dt.datetime.now().isoformat(timespec="seconds")
        try:
            r = ctx.run_python(args, timeout=120)
            data = json.loads(r.stdout)
        except Exception as e:  # noqa: BLE001  a broken run is a finding, not a crash
            msg = f"check-config.py did not give JSON: {type(e).__name__}: {e}"
            return {"config": cc.shown(ctx.config_path), "errors": [{"code": "UI", "key": None, "skill": None,
                                                                    "message": msg}],
                    "warnings": [], "exit_code": None, "checked_at": now}
        return {"config": data.get("config"), "errors": data.get("errors", []),
                "warnings": data.get("warnings", []), "exit_code": r.returncode, "checked_at": now}
    return copy.deepcopy(_cached(("health",) + _ident(ctx), stamp, build, ttl=HEALTH_TTL, refresh=refresh))


# -- scripts -----------------------------------------------------------------

def _candidates():
    """Runnable scripts: scripts/*.py with a __main__ block (the _helpers are imported, not run)."""
    out = []
    for p in sorted(SCRIPTS.glob("*.py")):
        try:
            if "__main__" in p.read_text(encoding="utf-8", errors="replace"):
                out.append(p)
        except OSError:
            pass
    return out


def _helpers_stamp():
    """The shared modules (fact_tool.py …) add flags too, so their mtimes are part of each script's key."""
    return max((_stat(p)[1] or 0 for p in SCRIPTS.glob("*.py") if "-" not in p.stem), default=0)


_help_mem = {}
_help_lock = threading.Lock()


def _help_texts(ctx, paths):
    """name → --help output, by script mtime + size (+ helpers), from memory, then .helm-ui/cache/, then a run."""
    helpers = _helpers_stamp()
    want = {p.stem: [*_stat(p)[1:], helpers] for p in paths}
    with _help_lock:
        disk = ctx.read_state(HELP_CACHE, {}) or {}
        out, todo = {}, []
        for name, stamp in want.items():
            hit = _help_mem.get(name) or disk.get(name)
            if isinstance(hit, dict) and hit.get("stamp") == stamp and isinstance(hit.get("help"), str):
                out[name] = hit
            else:
                todo.append(name)

        def run(name):
            try:
                r = ctx.run_python([f"scripts/{name}.py", "--help"], timeout=60)
                return name, {"stamp": want[name], "help": r.stdout if r.returncode == 0 else "",
                              "ok": r.returncode == 0}
            except Exception:  # noqa: BLE001  a script that can't print help is just not listed
                return name, {"stamp": want[name], "help": "", "ok": False}
        if todo:
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                for name, entry in pool.map(run, todo):
                    out[name] = entry
        _help_mem.update(out)
        if any((disk.get(n) or {}).get("stamp") != want[n] for n in want):
            try:
                ctx.write_state(HELP_CACHE, {**{k: v for k, v in disk.items() if k in want}, **out})
            except OSError:
                pass  # the cache is a convenience
    return {name: e["help"] for name, e in out.items()}


def parse_help(text):
    """argparse --help output → {usage, description, flags: [{flag, names, arg, help, positional}]}."""
    lines = text.splitlines()
    i, usage = 0, []
    while i < len(lines) and lines[i].strip():
        usage.append(lines[i].strip())
        i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    desc = []
    if i < len(lines) and not HELP_SECTION.match(lines[i]):
        while i < len(lines) and lines[i].strip():
            desc.append(lines[i].strip())
            i += 1
    flags, cur, section = [], None, None
    for line in lines[i:]:
        if HELP_SECTION.match(line):
            section, cur = line.strip().rstrip(":").lower(), None
            continue
        if not line.strip() or section is None:
            cur = None if not line.strip() else cur
            continue
        indent = len(line) - len(line.lstrip())
        if indent == 2:
            inv, _, rest = line.strip().partition("  ")
            names, arg = [], None
            for part in inv.split(", "):
                bits = part.split(" ", 1)
                names.append(bits[0])
                if len(bits) > 1:
                    arg = bits[1]
            long = next((n for n in names if n.startswith("--")), names[0])
            cur = {"flag": long, "names": names, "arg": arg, "help": rest.strip(),
                   "positional": not long.startswith("-")}
            if long not in ("-h", "--help"):
                flags.append(cur)
        elif cur is not None:
            cur["help"] = (cur["help"] + " " + line.strip()).strip()
    use = " ".join(usage)
    return {"usage": use[len("usage: "):] if use.startswith("usage: ") else use,
            "description": " ".join(desc), "flags": flags}


def scripts(ctx):
    """The figure scripts: scripts/*.py whose --help offers --json, except check-config.py.
    Each: name, path, description, usage, flags [{flag, names, arg, help, positional}], skills
    (whose SKILL.md names it)."""
    paths = [p for p in _candidates() if p.stem not in NOT_FIGURE_SCRIPTS]
    helps = _help_texts(ctx, paths)
    named_by = {}
    for s in _skills_base(ctx):
        for n in s["scripts"]:
            named_by.setdefault(n, []).append(s["name"])
    out = []
    for p in paths:
        parsed = parse_help(helps.get(p.stem, ""))
        if not any(f["flag"] == "--json" for f in parsed["flags"]):
            continue
        out.append({"name": p.stem, "path": cc.shown(p), **parsed, "skills": sorted(named_by.get(p.stem, []))})
    return out


# -- endpoints ---------------------------------------------------------------

def _refresh(req):
    return req.arg("refresh") not in (None, "", "0", "false")


@route("GET", "/api/sources")
def api_sources(ctx, req):
    data = sources(ctx, refresh=_refresh(req))
    from . import home, reports  # the reports index gives "last read"
    lr = home.last_read(reports.index(ctx))
    for row in data.get("sources") or []:
        row["last_read"] = lr.get(row.get("key"))
    return data


def _with_reports(ctx, items):
    from . import home, reports  # the reports index gives each skill's latest reports
    by = home.reports_by_skill(reports.index(ctx))
    for s in items:
        s["reports"] = by.get(s["name"], [])
    return items


@route("GET", "/api/skills")
def api_skills(ctx, req):
    items = _with_reports(ctx, skills(ctx, refresh=_refresh(req)))
    pillars = sorted({(s["pillar"]["number"], s["pillar"]["title"]) for s in items if s["pillar"]})
    return {"skills": items, "pillars": [{"number": n, "title": t} for n, t in pillars]}


@route("GET", rf"/api/skills/(?P<name>{SKILL_NAME})",
       examples=lambda ctx: [f"/api/skills/{f.parent.name}" for f in cc.skill_files(skills_dir(ctx))[:1]])
def api_skill(ctx, req):
    found = skill(ctx, req.params["name"], refresh=_refresh(req))
    if found is None:
        raise HttpError(404, "no such skill")
    return _with_reports(ctx, [found])[0]


@route("GET", "/api/scripts")
def api_scripts(ctx, req):
    return {"scripts": scripts(ctx)}


@route("GET", "/api/config-health")
def api_config_health(ctx, req):
    return config_health(ctx, refresh=_refresh(req))
