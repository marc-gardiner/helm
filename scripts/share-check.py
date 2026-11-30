#!/usr/bin/env python3
"""Decide whether a report may be shared with the leads or with Marc's manager.

    python scripts/share-check.py <report.md> --share leads|manager [--config PATH]

Fails (exit 1) when any of these is true:
  - the header has no `Tier:`, or says `private`
  - the header has no `Sources:` keys, or a listed key's tier (docs/SOURCES.md)
    is private or unknown. Every `Sources:` line counts, and the lines a long
    one wraps onto; a known key on them counts with or without backticks.
  - the rest of the header, or any cell of a Figures table (the Source column,
    a Check that runs `load-source.py <key>`, a column headed otherwise), names a
    key the Sources line doesn't list; that key's tier counts too. Outside
    backticks a key is matched as a whole word, and a key with no dot (`okrs`,
    `meetings`) is matched outside the Sources line only when backticked, so
    ordinary words don't count.
  - a Figures table has no `Source` column
  - the header tier is less strict than the strictest tier of its sources
    (header keys and Figures keys together)
  - the header has no `Config:`, or it names another config than the one in force
    (`example`, `local`, or a path), so the leak check would use another
    config's names than the ones beside the report's data
  - the leak check finds a person's or customer's name, or can't run

The leak check is the `checks.leak` source: a `command` run with the report's path
added at the end (the example config points it at `python scripts/leak-check.py`;
a real config may point it at another read-only checker). It runs from the repo
root with HELM_CONFIG set to the config in force; any non-zero exit fails the share.
`checks.leak` set to none, or missing, fails the share too.

Both audiences get the same rules today: no private sources, no names.
Read-only. Standard library only.
"""

import argparse
import importlib.util
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import report_parts as rp  # noqa: E402

_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)
cc = ls.cc

AUDIENCES = ("leads", "manager")


def tier_problems(parsed, meta):
    """Reasons the header and sources make the report unshareable (empty list if none)."""
    problems = []
    tier = (parsed["tier"] or "").lower()
    if not tier:
        problems.append("the header has no 'Tier:'")
    elif tier not in cc.TIERS:
        problems.append(f"the header tier '{parsed['tier']}' is not one of {', '.join(cc.TIERS)}")
    elif tier == "private":
        problems.append("the header tier is private")
    known = set(meta)
    keys = list(parsed["sources"])
    # a known key on a Sources line counts with or without backticks (HB-117)
    keys += [k for k in rp.mentioned_keys(parsed.get("sources_text", ""), known, bare_words=True) if k not in keys]
    if not keys:
        problems.append("the header has no 'Sources:' keys, so its tier can't be confirmed")
    for key in rp.mentioned_keys(parsed.get("header", ""), known):  # anywhere else in the header (HB-117)
        if key not in keys:
            keys.append(key)
            problems.append(f"the header names `{key}`, which its Sources line doesn't list")
    for line, columns in parsed.get("figures_tables", []):  # HB-116
        if "source" not in columns:
            problems.append(f"the Figures table at line {line} has no 'Source' column, "
                            "so the keys its figures come from can't be confirmed")
    for row in parsed["figures"]:
        # a Figures row's Source is a key the report read too (HB-104), and so is a known
        # key in any other cell, such as a Check that runs load-source.py <key> (HB-116)
        cited = rp.figure_keys(row) + rp.mentioned_keys(" | ".join(row.get("cells", [])), known)
        for key in cited:
            if key not in keys:
                keys.append(key)
                problems.append(f"the Figures table cites `{key}`, which the header's Sources line doesn't list")
    source_tiers = []
    for key in keys:
        t = (meta.get(key) or {}).get("tier")
        if t is None:
            problems.append(f"source `{key}` has no tier in docs/SOURCES.md")
        elif t == "private":
            problems.append(f"source `{key}` is private")
        if t:
            source_tiers.append(t)
    strictest = cc.strictest_tier(source_tiers)
    if tier in cc.TIERS and strictest and cc.TIERS.index(tier) > cc.TIERS.index(strictest):
        problems.append(f"the header says {tier}, but its sources are {strictest}")
    return problems


def config_problems(parsed, config_path):
    """A reason to fail when the report's `Config:` isn't the config in force (HB-114)."""
    named = parsed.get("config")
    if not named:
        return ["the header has no 'Config:', so the leak check can't be matched to the report's config"]
    if not rp.config_matches(named, config_path):
        return [f"the report was built with config '{named}', but this check uses {cc.shown(config_path)}; "
                f"run it with --config {rp.config_file(named).as_posix()}"]
    return []


def leak_check(report, config, config_path):
    """(ok, output) from running the checks.leak source on the report."""
    src = ls.resolve("checks.leak", config)
    if src.get("kind") != "command" or not src.get("run"):
        what = "missing from the config" if src.get("missing") else f"kind {src.get('kind')!r}"
        return False, f"checks.leak is {what}; the share step needs a leak check command"
    env = {**os.environ, "HELM_CONFIG": str(config_path), "PYTHONIOENCODING": "utf-8"}
    try:
        r = ls.run_command(str(src["run"]), [str(Path(report).resolve())], env=env)
    except ls.SourceError as e:
        return False, str(e)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report", help="the report (Markdown) to share")
    ap.add_argument("--share", required=True, choices=AUDIENCES, help="who it would go to")
    ap.add_argument("--config", help="config that says where checks.leak and people.names live")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    report = Path(args.report)
    if not report.is_file():
        print(f"share-check: no such report: {report}")
        return 1
    config_path, _ = cc.choose_config(args.config)
    config_path = Path(config_path).resolve()
    try:
        config = ls.load_config(str(config_path))
    except ls.SourceError as e:
        print(f"share-check: {e}")
        return 1
    try:
        parsed = rp.read_report(report)
    except rp.ReportError as e:
        print(f"share-check: {e}")
        print("NOT SAFE to share")
        return 1
    problems = tier_problems(parsed, cc.load_source_meta())
    problems += config_problems(parsed, config_path)
    ok, leak_out = leak_check(report, config, config_path)
    print(f"share-check: {report} --share {args.share}")
    print(f"  tier: {parsed['tier'] or 'none'}; sources: {', '.join(parsed['sources']) or 'none'}")
    for p in problems:
        print(f"  FAIL  {p}")
    if not ok:
        print("  FAIL  leak check:")
    for line in leak_out.splitlines():
        print(f"        {line}")
    failed = bool(problems) or not ok
    print("NOT SAFE to share" if failed else f"safe to share with the {args.share}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
