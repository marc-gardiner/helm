#!/usr/bin/env python3
"""Check a draft (an ADR, a decision draft, a project charter) against the principles gate.

    python scripts/principles-gate.py <draft.md> [--config PATH] [--json]

The gate is the draft's `## Principles check` section. It passes when:

  1. the section exists;
  2. its table (Principle | Stance | Why) names only ids that are principles in
     the `principles` source, each with a stance of `upholds`, `breaks` or `n/a`;
  3. a `- **Breaks:**` line lists exactly the table's `breaks` rows, or says `none`;
  4. every principle that a decision record this draft is about breaks (from
     `decisions`: `principles[].stance = breaks`) is in that Breaks line. The
     draft is about a record when its title names the id, or a
     `**Decision record:**` line does;
  5. every initiative test in `principles` (kind `initiative test`, e.g. T1, T2)
     has a line `- **<id> ...:** <answer>` with a real answer (not empty, not a
     `{placeholder}`, not TBD).

Exit code 0 on a pass, 1 on a fail (each reason printed), 2 when `principles`
has no data. Read-only. Standard library only. Importable: gate(text, principles, decisions).
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

STANCES = ("upholds", "breaks", "n/a")
HEADING = re.compile(r"^(#{2,6})\s+principles check\b", re.IGNORECASE)
PLACEHOLDER = re.compile(r"^\{.*\}$|^(tbd|todo|\?+|-+|n/?a)$", re.IGNORECASE)


def section(text):
    """The lines of the `## Principles check` section, or None."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = HEADING.match(line.strip())
        if m:
            level = len(m.group(1))
            out = []
            for nxt in lines[i + 1:]:
                h = re.match(r"^(#{1,6})\s", nxt)
                if h and len(h.group(1)) <= level:
                    break
                out.append(nxt)
            return out
    return None


def cells(line):
    body = line.strip().strip("|")
    return [c.strip().strip("`").strip("*").strip() for c in body.split("|")]


def labelled(lines, label):
    """The answer text of a `- **<label>...:** answer` line, or None if there is no such line."""
    pat = re.compile(r"^\s*[-*]\s+\*\*" + re.escape(label) + r"\b[^*]*\*\*\s*(.*)$", re.IGNORECASE)
    for line in lines:
        m = pat.match(line)
        if m:
            return m.group(1).strip().lstrip(":").strip()
    return None


def ids_in(text, known):
    return {tok for tok in re.findall(r"[A-Za-z]+-?\d+", text or "") if tok in known}


def subject_decisions(text, decision_ids):
    """Decision ids this draft is about: named in its title or on a `**Decision record:**` line."""
    lines = text.splitlines()
    title = next((l for l in lines if l.startswith("# ")), "")
    found = ids_in(title, decision_ids)
    for l in lines:
        if re.search(r"\*\*Decision record:?\*\*", l, re.IGNORECASE):
            found |= ids_in(l, decision_ids)
    return found


def gate(text, principles, decisions=()):
    """{passed, problems[], breaks[], table[], tests{}} for a draft's text."""
    principle_ids = {p["id"] for p in principles if p.get("kind") == "principle"}
    test_ids = [p["id"] for p in principles if p.get("kind") == "initiative test"]
    problems, table, tests = [], [], {}
    sec = section(text)
    if sec is None:
        return {"passed": False, "problems": ["no '## Principles check' section"], "breaks": [], "table": [], "tests": {}}
    for line in sec:
        if not line.strip().startswith("|"):
            continue
        row = cells(line)
        if not row or row[0].lower() in ("principle", "") or re.fullmatch(r":?-{3,}:?", row[0]):
            continue
        pid, stance = row[0], (row[1].lower() if len(row) > 1 else "")
        table.append({"id": pid, "stance": stance})
        if pid not in principle_ids:
            problems.append(f"table names '{pid}', which is not a principle in `principles`")
        if stance not in STANCES:
            problems.append(f"{pid}: stance '{stance}' is not one of {', '.join(STANCES)}")
    table_breaks = {r["id"] for r in table if r["stance"] == "breaks"}
    breaks_line = labelled(sec, "Breaks")
    if breaks_line is None:
        problems.append("no '- **Breaks:**' line (list the principles this breaks, or say none)")
        stated = set()
    else:
        stated = ids_in(breaks_line, principle_ids)
        if not stated and not breaks_line.lower().startswith("none"):
            problems.append(f"the Breaks line names no principle id and doesn't say none: '{breaks_line}'")
        if stated != table_breaks:
            problems.append(f"the Breaks line says {sorted(stated) or 'none'} but the table's breaks rows are "
                            f"{sorted(table_breaks) or 'none'}")
    by_id = {d["id"]: d for d in decisions}
    for did in sorted(subject_decisions(text, set(by_id))):
        logged = {p["id"] for p in by_id[did].get("principles") or [] if p.get("stance") == "breaks"}
        missing = logged - stated
        if missing:
            problems.append(f"{did} breaks {', '.join(sorted(missing))} in `decisions`, but the draft doesn't say so")
    for tid in test_ids:
        answer = labelled(sec, tid)
        tests[tid] = answer
        if answer is None:
            problems.append(f"no '- **{tid} ...:**' line answering initiative test {tid}")
        elif not answer or PLACEHOLDER.match(answer):
            problems.append(f"initiative test {tid} is not answered ('{answer}')")
    return {"passed": not problems, "problems": problems, "breaks": sorted(stated), "table": table, "tests": tests}


def load_inputs(config=None):
    cfg = ls.load_config(config)
    pr = ls.load("principles", cfg)
    if not isinstance(pr, dict) or pr.get("none"):
        raise ls.SourceError("no data for principles")
    dec = ls.load("decisions", cfg)
    decisions = [] if not isinstance(dec, dict) or dec.get("none") else dec.get("decisions") or []
    return pr.get("principles") or [], decisions


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("draft", help="the draft (Markdown) to check")
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        principles, decisions = load_inputs(args.config)
    except ls.SourceError as e:
        print(f"principles-gate: {e}")
        return 2
    path = Path(args.draft)
    if not path.is_file():
        print(f"principles-gate: no such draft: {path}")
        return 1
    result = gate(path.read_text(encoding="utf-8-sig"), principles, decisions)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"principles-gate: {path}")
        print(f"  breaks: {', '.join(result['breaks']) or 'none'}")
        for p in result["problems"]:
            print(f"  FAIL  {p}")
        print("PASS" if result["passed"] else "FAIL")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
