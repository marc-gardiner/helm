#!/usr/bin/env python3
"""Evidence for a performance review, per ladder dimension, with no rating (growth-plan evidence).

    python scripts/evidence-pack.py <person-id> [--since YYYY-MM-DD] [--config PATH] [--json | --fact ID]
    python scripts/evidence-pack.py --check <report.md> [--config PATH] [--json | --fact ID]

Gather mode lists every dated record that names the person, each with its source
key and a citation (file:line or record id). Lead or engineer comes from the
person's record: a `leads.profiles` file (lead) or `career.engineers` (engineer).

  decisions                decisions and notices the person owns (`owner_id`)
  quality.adr-log          ADRs the person proposed (`proposed_by`, a display name)
  incidents.reviews        review actions the person owns, with the ticket's status
  retros                   retro action items whose Owner names the person
  work.tickets             tickets assigned to the person
  knowledge.ownership      systems where the person is primary or secondary (dated as_of)
  initiatives              a lead's squad milestones (dated today)
  people.one-on-ones       follow-ups the person owns (dated `by`), and the open topics
                           in their own 1:1 file (dated by that file's latest meeting)

It never reads a rating or a verdict: not `career.lead-levels` scores, readiness,
target or retention (only `current_level`), not `career.engineers` readiness or
flight risk (only `name`, `squad`, `level`; the loader drops `performance`), not a
profile's `last_review_rating` or its written sections (only `name` and `squad`),
and not a 1:1 file's `performance_notes`, `framework_notes` or log titles.

An item is "in period" when its date is on or after --since (default: six months
before today); later dates count (an open follow-up due next week). Older items
are listed, so a dimension whose only evidence is old shows as a gap.

Check mode reads an evidence pack written from templates/growth-plan-evidence.md
and fails (exit 1) when:
  - a `### <dimension>` under `## Evidence by dimension` is missing or isn't a
    ladder dimension, or a `Ladder (<level>):` line differs from the ladder's text
  - an evidence row's Ref isn't a gathered item, or its Date or Source key differs
  - an in-period item is neither placed nor listed under `## Not placed`
  - `## Gaps` leaves out a dimension with no in-period evidence, or lists one that has some;
    a gap says "no evidence" when the dimension has no rows, "older" when it has only old ones
  - anywhere outside the ladder lines: rating or verdict language (rating, score,
    exceeds / meets / below expectations, promotion, ready now, readiness, verdict,
    high / low / under performer) or a dropped or private field name
    (`performance`, `performance_notes`, `framework_notes`, `last_review_rating`)

Facts (gather): evidence.<id>.<since>.items, .in-period, .older, .sources.
Facts (check):  evidence.<id>.<since>.placed, .not-placed, .gaps, .gap-dimensions.
Read-only. Standard library only.
"""

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_parts as rp  # noqa: E402
import team_data as td  # noqa: E402

ls = td.ls
LADDERS = {"lead": "career.lead-ladder", "engineer": "career.engineer-ladder"}
NEVER = ("performance_notes", "framework_notes", "last_review_rating")
BANNED = [
    (re.compile(r"\brat(?:ing|ings|ed)\b", re.I), "a rating"),
    (re.compile(r"\bscor(?:e|es|ed|ing)\b", re.I), "a score"),
    (re.compile(r"\bexceed(?:s|ed|ing)?\b", re.I), "a rating word ('exceeds')"),
    (re.compile(r"\b(?:meets|met|below|above)\s+expectations?\b", re.I), "a rating phrase (expectations)"),
    (re.compile(r"\bpromot\w*", re.I), "a promotion call"),
    (re.compile(r"\bready\s+now\b", re.I), "a promotion call ('ready now')"),
    (re.compile(r"\breadiness\b", re.I), "a promotion call ('readiness')"),
    (re.compile(r"\bverdict\b", re.I), "a verdict"),
    (re.compile(r"\b(?:high|low|strong|top|under)[\s-]?perform\w*", re.I), "a performance label"),
    (re.compile(r"`performance`|\bperformance\s*:", re.I), "the dropped `performance` field"),
] + [(re.compile(re.escape(n), re.I), f"the private field `{n}`") for n in NEVER]


def six_months_before(day):
    y, m = (day.year, day.month - 6) if day.month > 6 else (day.year - 1, day.month + 6)
    for d in (31, 30, 29, 28):
        try:
            return dt.date(y, m, min(day.day, d))
        except ValueError:
            continue
    raise ValueError(day)


def md_files(key, cfg, missing):
    """The Markdown files of a file/glob key, or [] (and the key in `missing`) when it has no data."""
    src = ls.resolve(key, cfg)
    if src.get("kind") not in ("file", "glob"):
        missing.append(key)
        return []
    ls.read_log.note(key)  # the files are read here, not through load()
    return [Path(f) for f in ls.cc.resolve_files(src)]


def read_text(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise ls.SourceError(f"{path} is not UTF-8 text ({e.reason}): save it as UTF-8") from None


def frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip('"')
    return out


def ladder(key, cfg, level):
    """[(dimension, text at `level` or None)] from a ladder's `## Dimensions` section."""
    out, missing = [], []
    for path in md_files(key, cfg, missing):
        inside, dim = False, None
        for line in read_text(path).splitlines():
            if line.startswith("## "):
                inside = line[3:].strip().lower().startswith("dimensions")
                dim = None
            elif inside and line.startswith("### "):
                dim = re.sub(r"^\d+\.\s*", "", line[4:]).strip()
                out.append([dim, None])
            elif inside and dim and level:
                m = re.match(r"^\s*-\s*\*\*" + re.escape(level) + r":\*\*\s*(.+?)\s*$", line)
                if m:
                    out[-1][1] = m.group(1)
    return [tuple(x) for x in out] if out else None


def who(pid, cfg, missing):
    """{kind, name, squad, level} for a lead (profile) or an engineer (roster); None if unknown."""
    for path in md_files("leads.profiles", cfg, missing):
        fm = frontmatter(read_text(path))
        if fm.get("lead_id") == pid:
            levels = td.load("career.lead-levels", cfg)
            if levels is None:
                missing.append("career.lead-levels")
            level = ((levels or {}).get("leads", {}).get(pid) or {}).get("current_level")
            return {"kind": "lead", "name": fm.get("name"), "squad": fm.get("squad"), "level": level}
    eng = td.load("career.engineers", cfg)
    if eng is None:
        missing.append("career.engineers")
    for e in (eng or {}).get("engineers", []):
        if e.get("id") == pid:
            return {"kind": "engineer", "name": e.get("name"), "squad": e.get("squad"), "level": e.get("level")}
    return None


def item(ref, date, key, cite, text, status=""):
    return {"ref": ref, "date": str(date)[:10] if date else "", "key": key, "cite": cite,
            "text": text, "status": status}


def json_key(key, cfg, missing):
    data = td.load(key, cfg)
    if data is None:
        missing.append(key)
    return data or {}


def gather_items(pid, person, cfg, today, missing):
    items = []
    name = (person.get("name") or "").strip().lower()

    for rec in json_key("decisions", cfg, missing).get("decisions", []):
        if rec.get("owner_id") == pid:
            items.append(item(rec["id"], rec.get("date"), "decisions", rec.get("source") or rec["id"],
                              f"{rec.get('kind', 'decision')}: {rec.get('title', '')}", rec.get("status", "")))

    for adr in json_key("quality.adr-log", cfg, missing).get("adrs", []):
        by = str(adr.get("proposed_by") or "").strip().lower()
        if by and by in (name, pid):
            items.append(item(adr["id"], adr.get("date"), "quality.adr-log", adr["id"],
                              f"proposed: {adr.get('title', '')}", adr.get("status", "")))

    tickets = json_key("work.tickets", cfg, missing).get("tickets", [])
    by_key = {t.get("key"): t for t in tickets}
    for rev in json_key("incidents.reviews", cfg, missing).get("reviews", []):
        for n, act in enumerate(rev.get("actions", []), 1):
            if act.get("owner_id") == pid:
                t = by_key.get(act.get("ticket"))
                status = (f"{act['ticket']} {t.get('status_category')}" if t else
                          f"{act['ticket']} (not found)" if act.get("ticket") else "never tracked")
                items.append(item(f"{rev['id']}/{n}", rev.get("date"), "incidents.reviews",
                                  f"{rev.get('source') or rev['id']} action {n}", act.get("text", ""), status))

    for t in tickets:
        if t.get("assignee_id") == pid:
            items.append(item(t["key"], t.get("resolved") or t.get("updated") or t.get("created"), "work.tickets",
                              t.get("source") or t["key"], t.get("summary", ""), t.get("status_category", "")))

    for path in md_files("retros", cfg, missing):
        text = read_text(path)
        fm = frontmatter(text)
        rid, date = fm.get("retro_id") or path.stem, fm.get("date")
        inside, header = False, None
        for n, line in enumerate(text.splitlines(), 1):
            if line.startswith("## "):
                inside = line[3:].strip().lower().startswith("action items")
                header = None
                continue
            if not (inside and line.strip().startswith("|")):
                continue
            cells = [rp.unwrap(c) for c in rp.split_row(line)]
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
                continue
            row = dict(zip(header, cells))
            owners = [o.strip().lower() for o in re.split(r"[/,&]| and ", row.get("owner", ""))]
            if name and name in owners or pid in owners:
                items.append(item(f"{rid}/{row.get('#', n)}", date, "retros", f"{path.name}:{n}",
                                  row.get("action", ""), f"due {row.get('due', '')}".strip()))

    own = json_key("knowledge.ownership", cfg, missing)
    for s in own.get("systems", []):
        depth = "primary" if pid in (s.get("primary") or []) else "secondary" if pid in (s.get("secondary") or []) else None
        if depth:
            items.append(item(f"system:{s['id']}", own.get("as_of") or today, "knowledge.ownership", f"systems[{s['id']}]",
                              f"{depth} on {s['id']} ({s.get('criticality', '')})"))

    if person["kind"] == "lead":
        src = ls.load("initiatives", cfg)
        if td.is_placeholder(src) or (isinstance(src, dict) and src.get("none")):
            missing.append("initiatives")
            src = {}
        files = src.get("files") if isinstance(src.get("files"), dict) else {"": src} if src else {}
        for fname, ini in files.items():
            for m in (ini or {}).get("milestones", []):
                if m.get("squad") == person.get("squad"):
                    due = m.get("current_due")
                    moved = "" if due == m.get("original_due") else f", was {m.get('original_due')}"
                    items.append(item(f"milestone:{m['id']}", today, "initiatives", f"{ini.get('id', Path(fname).stem)}: {m['id']}",
                                      f"milestone due {due}{moved}, {m.get('percent_complete', '?')}% done",
                                      m.get("status", "")))

    src = ls.load("people.one-on-ones", cfg)
    if td.is_placeholder(src) or (isinstance(src, dict) and src.get("none")):
        missing.append("people.one-on-ones")
        src = {}
    files = src.get("files") if isinstance(src.get("files"), dict) else {"": src} if src else {}
    for one in files.values():
        one = one or {}
        for f in one.get("follow_ups", []):
            if f.get("owner") == pid:
                items.append(item(f.get("source"), f.get("by"), "people.one-on-ones", f.get("source"),
                                  f.get("text", ""), "follow-up"))
        if one.get("person_id") == pid:
            met = sorted(str(e.get("date"))[:10] for e in one.get("log", [])
                         if e.get("date") and str(e["date"])[:10] <= today.isoformat())
            for t in one.get("open_topics", []):
                items.append(item(t.get("source"), met[-1] if met else "", "people.one-on-ones", t.get("source"),
                                  t.get("text", ""), "open topic"))
    return sorted(items, key=lambda i: (i["date"] or "9999", i["key"], i["ref"]))


def gather(pid, cfg, since=None):
    today = td.today(cfg)
    since = td.d(since) if since else six_months_before(today)
    missing = []
    person = who(pid, cfg, missing)
    if person is None:
        raise ls.SourceError(f"'{pid}' is not a lead in leads.profiles or an engineer in career.engineers")
    key = LADDERS[person["kind"]]
    dims = ladder(key, cfg, person.get("level"))
    if dims is None:
        missing.append(key)
    items = gather_items(pid, person, cfg, today, missing)
    for i in items:
        i["in_period"] = bool(i["date"]) and i["date"] >= since.isoformat()
    pre = f"evidence.{pid}.{since.isoformat()}."
    facts = {pre + "items": len(items),
             pre + "in-period": sum(i["in_period"] for i in items),
             pre + "older": sum(not i["in_period"] for i in items),
             pre + "sources": len({i["key"] for i in items})}
    return {"person": pid, **person, "ladder": key, "since": since.isoformat(), "today": today.isoformat(),
            "dimensions": [{"name": n, "at_level": t} for n, t in (dims or [])],
            "items": items, "no_data": sorted(set(missing)), "facts": facts}


# -- check mode ------------------------------------------------------------

def sections(text):
    """{'## name': [(line no, line), ...]} for each level-2 section."""
    out, cur = {}, None
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            cur = line[3:].strip().lower()
            out[cur] = []
        elif cur is not None:
            out[cur].append((n, line))
    return out


def table_rows(lines):
    """[(line no, {column: cell})] for every table in `lines`."""
    rows, header = [], None
    for n, line in lines:
        if not line.strip().startswith("|"):
            header = None
            continue
        cells = [rp.unwrap(c) for c in rp.split_row(line)]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append((n, dict(zip(header, cells))))
    return rows


def check(report, cfg):
    text = read_text(Path(report))
    title = next((l for l in text.splitlines() if l.startswith("# ")), "")
    parts = [p.strip() for p in re.split(r"\s+[—-]\s+", title[2:])]
    pid = parts[1] if len(parts) > 1 and re.fullmatch(r"[a-z0-9-]+", parts[1]) else None
    m = re.search(r"^Review period:\s*(\d{4}-\d{2}-\d{2})\s+to\s+(\d{4}-\d{2}-\d{2})", text, re.M)
    if not pid or not m:
        return ["the report needs a title '# Evidence pack — <person-id> — ...' and a "
                "'Review period: YYYY-MM-DD to YYYY-MM-DD' line"], {}
    g = gather(pid, cfg, m.group(1))
    problems = []
    if m.group(2) != g["today"]:
        problems.append(f"review period ends {m.group(2)}, but today is {g['today']}")
    known = {i["ref"]: i for i in g["items"]}
    dims = {d["name"]: d["at_level"] for d in g["dimensions"]}
    if not dims:
        return [f"no data for {g['ladder']}: dimensions not checked"], {}
    secs = sections(text)
    body = secs.get("evidence by dimension")
    if body is None:
        return ["no `## Evidence by dimension` section"], {}
    by_dim, cur, ladder_lines = {}, None, set()
    for n, line in body:
        if line.startswith("### "):
            cur = line[4:].strip()
            if cur not in dims:
                problems.append(f"line {n}: '{cur}' is not a {g['ladder']} dimension ({', '.join(dims)})")
            by_dim.setdefault(cur, [])
            continue
        lm = re.match(r"^\s*>?\s*Ladder \(([^)]+)\):\s*(.+?)\s*$", line)
        if lm and cur:
            ladder_lines.add(n)
            want = dims.get(cur)
            if lm.group(1) != g.get("level") or (want and lm.group(2).strip('"') != want):
                problems.append(f"line {n}: the ladder line for {cur} is not the {g['ladder']} text at {g.get('level')}")
            continue
        if cur and line.strip().startswith("|"):
            by_dim[cur].append((n, line))
    for d in dims:
        if d not in by_dim:
            problems.append(f"no `### {d}` section: every ladder dimension gets one, even when it is a gap")
    placed, in_dim = set(), {}
    for d, lines in by_dim.items():
        for n, row in table_rows(lines):
            ref = row.get("ref", "")
            it = known.get(ref)
            if it is None:
                problems.append(f"line {n}: Ref '{ref}' is not an item evidence-pack.py gathered for {pid}")
                continue
            if row.get("date", "") != it["date"]:
                problems.append(f"line {n}: {ref} is dated {it['date'] or 'none'} in {it['key']}, not {row.get('date')!r}")
            if it["key"] not in row.get("source", ""):
                problems.append(f"line {n}: {ref} comes from `{it['key']}`; the Source cell must name it")
            placed.add(ref)
            in_dim.setdefault(d, []).append(it)
    not_placed = {row.get("ref", "") for _, row in table_rows(secs.get("not placed", []))}
    for ref in not_placed - set(known):
        problems.append(f"Not placed lists '{ref}', which is not a gathered item")
    for it in g["items"]:
        if it["in_period"] and it["ref"] not in placed | not_placed:
            problems.append(f"{it['ref']} ({it['key']}, {it['date']}) is in the period but neither placed nor listed under Not placed")
    gap_rows = {row.get("dimension", ""): (n, row.get("gap", "")) for n, row in table_rows(secs.get("gaps", []))}
    gaps = []
    for d in dims:
        rows = in_dim.get(d, [])
        fresh = [i for i in rows if i["in_period"]]
        if fresh:
            if d in gap_rows:
                problems.append(f"Gaps lists {d}, but it has evidence in the period")
            continue
        gaps.append(d)
        if d not in gap_rows:
            problems.append(f"{d} has no evidence in the period, but Gaps doesn't list it")
            continue
        n, why = gap_rows[d]
        if not rows and "no evidence" not in why.lower():
            problems.append(f"line {n}: {d} has no evidence at all; say 'no evidence'")
        if rows and "older" not in why.lower():
            problems.append(f"line {n}: {d} has only evidence older than {g['since']}; say 'older'")
    for d in gap_rows:
        if d not in dims:
            problems.append(f"Gaps lists '{d}', which is not a {g['ladder']} dimension")
    for n, line in enumerate(text.splitlines(), 1):
        if n in ladder_lines:
            continue
        for pat, what in BANNED:
            if pat.search(line):
                problems.append(f"line {n}: {what} — the pack is evidence only; Marc writes the review")
    pre = f"evidence.{pid}.{g['since']}."
    facts = {pre + "placed": len(placed), pre + "not-placed": len(not_placed & set(known)),
             pre + "gaps": len(gaps), pre + "gap-dimensions": ", ".join(gaps) if gaps else "none"}
    return problems, facts


# -- output ----------------------------------------------------------------

def human(r):
    out = [f"Evidence pack — {r['person']} ({r['kind']}, {r.get('level') or 'level unknown'}) — "
           f"{r['since']} to {r['today']} — ladder {r['ladder']}"]
    for k in r["no_data"]:
        out.append(f"no data for {k}")
    out.append("")
    rows = [[i["date"] or "none", "yes" if i["in_period"] else "older", i["ref"], i["key"], i["cite"],
             i["text"][:70], i["status"]] for i in r["items"]]
    out.append(td.md_table(["date", "in period", "ref", "key", "cite", "text", "status"], rows))
    out.append("")
    out.append("Dimensions: " + "; ".join(d["name"] for d in r["dimensions"]))
    out.append("")
    out.append("Facts (use with --fact):")
    out += [f"  {k}  {v}" for k, v in r["facts"].items()]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("person", nargs="?", help="the lead or engineer id")
    ap.add_argument("--since", help="start of the review period (default: six months before today)")
    ap.add_argument("--check", metavar="REPORT", help="check a written evidence pack instead")
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print everything as JSON")
    ap.add_argument("--fact", help="print one fact's value only")
    args = ap.parse_args(argv)
    td.reconfigure()
    if bool(args.person) == bool(args.check):
        ap.error("give a person id, or --check <report>")
    try:
        cfg, _ = td.open_config(args.config)
        if args.check:
            if not Path(args.check).is_file():
                print(f"evidence-pack: no such report: {args.check}", file=sys.stderr)
                return 1
            problems, facts = check(args.check, cfg)
        else:
            result = gather(args.person, cfg, args.since)
    except (ls.SourceError, ValueError) as e:
        print(f"evidence-pack: {e}", file=sys.stderr)
        return 1
    if args.check:
        if args.fact or args.json:
            code = td.finish(args, facts, {"problems": problems}, lambda: "")
            return code if args.fact else (1 if problems else code)
        if problems:
            print(f"evidence-pack --check: {args.check}")
            for p in problems:
                print(f"  PROBLEM  {p}")
            return 1
        print(f"evidence-pack --check: {args.check}: every row traces to a gathered item, "
              f"every dimension is placed or named as a gap, no rating language")
        return 0
    return td.finish(args, result["facts"], {k: v for k, v in result.items() if k != "facts"},
                     lambda: human(result))


if __name__ == "__main__":
    sys.exit(main())
