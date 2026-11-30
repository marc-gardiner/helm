#!/usr/bin/env python3
"""Re-run every Check in a report's Figures table and compare it with the stated Value.

    python scripts/claims-check.py <report.md> [--config PATH]

Each row of the report's `## Figures` table (Fact id | Figure | Value | Source |
Check) whose Check is set is run from the repo root, and what it prints is
compared with the row's Value: as text after trimming, or numerically when both
are numbers (12 == 12.0). A Check must start `python scripts/` and name a script
in scripts/, and must not write a file: a Check with `--write`, `--write-*` or
`--save` (or a shortened form of one), a `>` redirect or `tee` - the file writes
check-config W1 warns on and the loader refuses - is refused, never run. Anything
else is refused too. Checks run with HELM_CONFIG set
to the config in force (--config, else HELM_CONFIG, local, example), and must be
read-only and print only the value.

Every table in the Figures section is read (outer pipes optional). Exit code 0
when every Check agrees (rows with no Check are listed as unchecked), 1 on any
wrong value, refused or failing Check, a fact id given two values, or a Figures
table without a Fact id, Value or Check column (its rows can't be read).
Standard library only.
"""

import argparse
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import report_parts as rp  # noqa: E402

_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)


def check_command(check):
    """(argv, None) for an allowed Check, or (None, reason) for one that is refused."""
    if not check.startswith("python scripts/"):
        return None, "a Check must start `python scripts/`"
    argv, shell = ls.command_argv(check)
    if shell or len(argv) < 2:
        return None, "a Check must name a script"
    script = (REPO / argv[1]).resolve()
    if script.parent != (REPO / "scripts").resolve() or script.suffix != ".py" or not script.is_file():
        return None, f"{argv[1]} is not a script in scripts/"
    w = ls.cc.command_file_write(check)  # the loader's and W1's file-write check (HB-112)
    if w:
        return None, f"a Check must be read-only; it has '{w}'"
    return argv, None


def run_checks(report, config_path, timeout=120):
    """[(status, row, detail)] for every Figures row; status is ok/wrong/refused/error/unchecked/duplicate."""
    parsed = rp.read_report(report)
    env = {**os.environ, "HELM_CONFIG": str(config_path), "PYTHONIOENCODING": "utf-8"}
    results, seen = [], {}
    for row in parsed["figures"]:
        fact, value, check = row.get("fact_id", ""), row.get("value", ""), row.get("check", "")
        if fact in seen and not rp.same_value(seen[fact], value):
            results.append(("duplicate", row, f"also given as {seen[fact]}"))
        seen.setdefault(fact, value)
        if not check:
            results.append(("unchecked", row, ""))
            continue
        argv, why = check_command(check)
        if argv is None:
            results.append(("refused", row, why))
            continue
        try:
            r = subprocess.run(argv, cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", env=env, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            results.append(("error", row, str(e)))
            continue
        if r.returncode != 0:
            results.append(("error", row, f"exit {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"))
            continue
        got = r.stdout.strip()
        results.append(("ok" if rp.same_value(value, got) else "wrong", row, got))
    return parsed, results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report", help="the report (Markdown) to check")
    ap.add_argument("--config", help="config the Checks resolve keys through")
    ap.add_argument("--timeout", type=int, default=120, help="seconds per Check (default 120)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    report = Path(args.report)
    if not report.is_file():
        print(f"claims-check: no such report: {report}")
        return 1
    config_path, _ = ls.cc.choose_config(args.config)
    try:
        parsed, results = run_checks(report, Path(config_path).resolve(), args.timeout)
    except rp.ReportError as e:
        print(f"claims-check: {e}")
        return 1
    print(f"claims-check: {report}")
    if not parsed["figures_found"]:
        print("no Figures table - nothing to check")
        return 0
    counts = {}
    for problem in parsed["figures_problems"]:  # a table it couldn't read fails (HB-113)
        counts["error"] = counts.get("error", 0) + 1
        print(f"  ERROR      {problem}")
    for status, row, detail in results:
        counts[status] = counts.get(status, 0) + 1
        fact, value = row.get("fact_id", ""), row.get("value", "")
        where = f"line {row['line']}"
        if status == "ok":
            print(f"  OK         {fact} = {value}")
        elif status == "unchecked":
            print(f"  UNCHECKED  {fact} = {value} (no Check)")
        elif status == "wrong":
            print(f"  WRONG      {fact} ({where}): report says {value}, the Check prints {detail}  [{row['check']}]")
        elif status == "refused":
            print(f"  REFUSED    {fact} ({where}): {detail}: {row['check']}")
        elif status == "duplicate":
            print(f"  DUPLICATE  {fact} ({where}): {value}, {detail}")
        else:
            print(f"  ERROR      {fact} ({where}): the Check failed, {detail}  [{row['check']}]")
    print()
    print(", ".join(f"{counts.get(s, 0)} {s}" for s in ("ok", "wrong", "refused", "error", "duplicate", "unchecked")))
    failed = any(counts.get(s) for s in ("wrong", "refused", "error", "duplicate"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
