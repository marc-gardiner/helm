#!/usr/bin/env python3
"""Ramp tracker: a 30/60/90 plan's goals and measures against the evidence.

    python scripts/ramp-tracker.py [--config PATH] [--json | --fact ID]

Reads `plan.onboarding` (goals, measures), `commitments.todo` (the evidence: items
in the `Done` section are done), `calendar.events` (recurring meetings, for a
goal whose evidence rule names the calendar) and `code.pull-requests` (the plan
owner's first merged PR). Today is the config's `today`.

Per goal:
  linked     the goal's linked_items that exist in commitments.todo
  needed     how many Done linked items the evidence rule asks for: the number word
             before "Done" ("A Done item" = 1, "Four Done" = 4; a/an/one..ten or
             digits), else "both" = 2, else every linked item
  calendar   only when the rule names calendar.events: recurring events whose title
             shares 2+ words of 4+ letters (stop words dropped) with the goal text
  status     done         Done linked items >= needed (or a calendar match when the
                          rule accepts one)
             open         some evidence exists (a linked item or a match), not enough
             no evidence  no linked item exists and no calendar match
  on time    for done goals: the latest Done item's `do` date <= deadline
Per measure: baselined (every linked item Done), open (some not Done), no evidence
(no linked item found in commitments.todo); overdue when not baselined and baseline_by is before today.
First PR: the plan owner's (`owner_id`) PRs merged on or after `plan_start` and on
or before today; the first is the earliest merge. Days = merged - plan_start; the
phase is the first of 30 / 60 / 90 it falls inside ("after day 90" past that).
With none merged yet: "none merged". With `code.pull-requests` none: "no data
for code.pull-requests". Facts: ramp.first-pr, ramp.first-pr-merged,
ramp.first-pr-days, ramp.first-pr-phase, ramp.prs-merged.

Read-only. Standard library only.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
           "seven": 7, "eight": 8, "nine": 9, "ten": 10}
STOP = {"with", "from", "into", "that", "this", "every", "each", "their", "them", "have", "weekly",
        "week", "meeting", "about", "your", "will", "what", "when", "then", "than", "first"}


def needed(rule, linked):
    m = re.search(r"\b([A-Za-z]+|\d+)\s+Done\b", rule)
    if m:
        w = m.group(1).lower()
        if w.isdigit():
            return int(w)
        if w in NUMBERS:
            return NUMBERS[w]
    if re.search(r"\bboth\b", rule, re.IGNORECASE):
        return 2
    return len(linked)


def words(text):
    return {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) >= 4 and w not in STOP}


def calendar_matches(goal_text, events):
    """(series title, source) of recurring events sharing 2+ words with the goal text."""
    gw = words(goal_text)
    out = {}
    for e in events:
        if e.get("recurring") and len(words(e.get("title", "")) & gw) >= 2:
            out.setdefault(e.get("series_id") or e["title"], (e["title"], e.get("source")))
    return sorted(out.values())


PR_FACTS = ("ramp.first-pr", "ramp.first-pr-merged", "ramp.first-pr-days", "ramp.first-pr-phase", "ramp.prs-merged")


def first_pr(prs_data, owner, plan_start, today):
    """The owner's merged PRs since the plan started, earliest first, and the first one's figures."""
    start = ft.as_date(plan_start)
    mine = sorted((p for p in prs_data.get("pull_requests") or []
                   if p.get("author_id") == owner and p.get("merged")
                   and start <= ft.as_date(p["merged"]) <= today),
                  key=lambda p: (p["merged"], p.get("repo"), p.get("number")))
    if not mine:
        return {"merged_count": 0, "first": None, "days_since_start": (today - start).days}
    p = mine[0]
    days = (ft.as_date(p["merged"]) - start).days
    phase = next((f"day {n}" for n in (30, 60, 90) if days <= n), "after day 90")
    return {"merged_count": len(mine), "days_since_start": (today - start).days,
            "first": {"pr": f"{p['repo']}#{p['number']}", "title": p.get("title"), "opened": p.get("opened"),
                      "merged": p["merged"], "days": days, "phase": phase, "source": p.get("source")}}


def compute(cfg, args):
    plan = ft.load("plan.onboarding", cfg)
    if ft.no_data(plan):
        return {"no_data": ["plan.onboarding"], "facts": {"ramp.goals": ft.no_data_text("plan.onboarding")}}
    todo = ft.load("commitments.todo", cfg)
    cal = ft.load("calendar.events", cfg)
    prs = ft.load("code.pull-requests", cfg)
    missing = [k for k, d in (("commitments.todo", todo), ("calendar.events", cal), ("code.pull-requests", prs))
               if ft.no_data(d)]
    items = {} if ft.no_data(todo) else {i["id"]: i for i in todo.get("items", [])}
    events = [] if ft.no_data(cal) else cal.get("events", [])
    today = ft.today(cfg)

    goals = []
    for g in plan.get("goals", []):
        linked = [items[i] for i in g.get("linked_items", []) if i in items]
        done = [i for i in linked if i.get("section") == "Done"]
        need = needed(g.get("evidence_rule", ""), g.get("linked_items", []))
        cal_ok = "calendar.events" in g.get("evidence_rule", "")
        matches = calendar_matches(g["text"], events) if cal_ok else []
        if (need and len(done) >= need) or matches:
            status = "done"
        elif linked:
            status = "open"
        else:
            status = "no evidence"
        evidence = [{"id": i["id"], "title": i["title"], "done": i.get("section") == "Done",
                     "do": i.get("do"), "source": i.get("source")} for i in linked]
        evidence += [{"id": "calendar", "title": t, "done": True, "do": None, "source": s} for t, s in matches]
        last_done = max((i["do"] for i in done if i.get("do")), default=None)
        deadline = ft.as_date(g["deadline"])
        goals.append({
            "goal_id": g["goal_id"], "phase": g.get("phase"), "text": g["text"], "plan_source": g.get("source"),
            "deadline": g["deadline"], "days_left": (deadline - today).days,
            "evidence_rule": g.get("evidence_rule"), "needed": need, "done_count": len(done),
            "progress": f"{len(done)} of {need}", "status": status, "evidence": evidence,
            "on_time": (ft.as_date(last_done) <= deadline) if status == "done" and last_done else None,
            "overdue": status != "done" and deadline < today,
            "unknown_items": [i for i in g.get("linked_items", []) if i not in items],
        })

    measures = []
    for m in plan.get("measures", []):
        linked = [items[i] for i in m.get("linked_items", []) if i in items]
        if not linked:
            status = "no evidence"
        elif linked and all(i.get("section") == "Done" for i in linked) and len(linked) == len(m["linked_items"]):
            status = "baselined"
        else:
            status = "open"
        measures.append({"text": m["text"], "baseline_by": m.get("baseline_by"), "status": status,
                         "overdue": status != "baselined" and ft.as_date(m["baseline_by"]) < today,
                         "source": m.get("source"),
                         "evidence": [{"id": i["id"], "source": i.get("source")} for i in linked]})

    by = {s: [g["goal_id"] for g in goals if g["status"] == s] for s in ("done", "open", "no evidence")}
    facts = {
        "ramp.goals": len(goals),
        "ramp.done": len(by["done"]),
        "ramp.open": len(by["open"]),
        "ramp.no-evidence": len(by["no evidence"]),
        "ramp.no-evidence-goals": ft.keys_list(by["no evidence"]),
        "ramp.overdue": sum(1 for g in goals if g["overdue"]),
        "ramp.measures": len(measures),
        "ramp.measures-baselined": sum(1 for m in measures if m["status"] == "baselined"),
        "ramp.measures-overdue": sum(1 for m in measures if m["overdue"]),
    }
    for g in goals:
        facts[f"ramp.{g['goal_id']}.status"] = g["status"]
        facts[f"ramp.{g['goal_id']}.progress"] = g["progress"]
    pr = None
    if "code.pull-requests" in missing:
        facts.update({k: ft.no_data_text("code.pull-requests") for k in PR_FACTS})
    else:
        pr = first_pr(prs, plan.get("owner_id"), plan.get("plan_start"), today)
        f = pr["first"]
        facts.update({
            "ramp.first-pr": f["pr"] if f else "none merged",
            "ramp.first-pr-merged": f["merged"] if f else "none merged",
            "ramp.first-pr-days": f["days"] if f else "none merged",
            "ramp.first-pr-phase": f["phase"] if f else "none merged",
            "ramp.prs-merged": pr["merged_count"],
        })
    return {"as_of": str(today), "plan_start": plan.get("plan_start"), "owner_id": plan.get("owner_id"),
            "no_data": missing, "goals": goals, "measures": measures, "first_pr": pr, "facts": facts}


def render(res):
    if "goals" not in res:
        print(ft.no_data_text("plan.onboarding"))
        return
    print(f"Ramp tracker — plan start {res['plan_start']} — as of {res['as_of']}")
    for k in res["no_data"]:
        print(ft.no_data_text(k))
    print()
    print(f"{'goal':<6} {'deadline':<10} {'left':>5} {'status':<12} {'progress':<8} evidence")
    for g in res["goals"]:
        ev = "; ".join(f"{e['id']} ({'done' if e['done'] else 'open'}, {e['source']})" for e in g["evidence"]) or "-"
        print(f"{g['goal_id']:<6} {g['deadline']:<10} {g['days_left']:>5} {g['status']:<12} {g['progress']:<8} {ev}")
    print()
    print(f"{'measure':<56} {'baseline by':<11} status")
    for m in res["measures"]:
        print(f"{m['text'][:56]:<56} {m['baseline_by']:<11} {m['status']}{' (overdue)' if m['overdue'] else ''}")
    print()
    pr = res.get("first_pr")
    if pr is None:
        print(f"First merged PR: {ft.no_data_text('code.pull-requests')}")
    elif pr["first"] is None:
        print(f"First merged PR: none merged in {pr['days_since_start']} days since the plan started")
    else:
        f = pr["first"]
        print(f"First merged PR: {f['pr']} merged {f['merged']}, {f['days']} days after the plan started "
              f"(inside {f['phase']}; {f['source']}). Merged since the start: {pr['merged_count']}")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render))
