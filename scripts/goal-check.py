#!/usr/bin/env python3
"""Check a growth-plan goal: dated milestones, each mapped to a ladder competency (growth-plan goal).

    python scripts/goal-check.py <report.md> [--config PATH] [--json | --fact FACT-ID]

Reads the report's `## Goal` section, written in the HR system's goal shape
(templates/growth-plan.md): `Start:` and `Due:` lines, then a milestones table
with the columns Due | Milestone | Competency | Done signal. Checks that

  - the goal has a start and a due date, start before due
  - there are at least two milestones, each with an ISO due date inside the goal
    window, in date order, the last one on or before the goal's due date
  - every Competency cell names a dimension of the ladder the goal is set against
    (the `Ladder:` line: `career.lead-ladder` or `career.engineer-ladder`, read through
    the config, so a local config can point it at the department's own framework)
  - every Done signal cell is filled in

Exit 1 listing every problem; a report or ladder file that isn't UTF-8 text is named, exit 1.
Fact ids: goal.<person>.milestones, .start, .due,
.months, where <person> is the id in the title ("# Growth plan — <id> — ..."), so
two people's goals never share a fact id. Read-only. Standard library only.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_parts as rp  # noqa: E402
import team_data as td  # noqa: E402

LADDERS = ("career.lead-ladder", "career.engineer-ladder")


def ladder_dimensions(key, cfg):
    """Dimension names from a ladder's `## Dimensions` section (### headings, numbering removed)."""
    src = td.ls.load(key, cfg)
    files = src.get("files") if isinstance(src, dict) else None
    if not isinstance(files, list):
        return None
    dims = []
    for f in files:
        path = td.ls.cc.resolve_path(f)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as e:
            raise td.ls.SourceError(f"{key}: {path} is not UTF-8 text ({e.reason}): save it as UTF-8") from None
        inside = False
        for line in text.splitlines():
            if line.startswith("## "):
                inside = line[3:].strip().lower().startswith("dimensions")
            elif inside and line.startswith("### "):
                dims.append(re.sub(r"^\d+\.\s*", "", line[4:]).strip())
    return dims


def goal_section(text):
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.strip().lower().startswith("## goal")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start + 1:end]


def field(lines, name):
    pat = re.compile(rf"^\s*[-*]?\s*\**{name}:\**\s*(.+?)\s*$", re.IGNORECASE)
    for line in lines:
        m = pat.match(line)
        if m:
            return m.group(1).strip("* `")
    return None


def milestones(lines):
    rows, header = [], None
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [rp.unwrap(c) for c in rp.split_row(line)]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append(dict(zip(header, cells)))
    return header or [], rows


def person_of(text):
    for line in text.splitlines():
        if line.startswith("# "):
            parts = [p.strip() for p in re.split(r"\s+[—-]\s+", line[2:])]
            return parts[1] if len(parts) > 1 and re.fullmatch(r"[a-z0-9-]+", parts[1]) else None
    return None


def check(report, cfg):
    problems, facts = [], {}
    try:
        text = Path(report).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise td.ls.SourceError(f"{report} is not UTF-8 text ({e.reason}): save it as UTF-8") from None
    who = person_of(text)
    pre = f"goal.{who}." if who else "goal."
    lines = goal_section(text)
    if lines is None:
        return ["no `## Goal` section"], facts
    start, due, ladder = field(lines, "Start"), field(lines, "Due"), field(lines, "Ladder")
    try:
        s, e = td.d(start), td.d(due)
        facts.update({pre + "start": s.isoformat(), pre + "due": e.isoformat(),
                      pre + "months": (e.year - s.year) * 12 + e.month - s.month})
        if s >= e:
            problems.append(f"start {s} is not before due {e}")
    except (TypeError, ValueError):
        problems.append(f"goal needs ISO `Start:` and `Due:` lines (got {start!r}, {due!r})")
        s = e = None
    if ladder not in LADDERS:
        problems.append(f"`Ladder:` must be one of {', '.join(LADDERS)} (got {ladder!r})")
        dims = None
    else:
        dims = ladder_dimensions(ladder, cfg)
        if dims is None:
            problems.append(f"no data for {ladder}: competencies not checked")
    header, rows = milestones(lines)
    for col in ("due", "milestone", "competency", "done signal"):
        if col not in header:
            problems.append(f"milestones table has no `{col}` column")
    if problems and not rows:
        return problems, facts
    facts[pre + "milestones"] = len(rows)
    if len(rows) < 2:
        problems.append(f"{len(rows)} milestone(s): a goal needs at least two")
    prev = None
    lowered = {x.lower(): x for x in dims or []}
    for n, r in enumerate(rows, 1):
        try:
            when = td.d(r.get("due", ""))
        except ValueError:
            problems.append(f"milestone {n}: due {r.get('due')!r} is not an ISO date")
            continue
        if s and e and not s <= when <= e:
            problems.append(f"milestone {n}: due {when} is outside the goal ({s} to {e})")
        if prev and when < prev:
            problems.append(f"milestone {n}: due {when} is before the one above it ({prev})")
        prev = when
        comp = (r.get("competency") or "").strip()
        if dims is not None and comp.lower() not in lowered:
            problems.append(f"milestone {n}: competency {comp!r} is not a {ladder} dimension ({', '.join(dims)})")
        if not (r.get("done signal") or "").strip():
            problems.append(f"milestone {n}: no done signal")
    return problems, facts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report", help="the growth-plan report (Markdown)")
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print the problems and facts as JSON")
    ap.add_argument("--fact", help="print one fact's value only")
    args = ap.parse_args(argv)
    td.reconfigure()
    if not Path(args.report).is_file():
        print(f"goal-check: no such report: {args.report}", file=sys.stderr)
        return 1
    try:
        cfg, _ = td.open_config(args.config)
        problems, facts = check(args.report, cfg)
    except td.ls.SourceError as e:
        print(f"goal-check: {e}", file=sys.stderr)
        return 1
    if args.fact or args.json:
        code = td.finish(args, facts, {"problems": problems}, lambda: "")
        return code if args.fact else (1 if problems else code)
    if problems:
        print(f"goal-check: {args.report}")
        for p in problems:
            print(f"  PROBLEM  {p}")
        return 1
    count = next((v for k, v in facts.items() if k.endswith(".milestones")), 0)
    print(f"goal-check: {args.report}: {count} milestones, every one dated "
          f"and mapped to a ladder competency")
    return 0


if __name__ == "__main__":
    sys.exit(main())
