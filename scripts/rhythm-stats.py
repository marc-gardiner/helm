#!/usr/bin/env python3
"""Calendar figures for operating-rhythm: fragmentation, a proposed weekly layout, who books what.

    python scripts/rhythm-stats.py [--config PATH]          # human tables
    python scripts/rhythm-stats.py --json                   # every result
    python scripts/rhythm-stats.py --fact rhythm.focus-hours-after.2026-08-31

Reads `calendar.events` (the calendar owner's events), `org` (squad leads) and
`career.engineers` (engineer ids, through the loader so dropped fields never
arrive) through the config: --config, else HELM_CONFIG, else
helm.config.local.toml, else helm.config.example.toml.

Rules (the same every run, so figures can be re-checked):
  - Working day 09:00-17:00, Monday to Friday. Weeks start on Monday. Only days
    inside the calendar's `window` count (all weekdays when it has none).
  - A *meeting* has other attendees (attendee_count > 1) and was not declined.
    Solo events (focus blocks, writing time) are the owner's own time.
  - *Focus hours*: the time in stretches of at least 60 minutes with no meeting,
    inside the working day. Focus blocks count as focus time.
  - *Focus-block hours*: the hours of events marked focus_block.
  - *Short gap*: 1-29 minutes between two meetings on the same day.
  - *One-to-one*: a meeting with exactly 2 attendees whose title starts "1:1" or
    "Skip-level".
  - The *proposed layout* moves only one-to-ones, inside their own week, into
    empty time (never over another event or a solo block), greedily, to the slot
    that gives the week the most focus minutes (ties: fewer short gaps, then the
    original slot, then the earliest). Every move has another attendee, so every
    move is marked "needs their OK". No other meeting moves.
  - *Organizer group*: who booked each meeting (meetings only, so the groups add
    up to rhythm.meetings). Engineering = the calendar owner, a squad lead in `org`, or
    an engineer in `career.engineers`; anyone else is outside engineering. With
    no data for `org` or `career.engineers` (none, docs, mcp) the two can't be
    told apart: the engineering/outside facts are left out and only the
    per-organizer counts are given. No data for `calendar.events` gives no
    figures at all.
  - *Recording coverage*: per recurring series with 3+ attendees, recorded count
    of the occurrences; "not stated" when no occurrence carries `recorded`.

Fact ids (for a report's Figures table): rhythm.events.<week>,
rhythm.meetings.<week>, rhythm.one-to-ones.<week>, rhythm.one-to-one-days.<week>,
rhythm.one-to-one-days-after.<week>, rhythm.short-gaps.<week>,
rhythm.short-gaps-after.<week>, rhythm.focus-block-hours.<week>,
rhythm.focus-hours-before.<week>, rhythm.focus-hours-after.<week>, the same
without .<week> for the whole window, rhythm.moves, rhythm.moves-without-ok,
rhythm.organizers.engineering, rhythm.organizers.outside,
rhythm.organizer.<person id>, rhythm.recorded.<series id> (as "n/m").
<week> is the Monday's date, e.g. 2026-08-31.

Read-only. Standard library only.
"""

import argparse
import datetime as dt
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

DAY_START = 9 * 60
DAY_END = 17 * 60
FOCUS_MIN = 60
SHORT_GAP = 30
GRID = 15


def minutes(t):
    return t.hour * 60 + t.minute


def parse(e):
    s, f = dt.datetime.fromisoformat(e["start"]), dt.datetime.fromisoformat(e["end"])
    return {**e, "_day": s.date(), "_s": minutes(s), "_e": minutes(f) if f.date() == s.date() else DAY_END}


def monday(d):
    return d - dt.timedelta(days=d.weekday())


def is_meeting(e):
    return (e.get("attendee_count") or 1) > 1 and e.get("my_response") != "declined"


def is_one_to_one(e):
    t = (e.get("title") or "").lower()
    return e.get("attendee_count") == 2 and (t.startswith("1:1") or t.startswith("skip-level")) and is_meeting(e)


def day_stats(events):
    """(focus minutes, short gaps, short-gap minutes) for one day's events."""
    busy = sorted((max(e["_s"], DAY_START), min(e["_e"], DAY_END)) for e in events if is_meeting(e))
    busy = [(s, f) for s, f in busy if f > s]
    merged = []
    for s, f in busy:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], f))
        else:
            merged.append((s, f))
    focus, cursor = 0, DAY_START
    for s, f in merged + [(DAY_END, DAY_END)]:
        if s - cursor >= FOCUS_MIN:
            focus += s - cursor
        cursor = max(cursor, f)
    gaps = [b[0] - a[1] for a, b in zip(merged, merged[1:]) if 0 < b[0] - a[1] < SHORT_GAP]
    return focus, len(gaps), sum(gaps)


WINDOW = [None, None]  # the calendar's `window` (start, end); days outside it are not counted


def week_days(week):
    days = [week + dt.timedelta(days=i) for i in range(5)]
    lo, hi = WINDOW
    return [d for d in days if (lo is None or d >= lo) and (hi is None or d <= hi)]


def week_stats(events, week):
    by_day = defaultdict(list)
    for e in events:
        by_day[e["_day"]].append(e)
    focus = gaps = gap_min = 0
    for d in week_days(week):
        f, g, gm = day_stats(by_day.get(d, []))
        focus, gaps, gap_min = focus + f, gaps + g, gap_min + gm
    return focus, gaps, gap_min


def overlaps(day, s, f, events, skip):
    return any(e is not skip and e["_day"] == day and s < e["_e"] and e["_s"] < f for e in events)


def propose(events, week):
    """A copy of the week's events with one-to-ones moved; and the list of moves."""
    placed = [dict(e) for e in events]
    moves = {}
    for _ in range(3):
        changed = False
        for e in sorted((x for x in placed if is_one_to_one(x)), key=lambda x: (x["_day"], x["_s"])):
            length = e["_e"] - e["_s"]
            here = (e["_day"], e["_s"])
            f0, g0, _ = week_stats(placed, week)
            # Score: most focus, then fewest short gaps, then keep the original slot, then earliest.
            best_key, best_slot = (f0, -g0, 1, 0), here
            for d in week_days(week):
                for s in range(DAY_START, DAY_END - length + 1, GRID):
                    if (d, s) == here or overlaps(d, s, s + length, placed, e):
                        continue
                    old = (e["_day"], e["_s"], e["_e"])
                    e["_day"], e["_s"], e["_e"] = d, s, s + length
                    f, g, _ = week_stats(placed, week)
                    e["_day"], e["_s"], e["_e"] = old
                    key = (f, -g, 0, -(d.toordinal() * 1440 + s))
                    if key > best_key:
                        best_key, best_slot = key, (d, s)
            if best_slot != here:
                d, s = best_slot
                orig = moves.get(e["source"], {"from": (e["_day"], e["_s"], e["_e"])})["from"]
                e["_day"], e["_s"], e["_e"] = d, s, s + length
                moves[e["source"]] = {"from": orig, "to": (d, s, s + length), "event": e}
                changed = True
        if not changed:
            break
    out = []
    for src, m in moves.items():
        if m["from"] == m["to"]:
            continue
        e = m["event"]
        out.append({"source": src, "title": e["title"], "attendee_count": e["attendee_count"],
                    "from": fmt_slot(m["from"]), "to": fmt_slot(m["to"]), "needs_their_ok": e["attendee_count"] > 1})
    out.sort(key=lambda m: m["from"])
    return placed, out


def fmt_slot(slot):
    d, s, f = slot
    return f"{d.isoformat()} {s // 60:02d}:{s % 60:02d}-{f // 60:02d}:{f % 60:02d}"


def hours(m):
    h = m / 60
    return int(h) if h == int(h) else round(h, 2)


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source. The
    script can't compute from these, so the key counts as "no data", never as empty (HB-213;
    the same test as escalation-stats and fact_tool.is_placeholder)."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def no_data(data):
    return not isinstance(data, dict) or bool(data.get("none")) or is_placeholder(data)


def owner_of(events):
    c = Counter(e.get("organizer_id") for e in events if e.get("my_response") == "organizer")
    return c.most_common(1)[0][0] if c else None


def compute(config=None):
    cal = ls.load("calendar.events", config)
    if no_data(cal):  # a docs / mcp calendar is no data too, never an empty week (HB-213)
        return {"none": ["calendar.events"]}
    events = [parse(e) for e in cal.get("events") or []]
    win = cal.get("window") or {}
    WINDOW[:] = [dt.date.fromisoformat(win["start"]) if win.get("start") else None,
                 dt.date.fromisoformat(win["end"]) if win.get("end") else None]
    org = ls.load("org", config)
    eng = ls.load("career.engineers", config)
    owner = owner_of(events)
    leads = {s.get("lead") for s in (org.get("squads") or [])} if not no_data(org) else set()
    engineers = {p.get("id") for p in (eng.get("engineers") or [])} if not no_data(eng) else set()

    weeks = sorted({monday(e["_day"]) for e in events})
    res = {"owner": owner, "rules": {"day": "09:00-17:00", "focus_min_stretch": FOCUS_MIN,
                                      "short_gap_under": SHORT_GAP}, "weeks": [], "moves": [], "facts": {},
           "none": [k for k, d in (("org", org), ("career.engineers", eng)) if no_data(d)]}
    facts = res["facts"]
    tot = Counter()
    for w in weeks:
        evs = [e for e in events if monday(e["_day"]) == w]
        f_before, gaps, gap_min = week_stats(evs, w)
        placed, moves = propose(evs, w)
        f_after, gaps_after, _ = week_stats(placed, w)
        o2o = [e for e in evs if is_one_to_one(e)]
        row = {"week": w.isoformat(), "events": len(evs), "meetings": sum(1 for e in evs if is_meeting(e)),
               "one_to_ones": len(o2o), "one_to_one_days": len({e["_day"] for e in o2o}),
               "one_to_one_start_times": len({e["_s"] for e in o2o}),
               "short_gaps": gaps, "short_gap_minutes": gap_min,
               "focus_block_hours": hours(sum(e["_e"] - e["_s"] for e in evs if e.get("focus_block"))),
               "focus_hours_before": hours(f_before), "focus_hours_after": hours(f_after),
               "short_gaps_after": gaps_after,
               "one_to_one_days_after": len({e["_day"] for e in placed if is_one_to_one(e)}), "moves": len(moves)}
        res["weeks"].append(row)
        res["moves"].extend(moves)
        for k in ("events", "meetings", "one_to_ones", "one_to_one_days", "one_to_one_days_after", "short_gaps",
                  "short_gaps_after", "focus_block_hours", "focus_hours_before", "focus_hours_after"):
            facts[f"rhythm.{k.replace('_', '-')}.{row['week']}"] = row[k]
            tot[k] += row[k]
    for k, v in tot.items():
        if not k.startswith("one_to_one_days"):
            facts[f"rhythm.{k.replace('_', '-')}"] = hours(v * 60) if "hours" in k else v
    facts["rhythm.moves"] = len(res["moves"])
    facts["rhythm.moves-without-ok"] = sum(1 for m in res["moves"] if not m["needs_their_ok"])

    # Who books the meetings counts meetings only (HB-214): a focus block or a declined event is
    # not a meeting anyone booked on the owner, so engineering + outside = rhythm.meetings.
    by_org = Counter(e.get("organizer_id") for e in events if is_meeting(e))
    groups = {"engineering": Counter(), "outside": Counter()}
    for pid, n in by_org.items():
        g = "engineering" if pid == owner or pid in leads or pid in engineers else "outside"
        groups[g][pid] = n
    res["organizers"] = {g: dict(sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))) for g, c in groups.items()}
    res["organizer_roles"] = {pid: ("owner" if pid == owner else "lead" if pid in leads else
                                    "engineer" if pid in engineers else "outside") for pid in by_org}
    res["organizer_counts"] = dict(sorted(by_org.items(), key=lambda kv: (-kv[1], str(kv[0]))))
    if res["none"]:
        # Without org (squad leads) or career.engineers, engineering can't be told apart from
        # outside: a lead or engineer would be counted outside. The split is left out, never a
        # guess (HB-213); the per-organizer counts stay.
        res["organizers"] = None
    else:
        facts["rhythm.organizers.engineering"] = sum(groups["engineering"].values())
        facts["rhythm.organizers.outside"] = sum(groups["outside"].values())
    for pid, n in by_org.items():
        facts[f"rhythm.organizer.{pid}"] = n

    series = defaultdict(list)
    for e in events:
        if e.get("recurring") and e.get("series_id") and (e.get("attendee_count") or 1) >= 3:
            series[e["series_id"]].append(e)
    res["recording"] = []
    for sid, evs in sorted(series.items()):
        stated = [e for e in evs if "recorded" in e]
        rec = sum(1 for e in stated if e.get("recorded"))
        value = f"{rec}/{len(evs)}" if stated else "not stated"
        res["recording"].append({"series_id": sid, "title": evs[0]["title"], "occurrences": len(evs),
                                 "recorded": rec if stated else None, "coverage": value})
        facts[f"rhythm.recorded.{sid}"] = value
    return res


def show(res):
    if res.get("none") and "weeks" not in res:
        print("no data for calendar.events")
        return
    for k in res.get("none") or []:
        print(f"no data for {k} (engineering can't be told apart from outside: the split is left out)")
    print(f"Calendar owner: {res['owner']}. Working day 09:00-17:00; focus = stretches of 60+ min with no meeting.\n")
    print(f"{'Week':<11} {'Events':>6} {'Mtgs':>5} {'1:1s':>5} {'1:1 days':>11} {'Short gaps':>11} "
          f"{'Focus blocks h':>14} {'Focus h':>14}")
    print(f"{'':<11} {'':>6} {'':>5} {'':>5} {'now->after':>11} {'now->after':>11} {'':>14} {'now->after':>14}")
    for w in res["weeks"]:
        print(f"{w['week']:<11} {w['events']:>6} {w['meetings']:>5} {w['one_to_ones']:>5} "
              f"{str(w['one_to_one_days']) + '->' + str(w['one_to_one_days_after']):>11} "
              f"{str(w['short_gaps']) + '->' + str(w['short_gaps_after']):>11} {w['focus_block_hours']:>14} "
              f"{str(w['focus_hours_before']) + '->' + str(w['focus_hours_after']):>14}")
    print("\nProposed moves (one-to-ones only):")
    for m in res["moves"]:
        ok = "needs their OK" if m["needs_their_ok"] else "solo"
        print(f"  {m['title']:<32} {m['from']} -> {m['to']}  [{ok}]  {m['source']}")
    if not res["moves"]:
        print("  none")
    print("\nWho books the meetings:")
    if res["organizers"] is None:
        print(f"  engineering vs outside: can't tell apart (no data for {', '.join(res['none'])})")
        print("  by organizer: " + ", ".join(f"{k} {v}" for k, v in res["organizer_counts"].items()))
    else:
        for g, c in res["organizers"].items():
            print(f"  {g}: {sum(c.values())}  " + ", ".join(f"{k} {v}" for k, v in c.items()))
    print("\nRecording coverage (recurring series, 3+ attendees):")
    for r in res["recording"]:
        print(f"  {r['series_id']:<20} {r['title']:<32} {r['coverage']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        res = compute(args.config)
    except ls.SourceError as e:
        print(f"rhythm-stats: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in res.get("facts", {}):
            print(f"rhythm-stats: no fact {args.fact}", file=sys.stderr)
            return 1
        print(ls.bare(res["facts"][args.fact]))
    elif args.json:
        print(json.dumps(ls.read_log.stamp(res), indent=2, ensure_ascii=False, default=str))
    else:
        show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
