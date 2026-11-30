#!/usr/bin/env python3
"""Check a project charter, and give the initiative figures a charter cites.

    python scripts/charter-check.py <charter.md> [--initiative ID] [--config PATH] [--json]
    python scripts/charter-check.py --initiative ID --fact ID [--config PATH]

A charter passes when:
  1. it passes the principles gate (scripts/principles-gate.py: names every
     principle it breaks, answers each initiative test);
  2. its `## Milestones` table has an Owner column and every row has a real
     owner (not empty, not a `{placeholder}`, not "all", GAP, TBD or unowned);
  3. with --initiative, every milestone id of that initiative (`initiatives`)
     appears in the table's first column.

Facts for an initiative (`--fact`, read from `initiatives`):
    charter.<id>.milestones            milestones in the initiative
    charter.<id>.squads                distinct squads named on milestones ("all" not counted)
    charter.<id>.launch                the launch commitment date
    charter.<id>.slip-days.<milestone> current_due minus original_due, in days
    charter.<id>.max-slip-days         the largest of those

Exit code 0 on a pass, 1 on a fail. Read-only. Standard library only.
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

NO_OWNER = re.compile(r"^(\{.*\}|all|gap|tbd|todo|unowned|none|-+|\?+|)$", re.IGNORECASE)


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
    if not isinstance(data, dict) or data.get("none"):
        raise ls.SourceError("no data for initiatives")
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


def check(text, principles, decisions, initiative=None):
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
            if NO_OWNER.match(r.get("owner", "").strip()):
                problems.append(f"milestone '{first}' has no owner")
    if initiative is not None:
        firsts = {next(iter(r.values()), "") for r in rows}
        for m in initiative.get("milestones") or []:
            if m["id"] not in firsts:
                problems.append(f"milestone '{m['id']}' of {initiative['id']} is not in the Milestones table")
    return {"passed": not problems, "problems": problems, "milestones": len(rows), "breaks": g["breaks"],
            "no_data": g["no_data"]}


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
        if args.fact:
            facts = initiative_facts(ini) if ini else {}
            if args.fact not in facts:
                print(f"charter-check: no fact {args.fact}", file=sys.stderr)
                return 1
            print(facts[args.fact])
            return 0
        if not args.charter:
            ap.error("give a charter to check, or --initiative with --fact")
        principles, decisions = pg.load_inputs(cfg)
    except ls.SourceError as e:
        print(f"charter-check: {e}", file=sys.stderr)
        return 1
    path = Path(args.charter)
    if not path.is_file():
        print(f"charter-check: no such charter: {path}")
        return 1
    result = check(path.read_text(encoding="utf-8-sig"), principles, decisions, ini)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"charter-check: {path}")
        print(f"  milestones: {result['milestones']}; breaks: {', '.join(result['breaks']) or 'none'}")
        if result["no_data"]:
            print(f"  {pg.NO_DECISIONS}")
        for p in result["problems"]:
            print(f"  FAIL  {p}")
        print("PASS" if result["passed"] else "FAIL")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
