#!/usr/bin/env python3
"""Find people's and customers' names in a report before it is shared.

    python scripts/leak-check.py <report.md> [--config PATH]

Names come from the `people.names` source, read through the config (--config,
else HELM_CONFIG, local, example): `people` maps each person id to a display
name, and `customers` lists customer names. A hit is, case-insensitive and on
word boundaries: a person's full name; their first + last name when the full
name has more parts; a hyphenated person id (`priya-raman` spells the name); a
customer name. Each hit prints with its line number.

Exit code 0 when there is no hit, 1 on any hit, 2 when the names can't be read
(no data for people.names), so a share step fails closed. Read-only.
Standard library only.
"""

import argparse
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)


def name_pattern(name):
    words = name.split()
    return re.compile(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in words) + r"(?!\w)", re.IGNORECASE)


def patterns(names):
    """[(compiled pattern, label)] for a people.names record."""
    out = []
    people = names.get("people") or {}
    if isinstance(people, list):  # [{id, name}] is accepted too
        people = {p.get("id"): p.get("name") for p in people if isinstance(p, dict)}
    for pid, name in people.items():
        if not isinstance(name, str) or not name.strip():
            continue
        words = name.split()
        forms = {" ".join(words)}
        if len(words) > 2:
            forms.add(f"{words[0]} {words[-1]}")
        for form in sorted(forms):
            out.append((name_pattern(form), f"person {pid}"))
        if isinstance(pid, str) and "-" in pid:
            out.append((re.compile(r"(?<![\w-])" + re.escape(pid) + r"(?![\w-])", re.IGNORECASE), f"person {pid}"))
    for customer in names.get("customers") or []:
        if isinstance(customer, str) and customer.strip():
            out.append((name_pattern(customer), "customer"))
    return out


def find_leaks(text, names):
    """[(line number, matched text, label)] for every name found in `text`."""
    pats = patterns(names)
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for pat, label in pats:
            for m in pat.finditer(line):
                hits.append((n, m.group(0), label))
    return sorted(set(hits))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report", help="the report (Markdown) to check")
    ap.add_argument("--config", help="config that says where people.names lives")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    report = Path(args.report)
    try:
        text = report.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        print(f"leak-check: can't read {report}: {e}")
        return 2
    try:
        names = ls.load("people.names", args.config)
    except ls.SourceError as e:
        print(f"leak-check: can't read people.names: {e}")
        return 2
    if names.get("none") or not isinstance(names, dict) or not (names.get("people") or names.get("customers")):
        print("leak-check: no data for people.names - can't check, so the report can't be shared")
        return 2
    hits = find_leaks(text, names)
    print(f"leak-check: {report}")
    for n, found, label in hits:
        print(f"  line {n}: {found} ({label})")
    print(f"{len(hits)} name(s) found")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
