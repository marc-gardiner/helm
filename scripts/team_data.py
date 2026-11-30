"""Shared helpers for the people and capacity scripts (imported, not run).

capacity-hours.py, bus-factor.py and paydown-check.py read the same things: the
config in force, keys through load-source.py (so `fields` renames and `Drop
fields` apply), the roster of engineers and leads, weekday counts, and who owns
a unit (the world-model snapshot in <output_dir> when there is one, else
org.ownership-claims). They print the same way too: a human table by default,
`--json` for everything, `--fact <id>` for one value (a Figures-table Check).

Read-only. Standard library only.
"""

import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

LEVEL_RANK = {"E2": 2, "E3": 3, "E4": 4, "E5": 5}
RISK_RANK = {"low": 0, "medium": 1, "high": 2}


# -- config and keys -------------------------------------------------------

def open_config(cli_path=None):
    """(config dict, label) for the config in force: --config, HELM_CONFIG, local, example."""
    path, how = ls.cc.choose_config(cli_path)
    cfg = ls.load_config(str(path))
    label = {"example": "example", "local": "local"}.get(how, ls.cc.shown(path))
    return cfg, label


def today(cfg):
    t = cfg.get("today")
    return dt.date.fromisoformat(str(t)) if t else dt.date.today()


def load(key, cfg):
    """The key's data through the loader, or None when it is `none`, missing, or not JSON (a docs
    source, a non-JSON file or command, an mcp source)."""
    data = ls.load(key, cfg)
    if not isinstance(data, dict) or data.get("none"):
        return None
    if is_placeholder(data):
        return None  # not JSON (a docs source, non-JSON command output, mcp): no data, not empty (HB-210)
    return data


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source (the
    same test as fact_tool.is_placeholder)."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def output_dir(cfg):
    return ls.cc.resolve_path(cfg.get("output_dir", ".untracked/"))


# -- people ----------------------------------------------------------------

def roster(cfg):
    """person id -> {team, level, flight_risk, lead, tenure} for every engineer and squad lead.

    Engineers come from career.engineers (through the loader, so `performance` is
    dropped); leads from org. A lead's flight risk is the first word of their
    career.lead-levels retention_risk; career.retention-signals raises either.
    """
    out = {}
    eng = load("career.engineers", cfg) or {}
    for e in eng.get("engineers", []):
        out[e["id"]] = {"team": e.get("squad"), "level": e.get("level"), "lead": False,
                        "flight_risk": (e.get("flight_risk") or "low").lower(),
                        "tenure": e.get("tenure_years") or 0}
    org = load("org", cfg) or {}
    for s in org.get("squads", []):
        lid = s.get("lead")
        if lid:
            out[lid] = {**out.get(lid, {"level": None, "flight_risk": "low", "tenure": 0}),
                        "team": s["id"], "lead": True}
    levels = (load("career.lead-levels", cfg) or {}).get("leads", {})
    for lid, rec in levels.items():
        if lid in out:
            word = str(rec.get("retention_risk", "low")).split()[0].lower()
            out[lid]["flight_risk"] = word if word in RISK_RANK else "low"
    return out


def retention(cfg):
    """person id -> flight risk from career.retention-signals, or None when there is no data."""
    data = load("career.retention-signals", cfg)
    if data is None:
        return None
    return {w["person"]: str(w.get("flight_risk", "low")).lower() for w in data.get("watch_list", [])}


def flight_risk(pid, people, signals):
    """The higher of the roster's and the retention watch list's flight risk."""
    a = (people.get(pid) or {}).get("flight_risk", "low")
    b = (signals or {}).get(pid, "low")
    return a if RISK_RANK.get(a, 0) >= RISK_RANK.get(b, 0) else b


# -- dates -----------------------------------------------------------------

def d(text):
    return dt.date.fromisoformat(str(text)[:10])


def weekdays(start, end):
    """Every Monday-Friday date from start to end, both inclusive."""
    out, day = [], start
    while day <= end:
        if day.weekday() < 5:
            out.append(day)
        day += dt.timedelta(days=1)
    return out


def overlap_weekdays(a_start, a_end, b_start, b_end):
    lo, hi = max(a_start, b_start), min(a_end, b_end)
    return weekdays(lo, hi) if lo <= hi else []


# -- ownership -------------------------------------------------------------

SNAPSHOT_NAME = re.compile(r"^world-model-(\d{4}-\d{2}-\d{2})\.json$")  # what world-model.py --write names it
UNIT_KIND_ORDER = ("system", "repo", "path")  # a bare id that is both a system and a repo means the system
_check_snapshot = None


def snapshot_errors(data):
    """check-snapshot.py's problems with a snapshot (empty when it is valid)."""
    global _check_snapshot
    if _check_snapshot is None:
        spec = importlib.util.spec_from_file_location("check_snapshot", REPO / "scripts" / "check-snapshot.py")
        _check_snapshot = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_check_snapshot)
    return _check_snapshot.check(json.loads(json.dumps(data)))  # check() may fill in missing lists: use a copy


def find_snapshot(cfg, skipped=None):
    """(path, data) for the newest valid world-model snapshot in <output_dir> itself, or None.

    Only files directly in <output_dir> named `world-model-<YYYY-MM-DD>.json` (the name
    world-model.py writes) count, never one in a subfolder (an archive or a scratch copy;
    HB-219). Newest date first; a file that can't be read or that check-snapshot.py rejects is
    passed over for the next one, and named in `skipped` (a list) when one is given."""
    folder = output_dir(cfg)
    if not folder.is_dir():
        return None
    found = sorted((m.group(1), p) for p in folder.glob("world-model-*.json")
                   if p.is_file() and (m := SNAPSHOT_NAME.match(p.name)))
    for _date, p in reversed(found):
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            why = f"can't read it ({e})"
        else:
            errors = snapshot_errors(data)
            if not errors:
                return p, data
            more = f"; {len(errors) - 1} more" if len(errors) > 1 else ""
            why = f"fails check-snapshot ({errors[0]}{more})"
        if skipped is not None:
            skipped.append(f"snapshot {ls.cc.shown(p)} not used: {why}")
    return None


def bare_id(unit):
    """A snapshot unit's id without its `<kind>:` prefix: world-model.py writes `system:x`,
    `repo:x`, `path:x/y/`; other scripts and the claims name the unit `x` (HB-218)."""
    uid, kind = str(unit.get("id") or ""), unit.get("kind")
    return uid[len(kind) + 1:] if kind and uid.startswith(f"{kind}:") else uid


def snapshot_unit(snap, ref):
    """The snapshot unit that `ref` names: by full id (`system:x`) or bare id (`x`); when a bare id
    is both a system and a repo, the system. None when no unit matches."""
    units = [u for u in (snap or {}).get("units") or [] if isinstance(u, dict)]
    for u in units:
        if u.get("id") == ref:
            return u
    matches = [u for u in units if bare_id(u) == ref]
    rank = {k: i for i, k in enumerate(UNIT_KIND_ORDER)}
    return min(matches, key=lambda u: rank.get(u.get("kind"), len(rank)), default=None)


class Ownership:
    """Who owns a unit: from the snapshot when one exists, else from org.ownership-claims."""

    def __init__(self, cfg):
        self.skipped = []
        snap = find_snapshot(cfg, self.skipped)
        self.snapshot = ls.cc.shown(snap[0]) if snap else None
        self.units = {}
        self._snap = snap[1] if snap else None
        if snap:
            for u in snap[1].get("units", []):
                claims = [c.get("owner_team") for c in u.get("claims", [])]
                self.units[u.get("id")] = (u.get("owner_team"), claims)
            self.basis = "snapshot"
            return
        data = load("org.ownership-claims", cfg)
        self.basis = "claims" if data is not None else "none"
        for c in (data or {}).get("claims", []):
            if c.get("unit_kind") == "person":
                continue
            self.units.setdefault(c["unit_id"], [None, []])[1].append(c.get("owner_team"))
        for uid, (_, claims) in self.units.items():
            named = {t for t in claims if t}
            self.units[uid] = (named.pop() if len(named) == 1 else None, claims)

    def owner(self, unit_id):
        """(owner_team or None, status): status is agreed / conflict / no-owner / unclaimed / no-data."""
        if self.basis == "none":
            return None, "no-data"
        if self._snap is not None:  # match `x` to the snapshot's `system:x` / `repo:x` (HB-218)
            u = snapshot_unit(self._snap, unit_id)
            unit_id = u.get("id") if u else None
        if unit_id not in self.units:
            return None, "unclaimed"
        team, claims = self.units[unit_id]
        if team:
            return team, "agreed"
        named = sorted({t for t in claims if t})
        return None, ("conflict (" + " vs ".join(named) + ")") if len(named) > 1 else "no-owner"


# -- output ----------------------------------------------------------------

def num(v):
    """A number as a Figures cell: integers without a decimal point, others to 1 decimal."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return v
    r = round(float(v), 1)
    return int(r) if r == int(r) else r


def cell(v):
    v = num(v)
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return "" if v is None else str(v)


def reconfigure():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def finish(args, facts, result, table):
    """--fact prints one value; --json prints everything; else the human table."""
    if args.fact:
        if args.fact not in facts:
            print(f"unknown fact id: {args.fact}", file=sys.stderr)
            return 1
        print(cell(facts[args.fact]))
        return 0
    if args.json:
        out = ls.read_log.stamp({**result, "facts": {k: num(v) for k, v in facts.items()}})
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    print(table())
    return 0


def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)
