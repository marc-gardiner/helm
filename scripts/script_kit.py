"""Shared plumbing for the g4 report scripts (imported, not run).

world-model.py, org-move.py, repo-standards.py, sonar-baseline.py and ci-usage.py
all do the same four things: pick the config (--config, else HELM_CONFIG, local,
example), read source keys through load-source.py (so renames and drops apply),
work out "today" and the output_dir, and answer `--fact <id>` with one value.
Standard library only. Read-only: nothing here writes anything.
"""

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as _ft  # noqa: E402

_spec = importlib.util.spec_from_file_location("load_source_kit", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)


def load_script(name):
    """Import scripts/<name>.py (hyphenated names) as a module."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_kit", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def config(path=None):
    """The config dict, chosen the way check-config.py chooses it."""
    return ls.load_config(path)


def config_label(path=None):
    """example / local / the HELM_CONFIG path, as the report header writes it."""
    p, label = ls.cc.choose_config(path)
    return label if label in ("example", "local") else ls.cc.shown(p)


def today(cfg):
    t = cfg.get("today")
    if isinstance(t, dt.datetime):  # a datetime is a date too; keep only the day
        return t.date()
    if isinstance(t, dt.date):  # an unquoted TOML date (2026-09-01) comes through as a date
        return t
    return dt.date.fromisoformat(t) if isinstance(t, str) else dt.date.today()


def output_dir(cfg):
    out = cfg.get("output_dir") or ".untracked/"
    return ls.cc.resolve_path(out)


def load(key, cfg, missing=None):
    """A key's data through the loader. {} when the key is `none` or missing, or when the
    loader gave a placeholder (a `docs` source, non-JSON file or command, `mcp`) because the
    script can't compute from it. Pass a list as `missing` and the key is appended to it in
    that case, so the script can report "no data for <key>" instead of computing from {}."""
    data = ls.load(key, cfg)
    if _ft.no_data(data):
        if missing is not None:
            missing.append(key)
        return {}
    return data


def no_data_text(keys):
    """'no data for <key>' (several keys joined with '; ')."""
    return "; ".join(_ft.no_data_text(k) for k in keys)


def is_none(key, cfg):
    return ls.resolve(key, cfg).get("kind") == "none"


def setup_streams():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def cell(value):
    """A fact value as the Figures table writes it: lists joined with ', ', floats trimmed."""
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value) if value else "none"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:.2f}".rstrip("0").rstrip(".") if value != int(value) else str(int(value))
    if value is None:
        return "none"
    return str(value)


def print_fact(facts, fact_id):
    """Print one fact's value (`list`: every fact id and value); exit 1 when there is no such fact."""
    if fact_id == "list":
        for k in sorted(facts):
            print(f"{k}\t{cell(facts[k])}")
        return 0
    if fact_id not in facts:
        print(f"no fact {fact_id!r}; known: {', '.join(sorted(facts))}", file=sys.stderr)
        return 1
    print(cell(facts[fact_id]))
    return 0


def print_json(data):
    """Print a --json result, with `sources_read` and `tier` added (read_log.stamp)."""
    print(json.dumps(ls.read_log.stamp(data), indent=2, ensure_ascii=False))


def table(rows, headers):
    """A plain-text table for the human output."""
    rows = [[cell(c) for c in r] for r in rows]
    widths = [max(len(str(h)), *(len(r[i]) for r in rows)) if rows else len(str(h)) for i, h in enumerate(headers)]
    line = "  ".join(str(h).ljust(w) for h, w in zip(headers, widths))
    out = [line, "  ".join("-" * w for w in widths)]
    out += ["  ".join(c.ljust(w) for c, w in zip(r, widths)) for r in rows]
    return "\n".join(out)
