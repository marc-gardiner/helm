#!/usr/bin/env python3
"""Capacity in hours over a window, per team, for one or more scenarios (capacity-plan hours).

    python scripts/capacity-hours.py [--config PATH] [--start YYYY-MM-DD --end YYYY-MM-DD]
                                     [--scenario ID]... [--move person:ID=TEAM | duty:ID=TEAM]...
                                     [--json | --fact FACT-ID]

For each team: gross = engineers x weekdays in the window x hours per day, minus
  leave       weekdays of `people.leave` inside the window (a moved person's leave moves too)
  on-call     rota weeks of `incidents.oncall-rota` overlapping the window, per weekday
              (primary + secondary hours); an unassigned week is "uncovered", not charged
  escalations the team's `incidents.escalations` rate over the lookback, scaled to the
              window's calendar days, x hours per escalation
  dedicated   dedicated project hours (they follow the person)
  committed   committed packages for the window
= headroom (negative = shortfall), and the FTE gap = shortfall / one engineer's window hours.

The window, assumptions, packages, dedicated work and scenarios come from the
`hours_view` block of `planning.capacity`; with no window there (and no --start/--end)
it falls back to the release freeze event in `calendar.business-events`, and with no
freeze there either the run stops and asks for --start and --end (never a guessed
window). Scenarios: every scenario in that block, plus
"custom" when --move is given. A move is `person:<id>=<team>` or `duty:<id>=<team>`,
where a duty is a package id, a dedicated id, `oncall:<week_of>` or `escalations:<team>`.
A move or --scenario that names nothing the data holds stops the run (exit 1, naming it).

Workload is team-level only: nothing here prints a number next to a person.
Fact ids: capacity.window.*, capacity.hours.<scenario>.<team>.<measure>,
capacity.hours.<scenario>.total.headroom, capacity.hours.<scenario>.uncovered-oncall,
capacity.escalations.lookback-days, capacity.escalations.<team>.{count-90d,p1-90d,hours-90d}
(named for the lookback),
capacity.sprints.<team>.net. Read-only. Standard library only.
"""

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402
import team_data as td  # noqa: E402

MEASURES = ("gross", "leave", "oncall", "escalations", "dedicated", "committed", "headroom", "fte-gap")
DEFAULTS = {"hours_per_day": 8, "oncall_hours_per_weekday": {"primary": 4, "secondary": 1},
            "escalation_hours_each": 12, "escalation_lookback_days": 90}


def parse_move(text):
    try:
        what, rest = text.split(":", 1)
        ident, team = rest.rsplit("=", 1)
    except ValueError:
        raise SystemExit(f"capacity-hours: a move is person:<id>=<team> or duty:<id>=<team>, not {text!r}")
    if what == "person":
        return {"person_id": ident, "to": team}
    if what == "duty":
        return {"duty": ident, "to": team}
    raise SystemExit(f"capacity-hours: a move starts person: or duty:, not {text!r}")


def gather(cfg, start=None, end=None):
    """Everything the computation needs, with notes on what was missing."""
    notes = []
    cap = td.load("planning.capacity", cfg)
    if cap is None:
        notes.append("no data for planning.capacity")
    hv = (cap or {}).get("hours_view") or {}
    if cap is not None and not hv:
        notes.append("planning.capacity has no hours_view: no committed packages or dedicated work; default assumptions")
    leave = td.load("people.leave", cfg)
    if leave is None:
        notes.append("no data for people.leave: leave counted as 0")
    rota = td.load("incidents.oncall-rota", cfg)
    if rota is None:
        notes.append("no data for incidents.oncall-rota: on-call counted as 0")
    esc = td.load("incidents.escalations", cfg)
    if esc is None:
        notes.append("no data for incidents.escalations: escalation load counted as 0")
    win = hv.get("window") or {}
    s, e = start or win.get("start"), end or win.get("end")
    label = win.get("label") if not start else None
    window_source = "--start/--end" if start else "planning.capacity"
    if not (s and e):
        # No window given or booked: the release freeze event in calendar.business-events.
        fw = ft.freeze_window(cfg)
        if fw["start"] is None:
            raise SystemExit(f"capacity-hours: no window: {fw['note']}; pass --start and --end")
        s, e, label, window_source = fw["start"].isoformat(), fw["end"].isoformat(), "release freeze", fw["source"]
        notes.append(f"window from {fw['source']} (no hours_view window in planning.capacity)")
    hv = dict(hv)
    # Every duty a move may name, from the booked plan (even when this window counts it as 0).
    duty_ids = ({p.get("id") for p in hv.get("packages") or []} | {i.get("id") for i in hv.get("dedicated") or []}
                | {f"oncall:{w.get('week_of')}" for w in (rota or {}).get("rota") or []})
    if win and (td.d(s), td.d(e)) != (td.d(win.get("start", s)), td.d(win.get("end", e))):
        # Packages and dedicated work are booked for the hours_view window only.
        notes.append(f"window {s} to {e} is not the booked window ({win.get('start')} to {win.get('end')}): "
                     "committed packages and dedicated work counted as 0")
        hv["packages"], hv["dedicated"] = [], []
    people = td.roster(cfg)
    engineers = {pid: p["team"] for pid, p in people.items() if not p["lead"]}
    if not engineers:
        notes.append("no data for career.engineers: gross hours are 0")
    teams = sorted({t for t in engineers.values() if t}
                   | {sq["id"] for sq in ((td.load("org", cfg) or {}).get("squads") or [])})
    return {
        "cap": cap or {}, "hv": hv, "leave": (leave or {}).get("leave", []), "rota": (rota or {}).get("rota", []),
        "escalations": (esc or {}).get("escalations", []), "engineers": engineers, "teams": teams,
        "start": td.d(s), "end": td.d(e), "label": label, "window_source": window_source,
        "today": td.today(cfg), "notes": notes, "duty_ids": duty_ids,
        "hpd": hv.get("hours_per_day", DEFAULTS["hours_per_day"]),
        "oncall": hv.get("oncall_hours_per_weekday", DEFAULTS["oncall_hours_per_weekday"]),
        "esc_each": hv.get("escalation_hours_each", DEFAULTS["escalation_hours_each"]),
        "lookback": hv.get("escalation_lookback_days", DEFAULTS["escalation_lookback_days"]),
    }


def escalation_history(g):
    """Per team over the lookback: count, P1 count, hours (count x hours each)."""
    since = g["today"] - dt.timedelta(days=g["lookback"])
    out = {t: {"count": 0, "p1": 0} for t in g["teams"]}
    for e in g["escalations"]:
        created = td.d(e["created"])
        if not since <= created <= g["today"]:
            continue
        row = out.setdefault(e.get("team"), {"count": 0, "p1": 0})
        row["count"] += 1
        row["p1"] += 1 if e.get("priority") == "P1" else 0
    for row in out.values():
        row["hours"] = row["count"] * g["esc_each"]
    return out


def compute(g, scenario, history):
    """Per-team hours for one scenario."""
    moves = scenario.get("moves") or []
    person_to = {m["person_id"]: m["to"] for m in moves if "person_id" in m}
    duty_to = {m["duty"]: m["to"] for m in moves if "duty" in m}
    team_of = {pid: person_to.get(pid, t) for pid, t in g["engineers"].items()}
    for pid in person_to:
        if pid not in g["engineers"]:
            raise SystemExit(f"capacity-hours: scenario {scenario['id']}: {pid} is not an engineer on the roster")
    known = g["duty_ids"] | {f"escalations:{t}" for t in set(g["teams"]) | set(history)}
    for duty in duty_to:
        if duty not in known:
            raise SystemExit(f"capacity-hours: scenario {scenario['id']}: no package, dedicated item, "
                             f"rota week or team called {duty!r}")
    teams = sorted(set(g["teams"]) | set(person_to.values()) | set(duty_to.values()))
    days = td.weekdays(g["start"], g["end"])
    per_person = len(days) * g["hpd"]
    rows = {t: {m: 0.0 for m in MEASURES} for t in teams}
    for pid, t in team_of.items():
        rows[t]["gross"] += per_person
    for r in g["leave"]:
        t = team_of.get(r["person_id"])
        if t is None:
            continue  # a lead or someone off the engineer roster: not in gross, so not in leave
        lost = td.overlap_weekdays(td.d(r["start"]), td.d(r["end"]), g["start"], g["end"])
        rows[t]["leave"] += len(lost) * g["hpd"]
    uncovered = 0.0
    for w in g["rota"]:
        ws = td.d(w["week_of"])
        lost = td.overlap_weekdays(ws, ws + dt.timedelta(days=6), g["start"], g["end"])
        if not lost:
            continue
        both = g["oncall"].get("primary", 0) + g["oncall"].get("secondary", 0)
        moved = f"oncall:{w['week_of']}" in duty_to
        t = duty_to.get(f"oncall:{w['week_of']}", w.get("squad"))
        if t is None:
            uncovered += len(lost) * both
            continue
        # A week moved to a team is staffed in full by it; a rota week charges the roles it names.
        per_day = both if moved else ((g["oncall"].get("primary", 0) if w.get("primary") else 0)
                                      + (g["oncall"].get("secondary", 0) if w.get("secondary") else 0))
        rows.setdefault(t, {m: 0.0 for m in MEASURES})["oncall"] += len(lost) * per_day
    window_days = (g["end"] - g["start"]).days + 1
    for team, h in history.items():
        load = h["count"] * window_days / g["lookback"] * g["esc_each"]
        t = duty_to.get(f"escalations:{team}", team)
        rows.setdefault(t, {m: 0.0 for m in MEASURES})["escalations"] += load
    for item in g["hv"].get("dedicated", []):
        t = duty_to.get(item["id"], team_of.get(item.get("person_id"), item.get("team")))
        rows.setdefault(t, {m: 0.0 for m in MEASURES})["dedicated"] += item.get("hours", 0)
    for pkg in g["hv"].get("packages", []):
        t = duty_to.get(pkg["id"], pkg.get("team"))
        rows.setdefault(t, {m: 0.0 for m in MEASURES})["committed"] += pkg.get("hours", 0)
    for t, r in rows.items():
        r["headroom"] = r["gross"] - r["leave"] - r["oncall"] - r["escalations"] - r["dedicated"] - r["committed"]
        r["fte-gap"] = (max(0.0, -r["headroom"]) / per_person) if per_person else 0.0
    return {"rows": rows, "uncovered": uncovered, "weekdays": len(days), "per_person": per_person}


def run(cfg, start=None, end=None, only=None, moves=None):
    g = gather(cfg, start, end)
    scenarios = list(g["hv"].get("scenarios") or [{"id": "as-is", "label": "As booked", "moves": []}])
    if moves:
        scenarios.append({"id": "custom", "label": "Moves given on the command line", "moves": moves})
    if only:
        have = [s["id"] for s in scenarios]
        for want in only:
            if want not in have:
                raise SystemExit(f"capacity-hours: no scenario {want!r} (have: {', '.join(have)})")
        scenarios = [s for s in scenarios if s["id"] in only]
    history = escalation_history(g)
    facts = {"capacity.window.start": g["start"].isoformat(), "capacity.window.end": g["end"].isoformat()}
    results = []
    for sc in scenarios:
        res = compute(g, sc, history)
        facts["capacity.window.weekdays"] = res["weekdays"]
        facts["capacity.window.hours-per-engineer"] = res["per_person"]
        for t, r in res["rows"].items():
            for m in MEASURES:
                facts[f"capacity.hours.{sc['id']}.{t}.{m}"] = r[m]
        facts[f"capacity.hours.{sc['id']}.total.headroom"] = sum(r["headroom"] for r in res["rows"].values())
        facts[f"capacity.hours.{sc['id']}.uncovered-oncall"] = res["uncovered"]
        results.append({"scenario": sc, **res})
    facts["capacity.escalations.lookback-days"] = g["lookback"]
    for t, h in history.items():
        days = g["lookback"]
        facts[f"capacity.escalations.{t}.count-{days}d"] = h["count"]
        facts[f"capacity.escalations.{t}.p1-{days}d"] = h["p1"]
        facts[f"capacity.escalations.{t}.hours-{days}d"] = h["hours"]
    for t, sq in (g["cap"].get("squads") or {}).items():
        if "net_feature_sprints" in sq:
            facts[f"capacity.sprints.{t}.net"] = sq["net_feature_sprints"]
    info = {"window": {"start": facts["capacity.window.start"], "end": facts["capacity.window.end"],
                       "label": g["label"], "source": g["window_source"]},
            "assumptions": {"hours_per_day": g["hpd"], "oncall_hours_per_weekday": g["oncall"],
                            "escalation_hours_each": g["esc_each"], "escalation_lookback_days": g["lookback"]},
            "notes": g["notes"], "escalation_history": history,
            "scenarios": [{"id": r["scenario"]["id"], "label": r["scenario"].get("label", ""),
                           "moves": r["scenario"].get("moves", []),
                           "teams": {t: {m: td.num(v) for m, v in row.items()} for t, row in r["rows"].items()},
                           "uncovered_oncall": td.num(r["uncovered"])} for r in results]}
    return facts, info


def table(info):
    w = info["window"]
    a = info["assumptions"]
    out = [f"Capacity in hours, {w['start']} to {w['end']}" + (f" ({w['label']})" if w["label"] else ""),
           f"Assumptions: {a['hours_per_day']} h/day; on-call {a['oncall_hours_per_weekday']} h per weekday; "
           f"{a['escalation_hours_each']} h per escalation over a {a['escalation_lookback_days']}-day lookback"]
    out += [f"Note: {n}" for n in info["notes"]]
    for sc in info["scenarios"]:
        out += ["", f"Scenario {sc['id']}: {sc['label']}"]
        for m in sc["moves"]:
            what = f"person {m['person_id']}" if "person_id" in m else f"duty {m['duty']}"
            out.append(f"  move {what} -> {m['to']}")
        rows = [[t] + [r[m] for m in MEASURES] for t, r in sorted(sc["teams"].items())]
        out.append(td.md_table(["Team", "Gross", "Leave", "On-call", "Escalations", "Dedicated", "Committed",
                                "Headroom", "FTE gap"], rows))
        if sc["uncovered_oncall"]:
            out.append(f"Uncovered on-call (no team on the rota): {sc['uncovered_oncall']} h")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--start", help="window start (default: planning.capacity hours_view, then the freeze event "
                                    "in calendar.business-events)")
    ap.add_argument("--end", help="window end, inclusive")
    ap.add_argument("--scenario", action="append", help="only this scenario id (repeatable)")
    ap.add_argument("--move", action="append", default=[], help="person:<id>=<team> or duty:<id>=<team>")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", help="print one fact's value only")
    args = ap.parse_args(argv)
    td.reconfigure()
    if bool(args.start) != bool(args.end):
        ap.error("--start and --end go together")
    try:
        cfg, _ = td.open_config(args.config)
        facts, info = run(cfg, args.start, args.end, args.scenario, [parse_move(m) for m in args.move])
    except (td.ls.SourceError, ft.SourceError, ValueError) as e:
        print(f"capacity-hours: {e}", file=sys.stderr)
        return 1
    return td.finish(args, facts, info, lambda: table(info))


if __name__ == "__main__":
    sys.exit(main())
