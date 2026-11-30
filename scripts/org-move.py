#!/usr/bin/env python3
"""The autonomy and capacity effect of moving one unit (system, repo or path) to another team.

    python scripts/org-move.py [--config PATH]                       # the current shape, per team
    python scripts/org-move.py --unit system:payment-intents-api --to platform
    python scripts/org-move.py --unit system:payment-intents-api --to platform --people devi-menon
    python scripts/org-move.py --unit path:mobile-app/sdk/analytics/ --to growth --from mobile
    python scripts/org-move.py ... --json | --fact growth.waits-on.after

Ownership comes from the world-model snapshot: the latest world-model-*.json in
<output_dir> (or --snapshot PATH); with none there, the snapshot is rebuilt in
memory with scripts/world-model.py. A unit whose owner is in dispute needs
--from (or an answer recorded in the snapshot) - the move can't be costed from a
guess. Before the move the unit (the system in the service map, the repo's or path's
modules in code.activity, and its snapshot unit) counts as the current owner's: the
snapshot's owner, else --from. A bare id (payment-intents-api) is tried as system, repo,
then path.

Per team, before and after (each number is a count from the sources):
  waits-on        other teams whose services it consumes (architecture.service-map)
  dependencies    services it consumes from other teams
  serves          (consumer team, service) pairs it serves for other teams
  high-friction-in / -out   recorded friction: high edges into / out of the team; a
                  move re-points the edges on the moved service, it doesn't change their level
  co-change-out   commits shared with modules another team owns (code.activity co_change)
  units           units the snapshot gives it
  engineers, net-sprints   planning.capacity, adjusted by --people at the losing team's average
  cost            monthly people cost (org), moved at the losing team's average per head
And for the moved system: holders (knowledge.ownership primary / secondary) in the
receiving team after the move, and the department's platform-shaped services
held by non-platform teams (misplaced).

A snapshot read from a file must pass scripts/check-snapshot.py; one that fails stops the
run (exit 1, naming the file and the first error). A key with no data (`none`, missing, or
not readable as JSON) is never read as 0: every fact counted from it reads "no data for
<key>" (net-sprints: planning.capacity; waits-on, dependencies, serves, high-friction-*,
misplaced, cross-team-waits: architecture.service-map; co-change-out: code.activity;
holders.*: knowledge.ownership). With no data for `org` there are no teams: every
per-team fact (`<team>.<metric>.before|after|change`), `misplaced.*` and `cross-team-waits.*` reads "no data for
org", the human output says so, and a move stops with "no data for org" (exit 1).
Read-only. Standard library only.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_kit as kit  # noqa: E402

METRICS = ("waits-on", "dependencies", "serves", "high-friction-in", "high-friction-out", "co-change-out", "units",
           "engineers", "net-sprints", "headcount", "cost")
# the key each metric is counted from: with that key's data missing the metric reads "no data for <key>"
DEPENDS = {"waits-on": "architecture.service-map", "dependencies": "architecture.service-map",
           "serves": "architecture.service-map", "high-friction-in": "architecture.service-map",
           "high-friction-out": "architecture.service-map", "co-change-out": "code.activity",
           "net-sprints": "planning.capacity", "misplaced": "architecture.service-map",
           "cross-team-waits": "architecture.service-map", "holders": "knowledge.ownership"}


class MoveError(Exception):
    pass


def read_snapshot(path):
    """A snapshot file, only if check-snapshot passes it: other skills must not read a bad one."""
    import json
    shown = kit.ls.cc.shown(Path(path))
    snap = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    errors = kit.load_script("check-snapshot").check(snap)
    if errors:
        more = f" (and {len(errors) - 1} more)" if len(errors) > 1 else ""
        raise MoveError(f"{shown} fails check-snapshot: {errors[0]}{more}; re-run "
                        "`python scripts/world-model.py --write` (record an answer instead of setting "
                        "owner_team by hand), or pass --snapshot with a good one")
    return snap, shown


def load_snapshot(cfg, path=None):
    if path:
        return read_snapshot(path)
    out = kit.output_dir(cfg)
    files = sorted(out.glob("world-model-*.json")) if out.is_dir() else []
    if files:
        return read_snapshot(files[-1])
    wm = kit.load_script("world-model")
    return wm.build(cfg), "rebuilt by scripts/world-model.py (no snapshot in output_dir)"


def find_unit(snap, ref):
    ids = {u["id"]: u for u in snap.get("units") or []}
    if ref in ids:
        return ids[ref]
    for kind in ("system", "repo", "path"):
        if f"{kind}:{ref}" in ids:
            return ids[f"{kind}:{ref}"]
    raise MoveError(f"no unit {ref!r} in the snapshot")


def team_state(org, smap, capacity, activity, snap, owner_of_service, module_owner, people_moves):
    squads = {s["id"]: s for s in org.get("squads") or []}
    teams = list(squads)
    services = smap.get("services") or []
    state = {t: {} for t in teams}
    for t in teams:
        waits = set()
        deps = 0
        serves = 0
        for s in services:
            owner = owner_of_service.get(s["id"])
            cons = s.get("consumers") or []
            if t in cons and owner in squads and owner != t:
                waits.add(owner)
                deps += 1
            if owner == t:
                serves += sum(1 for c in cons if c != t)
        state[t]["waits-on"] = sorted(waits)
        state[t]["dependencies"] = deps
        state[t]["serves"] = serves
    for t in teams:
        state[t]["high-friction-in"] = 0
        state[t]["high-friction-out"] = 0
    for e in smap.get("cross_team_edges") or []:
        if e.get("friction") != "high":
            continue
        to = owner_of_service.get(e.get("via"), e.get("to"))
        frm = e.get("from")
        if to == frm:
            continue  # the move made it an internal edge
        if to in state:
            state[to]["high-friction-in"] += 1
        if frm in state:
            state[frm]["high-friction-out"] += 1
    pairs = {}
    for m in activity.get("modules") or []:
        a = f"{m['repo']}/{m['path']}"
        for c in m.get("co_change") or []:
            pairs[frozenset((a, c["path"]))] = c["count"]
    for t in teams:
        state[t]["co-change-out"] = 0
    for pair, n in pairs.items():
        a, b = tuple(pair) if len(pair) == 2 else (next(iter(pair)),) * 2
        ta, tb = module_owner.get(a), module_owner.get(b)
        if ta and tb and ta != tb:
            for t in (ta, tb):
                if t in state:
                    state[t]["co-change-out"] += n
    for t in teams:
        state[t]["units"] = sum(1 for u in snap.get("units") or [] if u.get("owner_team") == t)
    cap = capacity.get("squads") or {}
    for t in teams:
        c = cap.get(t, {})
        state[t]["engineers"] = c.get("engineers", squads[t].get("engineers", 0))
        state[t]["net-sprints"] = c.get("net_feature_sprints", 0)
        state[t]["headcount"] = squads[t].get("headcount", 0)
        state[t]["cost"] = squads[t].get("monthly_people_cost_usd", 0)
    base = {t: dict(state[t]) for t in teams}
    for pid, frm, to, is_engineer in people_moves:
        per_sprints = base[frm]["net-sprints"] / base[frm]["engineers"] if base[frm]["engineers"] else 0
        per_cost = base[frm]["cost"] / base[frm]["headcount"] if base[frm]["headcount"] else 0
        if is_engineer:
            state[frm]["engineers"] -= 1
            state[to]["engineers"] += 1
            state[frm]["net-sprints"] -= per_sprints
            state[to]["net-sprints"] += per_sprints
        state[frm]["headcount"] -= 1
        state[to]["headcount"] += 1
        state[frm]["cost"] -= per_cost
        state[to]["cost"] += per_cost
    for t in teams:
        state[t]["net-sprints"] = round(state[t]["net-sprints"], 1)
        state[t]["cost"] = round(state[t]["cost"])
    return state


def misplaced(org, smap, owner_of_service):
    types = {s["id"]: s.get("type") for s in org.get("squads") or []}
    return sorted(s["id"] for s in smap.get("services") or []
                  if s.get("shape") == "platform-capability" and types.get(owner_of_service.get(s["id"])) != "platform"
                  and owner_of_service.get(s["id"]) in types)


def analyse(cfg, unit=None, to=None, frm=None, people=(), snapshot=None, modules=()):
    missing = []  # keys with no data: the metrics counted from them read "no data for <key>"
    org = kit.load("org", cfg, missing)
    smap = kit.load("architecture.service-map", cfg, missing)
    capacity = kit.load("planning.capacity", cfg, missing)
    activity = kit.load("code.activity", cfg, missing)
    knowledge = kit.load("knowledge.ownership", cfg, missing)
    engineers = kit.load("career.engineers", cfg, missing)
    snap, snap_from = load_snapshot(cfg, snapshot)
    squads = {s["id"]: s for s in org.get("squads") or []}
    roster = {e["id"]: e.get("squad") for e in engineers.get("engineers") or []}
    leads = {s.get("lead"): s["id"] for s in squads.values() if s.get("lead")}

    owner_before = {s["id"]: s.get("owning_squad") for s in smap.get("services") or []}
    sys_units = {u["id"].split(":", 1)[1]: u for u in snap.get("units") or [] if u["kind"] == "system"}
    for sid, u in sys_units.items():
        if sid in owner_before and u.get("owner_team"):
            owner_before[sid] = u["owner_team"]
    mod_before = {f"{m['repo']}/{m['path']}": m.get("owner_team") for m in activity.get("modules") or []}

    result = {"snapshot": snap_from, "as_of": snap.get("as_of"), "unit": None, "no_data": missing}
    if not unit:
        result["before"] = team_state(org, smap, capacity, activity, snap, owner_before, mod_before, [])
        result["misplaced_before"] = misplaced(org, smap, owner_before)
        return result
    if "org" in missing:
        raise MoveError("no data for org: there are no teams to move a unit between")
    if to not in squads:
        raise MoveError(f"--to {to!r} is not a team in org")
    u = find_unit(snap, unit)
    current = u.get("owner_team") or frm
    if not current:
        claims = ", ".join(f"{c['source']}: {c['owner_team']}" for c in u.get("claims") or []) or "no claims"
        raise MoveError(f"{u['id']} has no agreed owner ({claims}); record an answer in the world-model "
                        f"snapshot or pass --from")
    if frm and u.get("owner_team") and frm != u["owner_team"]:
        raise MoveError(f"--from {frm} but the snapshot says {u['id']} is owned by {u['owner_team']}")
    if current == to:
        raise MoveError(f"{u['id']} is already owned by {to}")

    # Before the move the unit is `current`'s (the snapshot's owner, else --from), whatever the
    # service map or code.activity happen to name: a disputed unit is never costed from a guess.
    name = u["id"].split(":", 1)[1]
    own_prefix = f"{name}/" if u["kind"] == "repo" else name if u["kind"] == "path" else None
    if u["kind"] == "system" and name in owner_before:
        owner_before[name] = current
    if own_prefix:
        for m in mod_before:
            if m.startswith(own_prefix):
                mod_before[m] = current
    snap_before = {"units": [dict(x, owner_team=current) if x["id"] == u["id"] else x
                             for x in snap.get("units") or []]}
    result["before"] = team_state(org, smap, capacity, activity, snap_before, owner_before, mod_before, [])
    result["misplaced_before"] = misplaced(org, smap, owner_before)

    owner_after = dict(owner_before)
    if u["kind"] == "system" and name in owner_after:
        owner_after[name] = to
    mod_after = dict(mod_before)
    prefixes = list(modules) + ([own_prefix] if own_prefix else [])
    moved_modules = sorted(m for m in mod_after if any(m.startswith(p) for p in prefixes))
    for m in moved_modules:
        mod_after[m] = to
    snap_after = {"units": [dict(x, owner_team=to) if x["id"] == u["id"] else x for x in snap.get("units") or []]}

    moves = []
    for pid in people:
        team = roster.get(pid) or leads.get(pid)
        if team is None:
            raise MoveError(f"--people {pid}: not on the roster (career.engineers or the org leads)")
        if team != current:
            raise MoveError(f"--people {pid}: in {team}, not in {current}")
        moves.append((pid, current, to, pid in roster))
    after = team_state(org, smap, capacity, activity, snap_after, owner_after, mod_after, moves)

    system = next((s for s in knowledge.get("systems") or [] if s["id"] == name), None)
    holders = None
    if system:
        def team_after(pid):
            if pid in people:
                return to
            return roster.get(pid) or leads.get(pid)
        holders = {
            "primary_in_new_team": sorted(p for p in system.get("primary") or [] if team_after(p) == to),
            "secondary_in_new_team": sorted(p for p in system.get("secondary") or [] if team_after(p) == to),
            "primary_left_behind": sorted(p for p in system.get("primary") or [] if team_after(p) != to),
        }
    result.update({
        "unit": u["id"], "from": current, "to": to, "people": list(people), "moved_modules": moved_modules,
        "after": after, "misplaced_after": misplaced(org, smap, owner_after), "holders": holders,
        "owner_disputed": not u.get("owner_team"),
        "unit_kind": u["kind"],
    })
    return result


def facts(r):
    f = {}
    for t, s in r["before"].items():
        for m in METRICS:
            v = s[m]
            f[f"{t}.{m}.before"] = len(v) if isinstance(v, list) else v
    f["misplaced.before"] = len(r["misplaced_before"])
    if r.get("unit"):
        for t, s in r["after"].items():
            for m in METRICS:
                v = s[m]
                f[f"{t}.{m}.after"] = len(v) if isinstance(v, list) else v
                b = f[f"{t}.{m}.before"]
                f[f"{t}.{m}.change"] = round((len(v) if isinstance(v, list) else v) - b, 1)
        f["misplaced.after"] = len(r["misplaced_after"])
        f["cross-team-waits.before"] = sum(len(s["waits-on"]) for s in r["before"].values())
        f["cross-team-waits.after"] = sum(len(s["waits-on"]) for s in r["after"].values())
        if r["holders"] is not None:
            f["holders.primary-in-new-team"] = len(r["holders"]["primary_in_new_team"])
            f["holders.secondary-in-new-team"] = len(r["holders"]["secondary_in_new_team"])
        f["modules-moved"] = len(r["moved_modules"])
    else:
        f["cross-team-waits.before"] = sum(len(s["waits-on"]) for s in r["before"].values())
    missing = r.get("no_data") or []
    if "knowledge.ownership" in missing and r.get("unit_kind") == "system":
        f["holders.primary-in-new-team"] = f["holders.secondary-in-new-team"] = None
    for k in f:
        parts = k.split(".")
        metric = parts[1] if len(parts) == 3 else parts[0]
        if DEPENDS.get(metric) in missing:
            f[k] = kit.no_data_text([DEPENDS[metric]])
    if "org" in missing:  # no teams: nothing counted over the team list is a count
        for k in f:
            if k.startswith(("misplaced.", "cross-team-waits.")):
                f[k] = kit.no_data_text(["org"])
    return f


def no_data_lines(r):
    missing = r.get("no_data") or []
    hit = [k for k in dict.fromkeys(DEPENDS.values()) if k in missing]
    lines = [kit.no_data_text([k]) + ": " + ", ".join(m for m, d in DEPENDS.items() if d == k) + " not counted"
             for k in hit]
    if "org" in missing:
        lines.insert(0, kit.no_data_text(["org"]) + ": the teams, misplaced and cross-team-waits are not counted")
    return lines


def human(r):
    out = [f"ownership from: {r['snapshot']}"]
    if not r.get("unit"):
        out.append("")
        out.append(kit.table([[t] + [s[m] if not isinstance(s[m], list) else ", ".join(s[m]) or "-" for m in METRICS]
                              for t, s in r["before"].items()], ["team", *METRICS]))
        out.append(f"\nplatform-shaped services held by non-platform teams: {', '.join(r['misplaced_before']) or 'none'}")
        return "\n".join(out + no_data_lines(r))
    out.append(f"move {r['unit']}: {r['from']} -> {r['to']}"
               + (f", with {', '.join(r['people'])}" if r["people"] else ", no people move")
               + (f"; modules moved: {', '.join(r['moved_modules'])}" if r["moved_modules"] else "; no code modules move"))
    out.append("")
    rows = []
    for t in r["before"]:
        for m in METRICS:
            b, a = r["before"][t][m], r["after"][t][m]
            if b != a:
                show = (lambda v: f"{len(v)} ({', '.join(v) or '-'})") if isinstance(b, list) else (lambda v: v)
                rows.append([t, m, show(b), show(a)])
    out.append(kit.table(rows, ["team", "metric", "before", "after"]) if rows else "no metric changes")
    out.append(f"\nmisplaced platform-shaped services: {len(r['misplaced_before'])} -> {len(r['misplaced_after'])}")
    if r["holders"] is not None:
        h = r["holders"]
        out.append(f"holders in {r['to']} after the move: primary {len(h['primary_in_new_team'])}, "
                   f"secondary {len(h['secondary_in_new_team'])}; primary left behind: "
                   f"{', '.join(h['primary_left_behind']) or 'none'}")
    return "\n".join(out + no_data_lines(r))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--unit", help="the unit to move: system:<id>, repo:<id>, path:<repo>/<path>, or a bare id")
    ap.add_argument("--to", help="the receiving team")
    ap.add_argument("--from", dest="frm", help="the current owner, when the snapshot has it in dispute")
    ap.add_argument("--people", default="", help="comma-separated person ids who move with the unit")
    ap.add_argument("--modules", default="", help="comma-separated code paths (<repo>/<path>) that move with a system")
    ap.add_argument("--snapshot", help="the world-model snapshot to read (default: latest in output_dir)")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", help="print one fact's value, e.g. growth.waits-on.after")
    args = ap.parse_args(argv)
    kit.setup_streams()
    if bool(args.unit) != bool(args.to):
        print("org-move: --unit and --to go together", file=sys.stderr)
        return 2
    people = [p.strip() for p in args.people.split(",") if p.strip()]
    modules = [m.strip() for m in args.modules.split(",") if m.strip()]
    try:
        cfg = kit.config(args.config)
        r = analyse(cfg, args.unit, args.to, args.frm, people, args.snapshot, modules)
    except (MoveError, kit.ls.SourceError, OSError, ValueError) as e:
        print(f"org-move: {e}", file=sys.stderr)
        return 1
    if args.fact:
        f = facts(r)
        m = re.fullmatch(r"[^.]+\.([a-z-]+)\.(before|after|change)", args.fact)
        if "org" in (r.get("no_data") or []) and args.fact not in f and m and m.group(1) in METRICS:
            print(kit.no_data_text(["org"]))
            return 0
        return kit.print_fact(f, args.fact)
    if args.json:
        kit.print_json(r)
    else:
        print(human(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
