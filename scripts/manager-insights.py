#!/usr/bin/env python3
"""30-day insights for the manager brief (exec-brief --audience manager).

    python scripts/manager-insights.py [--config PATH] [--days N] [--json | --fact ID]

The window is the N days (default 30) up to and including today (the config's
`today`). Reads only internal and shareable keys, so the brief built on it can be
shared with the manager: `incidents.escalations`, `support.tickets`, `okrs`,
`vendors.vendors`, `work.tickets`, `org`, `incidents.oncall-rota`, `risks.register`.
No person is named in any fact.

Facts, by brief section:
  themes      escalations opened in the window (all, P1, per team); open now;
              support backlog open and the clusters whose trend is rising
  quick wins  support clusters with effort S that nothing addresses yet
              (`already_addressed` starts "No")
  risks       KRs the owner marks at-risk/behind/off-track; open risks in the
              register; vendor notice deadlines in the next N days
  capacity    last finished sprint (from `org` sprints): escalation share of done
              points = points of done tickets that an escalation links / all done
              points, per team and for the department
  stressors   tickets stuck (in progress, current status over 10 days); on-call
              weeks with no squad; on-call pools marked not healthy

Each key set to none gives "no data for <key>" for its facts. Read-only.
Standard library only.
"""

import datetime as dt
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

STUCK_DAYS = 10
KEYS = ("incidents.escalations", "support.tickets", "okrs", "vendors.vendors", "work.tickets", "org",
        "incidents.oncall-rota", "risks.register")
TEAM_ORDER = ("ledger", "platform", "growth", "mobile")


def per_team(counter):
    teams = [t for t in TEAM_ORDER if t in counter] + sorted(set(counter) - set(TEAM_ORDER))
    return ", ".join(f"{t} {counter[t]}" for t in teams) if teams else "none"


def compute(cfg, args):
    today = ft.today(cfg)
    start = today - dt.timedelta(days=args.days - 1)
    data = {k: ft.load(k, cfg) for k in KEYS}
    missing = [k for k, d in data.items() if ft.no_data(d)]
    facts = {"mgr.window": f"{start} to {today}"}
    nd = ft.no_data_text

    esc = data["incidents.escalations"]
    if ft.no_data(esc):
        for k in ("mgr.escalations", "mgr.escalations-p1", "mgr.escalations-by-team", "mgr.escalations-open"):
            facts[k] = nd("incidents.escalations")
    else:
        inwin = [e for e in esc["escalations"] if start <= ft.as_date(e["created"]) <= today]
        facts["mgr.escalations"] = len(inwin)
        facts["mgr.escalations-p1"] = sum(1 for e in inwin if e["priority"] == "P1")
        facts["mgr.escalations-by-team"] = per_team(Counter(e["team"] for e in inwin))
        facts["mgr.escalations-open"] = sum(1 for e in esc["escalations"] if not e.get("resolved"))

    sup = data["support.tickets"]
    if ft.no_data(sup):
        for k in ("mgr.support-open", "mgr.support-rising", "mgr.quick-wins"):
            facts[k] = nd("support.tickets")
    else:
        facts["mgr.support-open"] = sup.get("backlog_total_open")
        facts["mgr.support-rising"] = ft.keys_list(c["id"] for c in sup["clusters"] if c.get("trend") == "rising")
        facts["mgr.quick-wins"] = ft.keys_list(
            c["id"] for c in sup["clusters"]
            if c.get("est_fix_effort") == "S" and str(c.get("already_addressed", "")).startswith("No"))

    okrs = data["okrs"]
    facts["mgr.krs-at-risk-or-behind"] = nd("okrs") if ft.no_data(okrs) else sum(
        1 for o in okrs["objectives"] for kr in o["key_results"]
        if kr.get("status") in ("at-risk", "behind", "off-track"))
    risks = data["risks.register"]
    facts["mgr.risks-open"] = nd("risks.register") if ft.no_data(risks) else sum(
        1 for r in risks["risks"] if str(r.get("status", "")).startswith("open"))
    ven = data["vendors.vendors"]
    if ft.no_data(ven):
        facts["mgr.vendor-notices"] = nd("vendors.vendors")
    else:
        horizon = today + dt.timedelta(days=args.days)
        due = sorted((v["notice_deadline"], v["name"]) for v in ven["vendors"]
                     if v.get("notice_deadline") and today <= ft.as_date(v["notice_deadline"]) <= horizon)
        facts["mgr.vendor-notices"] = ft.keys_list(f"{n} {d}" for d, n in due)

    tix, org = data["work.tickets"], data["org"]
    if ft.no_data(tix) or ft.no_data(org) or ft.no_data(esc):
        why = nd(next(k for k in ("work.tickets", "org", "incidents.escalations") if ft.no_data(data[k])))
        facts["mgr.last-sprint"] = facts["mgr.escalation-share"] = facts["mgr.escalation-share-by-team"] = why
    else:
        done_sprints = [s for s in org.get("sprints") or [] if ft.as_date(s["end"]) < today]
        if not done_sprints:
            why = f"no finished sprint before {today}"
            facts["mgr.last-sprint"] = facts["mgr.escalation-share"] = facts["mgr.escalation-share-by-team"] = why
        else:
            s = max(done_sprints, key=lambda x: x["end"])
            s0, s1 = ft.as_date(s["start"]), ft.as_date(s["end"])
            linked = {k for e in esc["escalations"] for k in e.get("linked", [])}
            done, escp = Counter(), Counter()
            for t in tix["tickets"]:
                if t["status_category"] == "done" and t.get("resolved") and s0 <= ft.as_date(t["resolved"]) <= s1:
                    pts = t.get("story_points") or 0
                    done[t["team"]] += pts
                    if t["key"] in linked:
                        escp[t["team"]] += pts
            share = {team: ft.pct(escp[team], done[team]) for team in done}
            facts["mgr.last-sprint"] = s["id"]
            facts["mgr.escalation-share"] = ft.pct(sum(escp.values()), sum(done.values()))
            facts["mgr.escalation-share-by-team"] = per_team(Counter({k: f"{v}%" for k, v in share.items()}))
    if ft.no_data(tix):
        facts["mgr.stuck-tickets"] = nd("work.tickets")
    else:
        facts["mgr.stuck-tickets"] = sum(
            1 for t in tix["tickets"]
            if t["status_category"] == "in-progress" and t.get("time_in_status", {}).get(t["status"], 0) > STUCK_DAYS)
    rota = data["incidents.oncall-rota"]
    if ft.no_data(rota):
        facts["mgr.oncall-unassigned-weeks"] = facts["mgr.oncall-thin-pools"] = nd("incidents.oncall-rota")
    else:
        facts["mgr.oncall-unassigned-weeks"] = ft.keys_list(w["week_of"] for w in rota["rota"] if not w.get("squad"))
        facts["mgr.oncall-thin-pools"] = ft.keys_list(k for k, p in rota.get("pools", {}).items()
                                                      if p.get("healthy") is False)
    return {"as_of": str(today), "window_days": args.days, "no_data": missing, "facts": facts}


def render(res):
    print(f"Manager insights — {res['facts']['mgr.window']} ({res['window_days']} days)")
    for k in res["no_data"]:
        print(ft.no_data_text(k))


def add_args(ap):
    ap.add_argument("--days", type=int, default=30, help="window length in days (default 30)")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render, add_args=add_args))
