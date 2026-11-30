"""Which source keys this run read, and the sharing tier that gives its output (imported, not run).

load-source.py's load() notes every key it returns data for (anything but `none` or a
missing key, placeholders included: a script may read a `docs` key's files itself). A
script that reads a key's files another way calls note() itself. Before a figure script
prints `--json`, stamp() adds two fields:

    sources_read   the keys read, in the order first read
    tier           the strictest Tier: (private > internal > shareable) of those keys in
                   docs/SOURCES.md (CLAUDE.md rule 7); null when no key was read. A key
                   whose tier docs/SOURCES.md doesn't give counts as private.

A script that already works out its own `sources_read` / `tier` (ops-dates.py with
--max-tier, leads-note-inputs.py, security-findings.py) keeps its own values.
Standard library only. Read-only.
"""

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TIERS = ("private", "internal", "shareable")  # strictest first, as check-config.py has them

_read = []


def note(key):
    """Record that `key` was read (once)."""
    if key not in _read:
        _read.append(key)


def keys():
    """The keys read so far, in the order first read."""
    return list(_read)


def reset():
    _read.clear()


_meta = None


def _source_meta():
    global _meta
    if _meta is None:
        spec = importlib.util.spec_from_file_location("check_config_read_log", REPO / "scripts" / "check-config.py")
        cc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cc)
        _meta = cc.load_source_meta()
    return _meta


def tier_of(read):
    """The strictest tier of some keys; null for none; private for a key with no known tier."""
    if not read:
        return None
    meta = _source_meta()
    found = {(meta.get(k) or {}).get("tier") or "private" for k in read}
    return next(t for t in TIERS if t in found)


def stamp(result):
    """`result` with `sources_read` and `tier` filled in (a script's own values win). Returns it."""
    if not isinstance(result, dict):
        return result
    read = result.get("sources_read")
    if read is None:
        read = keys()
        result["sources_read"] = read
    if "tier" not in result or result["tier"] is None and read:
        result["tier"] = tier_of(read)
    return result
