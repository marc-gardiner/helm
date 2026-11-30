#!/usr/bin/env python3
"""Check a world-model ownership snapshot against its fixed schema and its one rule.

    python scripts/check-snapshot.py <world-model.json>

The snapshot (plans/todo-list-features.md, Formats C) is what other skills read
instead of rebuilding ownership themselves, so its shape is checked here:

  as_of, sources[{id, path, as_of}], teams[{id, name, alias, type, lead_id}],
  people[{id, team, role}], repos[{id, product, owner_team, archived}],
  workstreams[{id, name, owner_team, sme_ids[]}],
  units[{id, kind, repo, path, workstream, owner_team, claims[{source, owner_team}], answer?}],
  conflicts[{unit, claims[], ask}]

The rule: a unit's owner_team is set only when every claim agrees (and then it is
that team), or when an answer is recorded on the unit as
`answer: {owner_team, source, date}` (and then it is the answer's team). Otherwise
owner_team is null and the unit is listed in conflicts. Every owner_team that is
set, and every person's team, must be one of the snapshot's teams.

Exit code 0 when the snapshot is valid, 1 with every problem listed otherwise.
Read-only. Standard library only.
"""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

TEAM_TYPES = {"stream-aligned", "platform", "enabling", "complicated-subsystem"}
UNIT_KINDS = {"repo", "path", "system"}
# list name -> {field: type}; "str?" may be empty, "str|null" may be null
SHAPES = {
    "sources": {"id": "str", "path": "str?", "as_of": "date"},
    "teams": {"id": "str", "name": "str", "alias": "str?", "type": "str", "lead_id": "str?"},
    "people": {"id": "str", "team": "str", "role": "str?"},
    "repos": {"id": "str", "product": "str?", "owner_team": "str|null", "archived": "bool"},
    "workstreams": {"id": "str", "name": "str", "owner_team": "str|null", "sme_ids": "list"},
    "units": {"id": "str", "kind": "str", "repo": "str?", "path": "str?", "workstream": "str?",
              "owner_team": "str|null", "claims": "list"},
    "conflicts": {"unit": "str", "claims": "list", "ask": "str"},
}


def is_date(v):
    try:
        return isinstance(v, str) and len(v) == 10 and dt.date.fromisoformat(v) is not None
    except ValueError:
        return False


def type_ok(value, want):
    if want == "str":
        return isinstance(value, str) and value.strip() != ""
    if want == "str?":
        return isinstance(value, str)
    if want == "str|null":
        return value is None or (isinstance(value, str) and value.strip() != "")
    if want == "bool":
        return isinstance(value, bool)
    if want == "list":
        return isinstance(value, list)
    if want == "date":
        return is_date(value)
    raise ValueError(want)


def _in(value, group):
    """`value in group`, False for a value that can't be a member (a list or object
    where a name should be: the shape check has already listed it, HB-115)."""
    try:
        return value in group
    except TypeError:
        return False


def _names(items, field):
    """The string values of `field` across the objects in `items`."""
    return {x.get(field) for x in items if isinstance(x, dict) and isinstance(x.get(field), str)}


def check(snap):
    """Every problem with a snapshot, as a list of strings (empty when it is valid)."""
    errors = []
    if not isinstance(snap, dict):
        return ["the snapshot is not a JSON object"]
    if not is_date(snap.get("as_of")):
        errors.append("as_of is missing or not an ISO date (YYYY-MM-DD)")
    for name, fields in SHAPES.items():
        items = snap.get(name)
        if not isinstance(items, list):
            errors.append(f"'{name}' is missing or not a list")
            snap[name] = []
            continue
        ids = set()
        for i, item in enumerate(items):
            where = f"{name}[{i}]"
            if not isinstance(item, dict):
                errors.append(f"{where} is not an object")
                continue
            for field, want in fields.items():
                if field not in item:
                    errors.append(f"{where} has no '{field}'")
                elif not type_ok(item[field], want):
                    errors.append(f"{where}.{field} should be {want}: {item[field]!r}")
            key = item.get("id", item.get("unit"))
            if name != "conflicts" and _in(key, ids):
                errors.append(f"{where}: duplicate id {key!r}")
            if isinstance(key, str):
                ids.add(key)
    teams = _names(snap["teams"], "id")
    people = _names(snap["people"], "id")
    for i, t in enumerate(x for x in snap["teams"] if isinstance(x, dict)):
        if not _in(t.get("type"), TEAM_TYPES):
            errors.append(f"teams[{i}] ({t.get('id')}): type {t.get('type')!r} is not one of {', '.join(sorted(TEAM_TYPES))}")
        if t.get("lead_id") and not _in(t["lead_id"], people):
            errors.append(f"teams[{i}] ({t.get('id')}): lead_id {t['lead_id']!r} is not in people")
    for i, p in enumerate(x for x in snap["people"] if isinstance(x, dict)):
        if not _in(p.get("team"), teams):
            errors.append(f"people[{i}] ({p.get('id')}): team {p.get('team')!r} is not in teams")
    for name in ("repos", "workstreams"):
        for i, r in enumerate(x for x in snap[name] if isinstance(x, dict)):
            if r.get("owner_team") is not None and not _in(r.get("owner_team"), teams):
                errors.append(f"{name}[{i}] ({r.get('id')}): owner_team {r.get('owner_team')!r} is not in teams")
    in_conflict = _names(snap["conflicts"], "unit")
    unit_ids = set()
    for i, u in enumerate(snap["units"]):
        if not isinstance(u, dict):
            continue
        where = f"units[{i}] ({u.get('id')})"
        if isinstance(u.get("id"), str):
            unit_ids.add(u.get("id"))
        if not _in(u.get("kind"), UNIT_KINDS):
            errors.append(f"{where}: kind {u.get('kind')!r} is not one of {', '.join(sorted(UNIT_KINDS))}")
        claims = u.get("claims") if isinstance(u.get("claims"), list) else []
        claimed = set()
        for j, c in enumerate(claims):
            if not isinstance(c, dict) or not type_ok(c.get("source"), "str") or not type_ok(c.get("owner_team"), "str"):
                errors.append(f"{where}: claims[{j}] needs a non-empty 'source' and 'owner_team'")
                continue
            claimed.add(c["owner_team"])
        owner, answer = u.get("owner_team"), u.get("answer")
        if answer is not None:
            if not (isinstance(answer, dict) and type_ok(answer.get("owner_team"), "str")
                    and type_ok(answer.get("source"), "str") and is_date(answer.get("date"))):
                errors.append(f"{where}: answer must be {{owner_team, source, date}} with an ISO date")
                answer = None
        if owner is not None and not _in(owner, teams):
            errors.append(f"{where}: owner_team {owner!r} is not in teams")
        if answer is not None:
            if owner != answer["owner_team"]:
                errors.append(f"{where}: an answer says {answer['owner_team']!r}, but owner_team is {owner!r}")
            if _in(u.get("id"), in_conflict):
                errors.append(f"{where}: answered, but still listed in conflicts")
        elif len(claimed) > 1:
            if owner is not None:
                errors.append(f"{where}: claims disagree ({', '.join(sorted(claimed))}), so owner_team must be null, not {owner!r}")
            if not _in(u.get("id"), in_conflict):
                errors.append(f"{where}: claims disagree ({', '.join(sorted(claimed))}), but the unit is not in conflicts")
        elif len(claimed) == 1:
            agreed = next(iter(claimed))
            if owner != agreed:
                errors.append(f"{where}: every claim says {agreed!r}, so owner_team must be {agreed!r}, not {owner!r}")
            if _in(u.get("id"), in_conflict):
                errors.append(f"{where}: every claim agrees, but the unit is listed in conflicts")
        elif owner is not None:
            errors.append(f"{where}: no claims and no answer, so owner_team must be null, not {owner!r}")
    for i, c in enumerate(x for x in snap["conflicts"] if isinstance(x, dict)):
        if not _in(c.get("unit"), unit_ids):
            errors.append(f"conflicts[{i}]: unit {c.get('unit')!r} is not in units")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("snapshot", help="the world-model snapshot (JSON)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        snap = json.loads(Path(args.snapshot).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        print(f"check-snapshot: can't read {args.snapshot}: {e}")
        return 1
    errors = check(snap)
    print(f"check-snapshot: {args.snapshot}")
    for e in errors:
        print(f"  ERROR {e}")
    units = len(snap.get("units") or []) if isinstance(snap, dict) else 0
    conflicts = len(snap.get("conflicts") or []) if isinstance(snap, dict) else 0
    print(f"{len(errors)} error(s); {units} unit(s), {conflicts} conflict(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
