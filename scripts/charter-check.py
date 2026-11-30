#!/usr/bin/env python3
"""Check a project charter, and give the initiative figures a charter cites.

    python scripts/charter-check.py <charter.md> [--initiative ID] [--config PATH] [--json]
    python scripts/charter-check.py --initiative ID --fact ID [--config PATH]

A charter passes when:
  1. it passes the principles gate (scripts/principles-gate.py: names every
     principle it breaks, answers each initiative test);
  2. its `## Milestones` table has an Owner column and every row has a real
     owner: one named role from `org` (a `reporting_line[]` role such as
     "Director of Engineering", or "<squad name or id> lead" such as "Platform
     lead"), any case, Markdown marks and edge punctuation ignored. A bare team
     ("Platform") is not an owner: a team with no named role is how a milestone
     goes unowned (the project-charter house rule). Empty, a
     `{placeholder}`, GAP / TBD / TODO / unowned / none (with or without more
     words after), or anything starting with "all" fails. When `org` has no data
     only that placeholder check runs, and the output says "no data for org";
  3. with --initiative, every milestone id of that initiative (`initiatives`)
     appears in the table's first column.

Facts for an initiative (`--fact`, read from `initiatives`):
    charter.<id>.milestones            milestones in the initiative
    charter.<id>.squads                distinct squads named on milestones ("all" not counted)
    charter.<id>.launch                the launch commitment date
    charter.<id>.slip-days.<milestone> current_due minus original_due, in days
    charter.<id>.max-slip-days         the largest of those

When `initiatives` has no data (`none`, missing, or a `docs`/Markdown/`mcp` source the script can't read),
every `charter.*` fact prints "no data for initiatives" (exit 0), and a charter is checked without the milestone
coverage rule, with a line "no data for initiatives". An id that real data lacks is still "no initiative <id>".

Exit code 0 on a pass, 1 on a fail, 2 when the charter can't be read (not UTF-8 text: the message names the
file). Read-only. Standard library only.
"""

import argparse
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ls = _load("load_source", "load-source.py")
pg = _load("principles_gate", "principles-gate.py")
ft = pg.ft

NO_OWNER = re.compile(r"^(\{|(all|gap|tbd|tbc|todo|unowned|none|nobody|n/?a)\b|-+$|\?+$|$)", re.IGNORECASE)


def owner_names(org):
    """Lower-case names an owner cell may hold: the `reporting_line` roles and "<squad name or id>
    lead". A bare squad name or id is left out: a team with no named role is not an owner (house
    rule). None when `org` has no data."""
    if ft.no_data(org) or not isinstance(org, dict):
        return None
    names = {str(r).lower() for r in org.get("reporting_line") or []}
    for sq in org.get("squads") or []:
        for n in (sq.get("name"), sq.get("id")):
            if n:
                names.add(f"{n} lead".lower())
    return names


def owner_problem(first, cell, names):
    """Why a milestone's owner cell is not an owner, or None."""
    owner = " ".join(pg.clean(cell).split())
    if NO_OWNER.match(owner):
        return f"milestone '{first}' has no owner"
    if names is not None and owner.lower() not in names:
        return f"milestone '{first}' has no owner: '{cell}' is not one role named in `org` (a team needs a named role, e.g. '<team> lead')"
    return None


def milestones_table(text):
    """[{cells...}] rows of the `## Milestones` table, keyed by lower-case header; None if no section."""
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if re.match(r"^##\s+milestones\b", l.strip(), re.IGNORECASE)), None)
    if start is None:
        return None
    header, rows = None, []
    for line in lines[start + 1:]:
        if re.match(r"^#{1,2}\s", line):
            break
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`").strip("*").strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append({header[i]: (cells[i] if i < len(cells) else "") for i in range(len(header))})
    return rows if header else []


def find_initiative(data, ident):
    """The initiative record for `ident`; None when `initiatives` has no data; SourceError when the
    data has no such id."""
    if ft.no_data(data) or not isinstance(data, dict):
        return None
    files = data.get("files")
    records = list(files.values()) if isinstance(files, dict) else [data]
    for rec in records:
        if isinstance(rec, dict) and rec.get("id") == ident:
            return rec
    raise ls.SourceError(f"no initiative {ident} in initiatives")


def initiative_facts(ini):
    ident = ini["id"]
    ms = ini.get("milestones") or []
    out = {
        f"charter.{ident}.milestones": len(ms),
        f"charter.{ident}.squads": len({m.get("squad") for m in ms if m.get("squad") not in (None, "all")}),
        f"charter.{ident}.launch": (ini.get("launch_commitment") or {}).get("date", "none"),
    }
    slips = []
    for m in ms:
        if m.get("original_due") and m.get("current_due"):
            d = (date.fromisoformat(m["current_due"]) - date.fromisoformat(m["original_due"])).days
            out[f"charter.{ident}.slip-days.{m['id']}"] = d
            slips.append(d)
    out[f"charter.{ident}.max-slip-days"] = max(slips) if slips else 0
    return out


def check(text, principles, decisions, initiative=None, owners=None):
    """`owners`: owner_names(org), or None when `org` has no data (placeholder check only)."""
    problems = []
    g = pg.gate(text, principles, decisions)
    problems += [f"principles gate: {p}" for p in g["problems"]]
    rows = milestones_table(text)
    if rows is None:
        problems.append("no '## Milestones' section")
        rows = []
    elif not rows:
        problems.append("the Milestones section has no table")
    elif "owner" not in rows[0]:
        problems.append("the Milestones table has no Owner column")
    else:
        for r in rows:
            first = next(iter(r.values()), "")
            why = owner_problem(first, r.get("owner", ""), owners)
            if why:
                problems.append(why)
    if initiative is not None:
        firsts = {next(iter(r.values()), "") for r in rows}
        for m in initiative.get("milestones") or []:
            if m["id"] not in firsts:
                problems.append(f"milestone '{m['id']}' of {initiative['id']} is not in the Milestones table")
    return {"passed": not problems, "problems": problems, "milestones": len(rows), "breaks": g["breaks"],
            "no_data": g["no_data"] + (["org"] if owners is None else [])}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("charter", nargs="?", help="the charter (Markdown) to check")
    ap.add_argument("--initiative", help="the initiative id the charter is for")
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="print the result as JSON")
    g.add_argument("--fact", metavar="ID", help="print one initiative fact (needs --initiative)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        cfg = ls.load_config(args.config)
        ini = find_initiative(ls.load("initiatives", cfg), args.initiative) if args.initiative else None
        no_ini = bool(args.initiative) and ini is None
        if args.fact:
            if no_ini and args.fact.startswith("charter."):
                print(ft.no_data_text("initiatives"))
                return 0
            facts = initiative_facts(ini) if ini else {}
            if args.fact not in facts:
                print(f"charter-check: no fact {args.fact}", file=sys.stderr)
                return 1
            print(facts[args.fact])
            return 0
        if not args.charter:
            ap.error("give a charter to check, or --initiative with --fact")
        principles, decisions = pg.load_inputs(cfg)
        owners = owner_names(ls.load("org", cfg))
    except ls.SourceError as e:
        print(f"charter-check: {e}", file=sys.stderr)
        return 1
    path = Path(args.charter)
    if not path.is_file():
        print(f"charter-check: no such charter: {path}")
        return 1
    try:
        text = pg.read_draft(path)
    except ValueError as e:
        print(f"charter-check: {e}")
        return 2
    result = check(text, principles, decisions, ini, owners)
    if no_ini:
        result["no_data"].append("initiatives")
    if args.json:
        print(json.dumps(ls.read_log.stamp(result), indent=2, ensure_ascii=False))
    else:
        print(f"charter-check: {path}")
        print(f"  milestones: {result['milestones']}; breaks: {', '.join(result['breaks']) or 'none'}")
        if "decisions" in result["no_data"]:
            print(f"  {pg.NO_DECISIONS}")
        if "initiatives" in result["no_data"]:
            print("  no data for initiatives: milestone coverage was not checked")
        if "org" in result["no_data"]:
            print("  no data for org: milestone owners were checked only for gaps and placeholders")
        for p in result["problems"]:
            print(f"  FAIL  {p}")
        print("PASS" if result["passed"] else "FAIL")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
