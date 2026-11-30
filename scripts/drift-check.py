#!/usr/bin/env python3
"""Flag where a report contradicts an earlier report on the same fact.

    python scripts/drift-check.py <report.md> [--dir DIR] [--config PATH] [--strict]

Reads the Figures table of <report.md> and of every other report (`*.md`, any
depth) in DIR (default: the config's output_dir). A fact is the same when the
Fact id is the same. For each earlier report holding a fact this one states:

  CONTRADICTION  same As of date (or a date missing) and a different value. Fails.
  CHANGED        an earlier As of date and a different value: the data moved.
                 Listed; fails only with --strict.

Reports with a later As of date than this one are not compared. Values compare as
text after trimming, or numerically when both are numbers. Exit code 0 when there
is no contradiction, 1 otherwise - and 1 when this report's Figures section has a
table without a Fact id, Value or Check column. Read-only. Standard library only.
"""

import argparse
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import report_parts as rp  # noqa: E402

_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)


def compare(report, folder):
    """(contradictions, changes): lists of (fact_id, this_value, earlier_value, earlier_path, earlier_as_of)."""
    report = Path(report).resolve()
    this = rp.read_report(report)
    facts = {}
    for row in this["figures"]:
        facts.setdefault(row.get("fact_id", ""), row.get("value", ""))
    contradictions, changes = [], []
    root = Path(folder).resolve()
    for other in sorted(Path(folder).rglob("*.md")):
        if other.resolve() == report or not other.is_file():
            continue
        if root not in other.resolve().parents:
            continue  # reached through a link or junction to a folder outside this one: not its reports
        try:
            earlier = rp.read_report(other)
        except rp.ReportError:
            continue  # an earlier report that isn't readable text: nothing to compare
        a, b = this["as_of"], earlier["as_of"]
        if a and b and b > a:
            continue  # a later report: not "earlier"
        for row in earlier["figures"]:
            fact = row.get("fact_id", "")
            if fact not in facts or rp.same_value(facts[fact], row.get("value", "")):
                continue
            hit = (fact, facts[fact], row.get("value", ""), other, b)
            (contradictions if not (a and b) or a == b else changes).append(hit)
    return contradictions, changes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report", help="the report (Markdown) to check")
    ap.add_argument("--dir", help="folder of earlier reports (default: the config's output_dir)")
    ap.add_argument("--config", help="config whose output_dir is the default --dir")
    ap.add_argument("--strict", action="store_true", help="a changed value also fails")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    report = Path(args.report)
    if not report.is_file():
        print(f"drift-check: no such report: {report}")
        return 1
    if args.dir:
        folder = Path(args.dir)
    else:
        cfg = ls.load_config(args.config)
        folder = ls.cc.resolve_path(cfg.get("output_dir", ".untracked/"))
    print(f"drift-check: {report} against {folder}")
    if not folder.is_dir():
        print("no earlier reports (folder does not exist)")
        return 0
    try:
        problems = rp.read_report(report)["figures_problems"]
        contradictions, changes = compare(report, folder)
    except rp.ReportError as e:
        print(f"drift-check: {e}")
        return 1
    for problem in problems:  # rows it can't read can't be compared (HB-113)
        print(f"  ERROR          {problem}")
    for fact, now, before, path, as_of in contradictions:
        print(f"  CONTRADICTION  {fact}: this report says {now}, {ls.cc.shown(path)} says {before}"
              f" (as of {as_of or 'unknown'})")
    for fact, now, before, path, as_of in changes:
        print(f"  CHANGED        {fact}: now {now}, was {before} in {ls.cc.shown(path)} (as of {as_of})")
    print()
    print(f"{len(contradictions)} contradiction(s), {len(changes)} change(s)")
    return 1 if problems or contradictions or (args.strict and changes) else 0


if __name__ == "__main__":
    sys.exit(main())
