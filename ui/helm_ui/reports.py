"""Reports: the index of every Markdown file under output_dir, and one report parsed and rendered.

plans/helm-ui.md, "Reports browser and report view". Importable by other screens:

    index(ctx)    -> [entry, ...]   every .md under output_dir (any depth) except .helm-ui/
    get(ctx, id)  -> entry + parsed + html (+ figures_html)

A file is a **report** when its header has a `Config:` or `Tier:` line
(report_parts.parse_report); any other Markdown is listed as an "other file" and shows
"no header". The skill is found from the file name: the longest skill-name prefix
(.claude/skills/<name>/), else a template name (templates/<name>.md) that exactly one
skill's SKILL.md names, else "unmatched". Nothing is hard-coded to today's skills.

The index is cached by path + mtime + size and re-read on each request (a stat per file).
Read-only. The UI computes no numbers. Standard library only.
"""

import datetime as dt
import functools
import hashlib
import re
import threading
from pathlib import Path

from . import markdown
from .core import REPO, HttpError, route
import report_parts as rp  # scripts/ is on sys.path (core puts it there)

SKILLS = REPO / ".claude" / "skills"
TEMPLATES = REPO / "templates"
FEATURES = REPO / "docs" / "FEATURES.md"
SUMMARY_ITEM = re.compile(r"^\s*[-*]\s+\*\*(.+?)\*\*\s*(.*)$")
PILLAR = re.compile(r"^##\s+Pillar\s+(\d+)\s*[—–-]\s*(.+?)\s*$")
SKILL_ROW = re.compile(r"^\|\s*\*\*([a-z0-9-]+)\*\*\s*\|")

_lock = threading.Lock()
_files = {}  # absolute path -> (mtime_ns, size, entry without per-config fields)
_parsed = {}  # absolute path -> ((mtime_ns, size), report_parts.parse_report() of it, or read_report's error text)
_maps = {"key": None, "value": None}
_pillars = {"key": None, "value": {}}


# -- skill and pillar mapping (driven by the skills, templates and FEATURES.md) -------

def _skill_maps():
    """(skill names, {template stem: skill}) from .claude/skills/*/SKILL.md and templates/*.md."""
    skill_files = sorted(SKILLS.glob("*/SKILL.md")) if SKILLS.is_dir() else []
    templates = sorted(TEMPLATES.glob("*.md")) if TEMPLATES.is_dir() else []
    key = tuple((str(p), p.stat().st_mtime_ns) for p in skill_files + templates)
    if _maps["key"] == key:
        return _maps["value"]
    skills = [p.parent.name for p in skill_files]
    texts = {}
    for p in skill_files:
        try:
            texts[p.parent.name] = p.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            texts[p.parent.name] = ""
    by_template = {}
    for t in templates:
        if t.stem.startswith("_"):
            continue  # _header.md is named by every skill
        named = [s for s, text in texts.items() if f"templates/{t.name}" in text]
        if len(named) == 1:
            by_template[t.stem] = named[0]
    _maps["key"], _maps["value"] = key, (skills, by_template)
    return skills, by_template


def _starts(stem, name):
    return stem == name or stem.startswith(name + "-") or stem.startswith(name + "_")


def skill_for(filename):
    """(skill, how) for a report file name: how is 'prefix', 'template' or None (skill 'unmatched')."""
    stem = Path(filename).stem.lower()
    skills, by_template = _skill_maps()
    hits = [s for s in skills if _starts(stem, s)]
    if hits:
        return max(hits, key=len), "prefix"
    hits = [t for t in by_template if _starts(stem, t)]
    if hits:
        return by_template[max(hits, key=len)], "template"
    return "unmatched", None


def pillars():
    """{skill: "N — title"} from the `## Pillar N — title` tables in docs/FEATURES.md ({} if missing)."""
    try:
        mtime = FEATURES.stat().st_mtime_ns
    except OSError:
        return {}
    if _pillars["key"] == mtime:
        return _pillars["value"]
    out, current = {}, None
    try:
        lines = FEATURES.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        lines = []
    for line in lines:
        m = PILLAR.match(line)
        if m:
            current = f"{m.group(1)} — {m.group(2)}"
            continue
        if line.startswith("## "):
            current = None
            continue
        m = SKILL_ROW.match(line)
        if m and current:
            out.setdefault(m.group(1), current)
    _pillars["key"], _pillars["value"] = mtime, out
    return out


# -- parsing ------------------------------------------------------------------

def summary_block(text):
    """[{label, text}] from the `## Summary` bullets (`- **Label:** text`), continuation lines joined."""
    items, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip().lower() == "summary"
            continue
        if not inside or not line.strip():
            continue
        m = SUMMARY_ITEM.match(line)
        if m:
            label = m.group(1).strip().rstrip(":").strip()
            rest = m.group(2).lstrip(":").strip()
            items.append({"label": label, "text": rest})
        elif items and (line[:1].isspace() or not line.lstrip().startswith(("-", "*", "#", "|", ">"))):
            items[-1]["text"] = (items[-1]["text"] + " " + line.strip()).strip()
    return items


def decisions_text(summary):
    for item in summary:
        if item["label"].lower().startswith("decisions asked for"):
            return item["text"]
    return None


def is_none(text):
    return (text or "").strip().strip(".*_ ").lower() in ("", "none", "n/a")


def _iso(ts):
    return dt.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")


def _parse_file(path, rel, stat):
    """The config-independent part of an index entry (cached by mtime + size)."""
    entry = {"id": rel, "name": path.name, "folder": str(Path(rel).parent.as_posix()) if "/" in rel else "",
             "modified": _iso(stat.st_mtime), "mtime_ns": stat.st_mtime_ns, "size": stat.st_size, "error": None}
    unreadable = None  # what report_parts.read_report would raise for this file
    try:
        raw = path.read_bytes()
    except OSError as e:
        raw, entry["error"] = b"", f"can't read: {e.strerror or e}"
        unreadable = f"can't read {path}: {e.strerror or e}"
    entry["sha256"] = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        # still list it by its header (read with the bad bytes replaced), with the error: the
        # checks can't read it (claims and drift fail), so it must not hide under "no header"
        text = raw.decode("utf-8-sig", errors="replace")
        entry["error"] = entry["error"] or f"not UTF-8 text ({e.reason} at byte {e.start}); save it as UTF-8"
        unreadable = unreadable or f"can't read {path}: not UTF-8 text ({e.reason} at byte {e.start}); save it as UTF-8"
    parsed = rp.parse_report(text)
    with _lock:
        _parsed[str(path)] = ((stat.st_mtime_ns, stat.st_size), unreadable or parsed)
    summary = summary_block(text)
    skill, how = skill_for(path.name)
    entry.update({
        "title": parsed["title"] or path.stem,
        "is_report": bool(parsed["config"] or parsed["tier"]),
        "skill": skill, "skill_match": how,
        "as_of": parsed["as_of"], "tier": (parsed["tier"] or "").lower() or None, "config": parsed["config"],
        "sources": parsed["sources"], "summary": summary, "decisions": decisions_text(summary),
        "has_figures": bool(parsed["figures"]), "figures_found": parsed["figures_found"],
        "figures_count": len(parsed["figures"]), "figures_problems": parsed["figures_problems"],
        "has_mermaid": "```mermaid" in text,
    })
    entry["header"] = "ok" if entry["is_report"] else "no header"
    return entry


@functools.lru_cache(maxsize=512)
def _config_matches(value, config_path):
    """report_parts.config_matches, remembered per (header value, config): it resolves both paths,
    which costs a file-system call each, and a folder of reports names the same config again and again."""
    return rp.config_matches(value, config_path)


def short_config(value):
    """A short label for a header's `Config:` value: example / local as written, else the file
    name of the path (the full value goes in a tooltip). None when there is no value."""
    v = (value or "").strip().strip("`'\"").strip()
    if not v:
        return None
    if v.lower() in ("example", "local"):
        return v.lower()
    return re.split(r"[\\/]", v.rstrip("\\/"))[-1] or v


def _with_context(ctx, entry):
    e = dict(entry)
    e["config_matches"] = bool(e["config"]) and _config_matches(e["config"], str(ctx.config_path))
    e["config_short"] = short_config(e["config"])
    e["pillar"] = pillars().get(e["skill"])
    e["share_offered"] = e["is_report"] and e["tier"] != "private" and not e["error"]
    return e


def _walk(ctx):
    out = ctx.output_dir
    if not out.is_dir():
        return []
    files = []
    real_out = out.resolve()
    for p in out.rglob("*.md"):
        try:
            rel = p.relative_to(out)
            if not p.is_file() or real_out not in p.resolve().parents:
                continue  # a link or junction to a folder outside output_dir: never listed (security #8)
        except (ValueError, OSError):
            continue
        if rel.parts and rel.parts[0] == ".helm-ui":
            continue
        files.append((p, rel.as_posix()))
    return sorted(files, key=lambda f: f[1])


def index(ctx):
    """Every .md under output_dir (any depth) except .helm-ui/, as index entries sorted by id.

    Entry fields: id, name, folder, title, is_report, header ("ok" | "no header"), skill,
    skill_match, pillar, as_of, tier, config, config_matches, sources, summary [{label, text}],
    decisions, has_figures, figures_found, figures_count, figures_problems, has_mermaid,
    modified, size, sha256, share_offered, error."""
    entries, seen = [], set()
    for path, rel in _walk(ctx):
        try:
            st = path.stat()
        except OSError:
            continue
        key = str(path)
        seen.add(key)
        with _lock:
            hit = _files.get(key)
        if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size and hit[2]["id"] == rel:
            entry = hit[2]
        else:
            entry = _parse_file(path, rel, st)
            with _lock:
                _files[key] = (st.st_mtime_ns, st.st_size, entry)
        entries.append(_with_context(ctx, entry))
    with _lock:  # forget files under this output_dir that are gone
        root = str(ctx.output_dir)
        for k in [k for k in _files if k.startswith(root) and k not in seen]:
            _files.pop(k, None)
            _parsed.pop(k, None)
    return entries


def parsed_for(path, sig):
    """The index's own parse of the file at `path` while it still has `sig` ((mtime_ns, size)):
    report_parts.parse_report()'s dict, or the text read_report would raise for it. None when
    the index hasn't read that version (drift then reads the file itself)."""
    with _lock:
        hit = _parsed.get(str(path))
    return hit[1] if hit and hit[0] == sig else None


def report_path(ctx, rid):
    """The file for report id `rid`, inside output_dir and a .md; else HttpError 404."""
    if not rid or not rid.lower().endswith(".md"):
        raise HttpError(404, "no such report")
    return ctx.output_path(rid)


def entry(ctx, rid):
    """The index entry for one id (404 if it isn't a report file under output_dir)."""
    path = report_path(ctx, rid)
    rel = ctx.rel(path)
    st = path.stat()
    with _lock:
        hit = _files.get(str(path))
    if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size and hit[2]["id"] == rel:
        e = hit[2]
    else:
        e = _parse_file(path, rel, st)
        with _lock:
            _files[str(path)] = (st.st_mtime_ns, st.st_size, e)
    return _with_context(ctx, e)


def split_body(text, is_report):
    """(body, figures section) of a report's Markdown: the title line and the header's
    Config/As of/Tier and Sources lines are left out of the body (the header strip shows them),
    and the `## Figures` section is returned on its own (the Figures table shows its rows)."""
    lines = text.splitlines()
    body, figures = [], []
    in_header, in_sources, title_done, in_figures = True, False, False, False
    for line in lines:
        if line.startswith("## "):
            in_header = False
            in_figures = line.strip().lower() == "## figures"
        if in_figures:
            figures.append(line)
            continue
        if in_header:
            if line.startswith("# ") and not title_done:
                title_done = True
                continue
            if is_report:
                is_field = any(p.search(line) for p in rp.FIELD.values())
                if line.strip().startswith("Sources:"):
                    in_sources = True
                    continue
                if in_sources and line.strip() and not is_field and not line.startswith("#"):
                    continue
                in_sources = False
                if is_field:
                    continue
        body.append(line)
    return "\n".join(body), "\n".join(figures)


def get(ctx, rid):
    """One report: its index entry, `parsed` (report_parts.parse_report, as is), `figures`
    (the parsed Figures rows), `html` (the body, rendered) and `figures_html` (the Figures
    section as written, rendered)."""
    e = entry(ctx, rid)
    path = report_path(ctx, rid)
    try:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")  # e["error"] says when it isn't UTF-8
    except OSError:
        text = ""
    parsed = rp.parse_report(text)
    body, figures_md = split_body(text, e["is_report"])
    e.update({
        "parsed": parsed,
        "figures": [{k: row.get(k, "") for k in ("fact_id", "figure", "value", "source", "check", "line")}
                    for row in parsed["figures"]],
        "html": markdown.render(body),
        "figures_html": markdown.render(figures_md) if figures_md else "",
    })
    return e


# -- endpoints ------------------------------------------------------------------

def _examples(ctx):
    ids = [e["id"] for e in index(ctx)]
    return [f"/api/reports/{i}" for i in ids[:3]]


@route("GET", r"/api/reports")
def list_reports(ctx, req):
    from . import checks  # late: checks imports this module
    files = index(ctx)
    status = checks.statuses(ctx, files, start=True)
    for f in files:
        f.update(status.get(f["id"], {}))
    return {"output_dir": str(ctx.output_dir), "files": files, "auto_checks": ctx.auto_checks,
            "real_data": ctx.real_data,
            "skills": sorted({f["skill"] for f in files}),
            "tiers": [t for t in ("private", "internal", "shareable") if any(f["tier"] == t for f in files)],
            "pillars": sorted({f["pillar"] for f in files if f.get("pillar")})}


@route("GET", r"/api/reports/(?P<id>.+)", examples=_examples)
def one_report(ctx, req):
    return get(ctx, req.params["id"])
