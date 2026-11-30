"""Shared command line for Helm's figure scripts (imported, not run).

A figure script computes a report's numbers from source keys and prints them three
ways, so a report's Figures table can cite it in the `Check` column:

    python scripts/<name>.py [--config PATH]            human table, then the facts
    python scripts/<name>.py --json                     every result as JSON
    python scripts/<name>.py --fact <fact-id>           one value, nothing else

Keys are read through scripts/load-source.py (its renames and drops apply). The
config is --config, else HELM_CONFIG, else helm.config.local.toml, else the example.
A key set to `none` (or missing), or one the script can't read as JSON (a `docs`
source, a Markdown file, an `mcp` source), is not an error: the script reports "no
data for <key>" for the facts that depend on it. Never zero. Read-only. Standard library only.
"""

import argparse
import datetime as dt
import importlib.util
import json
from decimal import Decimal
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

SourceError = ls.SourceError


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source. The
    script can't compute from these; the skill reads them itself."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def no_data(data):
    """True when a loaded key is `none` (or missing from the config), or is a loader
    placeholder the script can't read (see is_placeholder). Either way the script reports
    "no data for <key>" rather than treating the key as an empty list."""
    return isinstance(data, dict) and (data.get("none") is True or is_placeholder(data))


def no_data_text(key):
    return f"no data for {key}"


def load(key, cfg):
    """The data for `key` as load-source.py gives it."""
    return ls.load(key, cfg)


def today(cfg):
    """The config's `today` as a plain date, or the real date. A TOML date-time (`today = 2026-09-01T09:00:00`,
    which check-config accepts) means its day, as in script_kit.today; a string is read by its first ten characters."""
    t = cfg.get("today")
    if isinstance(t, dt.datetime):
        return t.date()
    if isinstance(t, dt.date):
        return t
    if t:
        return dt.date.fromisoformat(str(t)[:10])
    return dt.date.today()


def as_date(text):
    return dt.date.fromisoformat(str(text)[:10])


def keys_list(items):
    """A list of ids as one Figures-table cell ("none" when empty)."""
    items = list(items)
    return ", ".join(items) if items else "none"


def pct(part, whole):
    """A whole-number percentage, halves rounded up (62.5 -> 63), or None when the whole is 0."""
    if not whole:
        return None
    return int(Decimal(100 * part) / Decimal(whole) + Decimal("0.5")) if part >= 0 else -pct(-part, whole)


def run(description, compute, render, argv=None, add_args=None):
    """Parse the common flags, run `compute(cfg, args)` -> {"facts": {...}, ...}, print.

    `render(result)` prints the human table. Exit 0 on success, 1 when a source
    can't be read or --fact names an unknown fact. A result may carry
    `no_data_prefix` ({"okr.": "no data for okrs"}): an unlisted id with that prefix
    prints the text, exit 0.
    """
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", metavar="ID", help="print one fact's value only")
    if add_args:
        add_args(ap)
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    prog = Path(sys.argv[0]).stem
    try:
        cfg = ls.load_config(args.config)
        result = compute(cfg, args)
    except (SourceError, ValueError, KeyError, TypeError) as e:
        print(f"{prog}: {e}", file=sys.stderr)
        return 1
    facts = result["facts"]
    if args.fact:
        # A key with no data: a per-item id (okr.<KR>.score) the facts dict can't list still
        # answers "no data for <key>" when it has the prefix the script names.
        prefix = next((p for p in result.get("no_data_prefix") or {} if args.fact.startswith(p)), None)
        if args.fact not in facts and prefix is not None:
            print(result["no_data_prefix"][prefix])
            return 0
        if args.fact not in facts:
            print(f"{prog}: unknown fact '{args.fact}'. Known: {', '.join(facts)}", file=sys.stderr)
            return 1
        print(ls.bare(facts[args.fact]))
        return 0
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        return 0
    render(result)
    print()
    print("Facts (use with --fact):")
    width = max((len(k) for k in facts), default=0)
    for k, v in facts.items():
        print(f"  {k:<{width}}  {ls.bare(v)}")
    return 0
