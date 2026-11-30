#!/usr/bin/env python3
"""Customer impact: line up what shipped against support tickets and CSAT per product.

    python scripts/release-impact.py [--config PATH] [--json | --fact ID]

Reads `release.checklists` (releases and their dates), `code.pull-requests` (the
PRs each release shipped, and so the repos it touched), `support.trends` (weekly
tickets and CSAT per product, and which repos reach which product) and
`incidents.escalations` (escalations per product). Today is the config's `today`.

Every pairing is a correlation, not a cause: the script says when a product's
support signal moved around a release, never why. The test is fixed here, before
any data is read (the skill states the same test in its report first):

  event        a release that went live on or before today: every
               `release.checklists` release, plus every `release` a released PR
               names. A release dated after today is listed as not shipped.
  products     the `support.trends` products whose `repos` include a repo of a PR
               the release shipped; with no PR for it (or no PR source), the
               products whose `teams` include one of the release's teams
  release week the week (Monday start) holding the release date
  before       up to 3 weeks before the release week   (needs 2 or more)
  after        the release week and up to 2 weeks after (needs 1 or more; the
               data's last week is the limit)
  tickets      mean tickets per week, before vs after; change in % of before
  CSAT         satisfied share weighted by responses, before vs after; change in points
  escalations  `incidents.escalations` created in the before vs after days, for the
               product's `escalation_products`
  signal       "worse"   tickets up 25%+ or CSAT down 5+ points
               "better"  tickets down 25%+ or CSAT up 5+ points (and not worse)
               "no clear move" otherwise; "not enough data" when a window is short
  caveats      "already rising": before-window tickets rose every week, or the last
                  before week is 20%+ above the first (the trend started earlier)
               "short after-window": under 2 weeks after
               "overlaps <version>": another event touching the product shipped
                  inside the before or after days (the two can't be told apart)
               "reverted later: <repo>#<n>": a PR this release shipped was reverted
                  (a lead worth checking, not proof)

Facts (`--fact`):
    impact.events            events lined up (shipped releases)
    impact.event-ids         their versions, by date
    impact.not-shipped       releases dated after today, or "none"
    impact.pairings          event x product pairings
    impact.worse             pairings whose signal is worse
    impact.worse-pairings    which (`<version> / <product>`)
    impact.better            pairings whose signal is better
    impact.<version>.<product>.<field>   one pairing: tickets-before, tickets-after,
        tickets-change-pct, csat-before, csat-after, csat-change, escalations-before,
        escalations-after, signal, caveats

A key with no data is never 0: with `support.trends` missing every pairing fact reads
"no data for support.trends"; with `incidents.escalations` missing the escalation
facts read "no data for incidents.escalations"; with `code.pull-requests` missing,
events come from `release.checklists` only and products from teams (and the other
way round). Read-only. Standard library only.
"""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

BEFORE_WEEKS = 3
AFTER_WEEKS = 3          # the release week + 2
MIN_BEFORE = 2
MIN_AFTER = 1
TICKETS_MOVE_PCT = 25
CSAT_MOVE_POINTS = 5
RISING_PCT = 20
LABEL = "correlation, not cause"
CONFIRM = {
    "worse": "tickets that name the version or the changed feature; error or crash rate by version; "
             "the trend turning back when the change is reverted or rolled back",
    "better": "tickets about the fixed problem falling while others stay flat; the same move in the "
              "error rate the change targets",
    "no clear move": "nothing to confirm; a slow drift is checked against the whole series, not one release",
    "not enough data": "wait for two weeks of data after the release",
}
PAIR_FIELDS = ("tickets-before", "tickets-after", "tickets-change-pct", "csat-before", "csat-after", "csat-change",
               "escalations-before", "escalations-after", "signal", "caveats")


def monday(d):
    return d - dt.timedelta(days=d.weekday())


def ref(p):
    return f"{p.get('repo')}#{p.get('number')}"


def events_of(checklists, prs, today):
    """{version: {"date", "teams", "repos", "prs", "source"}} for every release, shipped or not."""
    ev = {}
    for r in (checklists or {}).get("releases") or []:
        ev[r["version"]] = {"version": r["version"], "date": r["date"], "teams": list(r.get("teams") or []),
                            "repos": [], "prs": [], "source": r.get("source")}
    for p in (prs or {}).get("pull_requests") or []:
        v = p.get("release")
        if not v or not p.get("merged"):
            continue
        e = ev.setdefault(v, {"version": v, "date": p.get("released"), "teams": [], "repos": [], "prs": [],
                              "source": "code.pull-requests"})
        e["date"] = e["date"] or p.get("released")
        if p.get("team") and p["team"] not in e["teams"]:
            e["teams"].append(p["team"])
        if p.get("repo") not in e["repos"]:
            e["repos"].append(p.get("repo"))
        e["prs"].append(p)
    shipped = sorted((e for e in ev.values() if e["date"] and ft.as_date(e["date"]) <= today),
                     key=lambda e: (e["date"], e["version"]))
    later = sorted((e for e in ev.values() if not e["date"] or ft.as_date(e["date"]) > today),
                   key=lambda e: (e["date"] or "9999", e["version"]))
    return shipped, later


def products_of(event, products):
    by_repo = [p["id"] for p in products if set(p.get("repos") or []) & set(event["repos"])]
    if by_repo:
        return by_repo
    return [p["id"] for p in products if set(p.get("teams") or []) & set(event["teams"])]


def weighted_csat(rows):
    n = sum(r.get("csat_responses") or 0 for r in rows)
    if not n:
        return None
    return round(sum(r["csat_pct"] * r["csat_responses"] for r in rows) / n, 1)


def mean(xs):
    return round(sum(xs) / len(xs), 1) if xs else None


def pairing(event, product, weekly, escs, shipped, last_week):
    week0 = monday(ft.as_date(event["date"]))
    series = {ft.as_date(r["week"]): r for r in weekly if r["product"] == product["id"]}
    before_weeks = [week0 - dt.timedelta(weeks=i) for i in range(BEFORE_WEEKS, 0, -1)]
    after_weeks = [week0 + dt.timedelta(weeks=i) for i in range(AFTER_WEEKS)]
    before = [series[w] for w in before_weeks if w in series]
    after = [series[w] for w in after_weeks if w in series and w <= last_week]
    b_span = (before_weeks[0], week0 - dt.timedelta(days=1))
    a_last = max((ft.as_date(r["week"]) for r in after), default=week0)
    a_span = (week0, a_last + dt.timedelta(days=6))
    out = {"version": event["version"], "date": event["date"], "product": product["id"],
           "before_weeks": [r["week"] for r in before], "after_weeks": [r["week"] for r in after],
           "label": LABEL}
    tb, ta = mean([r["tickets"] for r in before]), mean([r["tickets"] for r in after])
    cb, ca = weighted_csat(before), weighted_csat(after)
    out.update({"tickets_before": tb, "tickets_after": ta,
                "tickets_change_pct": round(100 * (ta - tb) / tb) if tb and ta is not None else None,
                "csat_before": cb, "csat_after": ca,
                "csat_change": round(ca - cb, 1) if ca is not None and cb is not None else None})
    if escs is None:
        out["escalations_before"] = out["escalations_after"] = None
    else:
        mine = [ft.as_date(e["created"]) for e in escs if e.get("product") in (product.get("escalation_products") or [])]
        out["escalations_before"] = sum(1 for d in mine if b_span[0] <= d <= b_span[1])
        out["escalations_after"] = sum(1 for d in mine if a_span[0] <= d <= a_span[1])
    if len(before) < MIN_BEFORE or len(after) < MIN_AFTER:
        signal = "not enough data"
    else:
        tc, cc = out["tickets_change_pct"], out["csat_change"]
        worse = (tc is not None and tc >= TICKETS_MOVE_PCT) or (cc is not None and cc <= -CSAT_MOVE_POINTS)
        better = (tc is not None and tc <= -TICKETS_MOVE_PCT) or (cc is not None and cc >= CSAT_MOVE_POINTS)
        signal = "worse" if worse else "better" if better else "no clear move"
    out["signal"] = signal
    caveats = []
    counts = [r["tickets"] for r in before]
    if len(counts) >= 2 and (all(b > a for a, b in zip(counts, counts[1:]))
                             or counts[-1] >= counts[0] * (1 + RISING_PCT / 100)):
        caveats.append("already rising")
    if signal != "not enough data" and len(after) < 2:
        caveats.append("short after-window")
    for other in shipped:
        if other["version"] == event["version"] or product["id"] not in other["products"]:
            continue
        d = ft.as_date(other["date"])
        if b_span[0] <= d <= a_span[1]:
            caveats.append(f"overlaps {other['version']}")
    for p in event["prs"]:
        if p.get("reverted_by") and p.get("repo") in (product.get("repos") or []):
            caveats.append(f"reverted later: {ref(p)}")
    out["caveats"] = caveats
    out["confirm"] = CONFIRM[signal]
    return out


def compute(cfg, args):
    rel, prs = ft.load("release.checklists", cfg), ft.load("code.pull-requests", cfg)
    trends, esc = ft.load("support.trends", cfg), ft.load("incidents.escalations", cfg)
    missing = [k for k, d in (("release.checklists", rel), ("code.pull-requests", prs), ("support.trends", trends),
                              ("incidents.escalations", esc)) if ft.no_data(d)]
    today = ft.today(cfg)
    shipped, later = events_of(None if "release.checklists" in missing else rel,
                               None if "code.pull-requests" in missing else prs, today)
    facts = {"impact.events": len(shipped), "impact.event-ids": ft.keys_list(e["version"] for e in shipped),
             "impact.not-shipped": ft.keys_list(e["version"] for e in later)}
    if "release.checklists" in missing and "code.pull-requests" in missing:
        for k in ("impact.events", "impact.event-ids", "impact.not-shipped"):
            facts[k] = "no data for release.checklists or code.pull-requests"
    res = {"as_of": today.isoformat(), "no_data": missing, "label": LABEL,
           "test": {"before_weeks": BEFORE_WEEKS, "after_weeks": AFTER_WEEKS, "tickets_move_pct": TICKETS_MOVE_PCT,
                    "csat_move_points": CSAT_MOVE_POINTS, "rising_pct": RISING_PCT},
           "events": [{k: e[k] for k in ("version", "date", "teams", "repos", "source")} for e in shipped],
           "not_shipped": [{"version": e["version"], "date": e["date"]} for e in later], "facts": facts}
    if "support.trends" in missing:
        nd = ft.no_data_text("support.trends")
        facts.update({"impact.pairings": nd, "impact.worse": nd, "impact.worse-pairings": nd, "impact.better": nd})
        res["no_data_prefix"] = {"impact.": nd}
        res["pairings"] = []
        return res
    products = trends.get("products") or []
    weekly = trends.get("weekly") or []
    last_week = max((ft.as_date(r["week"]) for r in weekly), default=monday(today))
    last_week = min(last_week, monday(today) - dt.timedelta(weeks=1))  # a week under way is not a full week
    for e in shipped:
        e["products"] = products_of(e, products)
        e_out = next(x for x in res["events"] if x["version"] == e["version"])
        e_out["products"] = e["products"]
    escs = None if "incidents.escalations" in missing else esc.get("escalations") or []
    pairs = [pairing(e, p, weekly, escs, shipped, last_week)
             for e in shipped for p in products if p["id"] in e["products"]]
    res["pairings"] = pairs
    worse = [p for p in pairs if p["signal"] == "worse"]
    facts.update({"impact.pairings": len(pairs), "impact.worse": len(worse),
                  "impact.worse-pairings": ft.keys_list(f"{p['version']} / {p['product']}" for p in worse),
                  "impact.better": sum(1 for p in pairs if p["signal"] == "better")})
    for p in pairs:
        base = f"impact.{p['version']}.{p['product']}"
        values = (p["tickets_before"], p["tickets_after"], p["tickets_change_pct"], p["csat_before"], p["csat_after"],
                  p["csat_change"], p["escalations_before"], p["escalations_after"], p["signal"],
                  "; ".join(p["caveats"]) or "none")
        for field, v in zip(PAIR_FIELDS, values):
            if field.startswith("escalations") and v is None:
                v = ft.no_data_text("incidents.escalations")
            facts[f"{base}.{field}"] = "none" if v is None else v
    return res


def render(res):
    print(f"Release impact - as of {res['as_of']} - every pairing is a {res['label']}")
    for k in res["no_data"]:
        print(ft.no_data_text(k))
    t = res["test"]
    print(f"Test: {t['before_weeks']} weeks before vs the release week + {t['after_weeks'] - 1}; worse/better at "
          f"tickets +/-{t['tickets_move_pct']}% or CSAT +/-{t['csat_move_points']} points")
    if res["not_shipped"]:
        print("Not shipped yet: " + ", ".join(f"{e['version']} ({e['date']})" for e in res["not_shipped"]))
    print()
    print(f"{'release':<26} {'date':<10} {'product':<11} {'tickets/wk':>13} {'chg':>6} {'CSAT':>11} {'chg':>6} "
          f"{'esc':>5}  signal / caveats")
    for p in res.get("pairings") or []:
        tk = f"{p['tickets_before']}->{p['tickets_after']}"
        cs = f"{p['csat_before']}->{p['csat_after']}"
        esc = "-" if p["escalations_before"] is None else f"{p['escalations_before']}->{p['escalations_after']}"
        chg = "-" if p["tickets_change_pct"] is None else f"{p['tickets_change_pct']:+d}%"
        cchg = "-" if p["csat_change"] is None else f"{p['csat_change']:+}"
        tail = p["signal"] + (f" ({'; '.join(p['caveats'])})" if p["caveats"] else "")
        print(f"{p['version']:<26} {p['date']:<10} {p['product']:<11} {tk:>13} {chg:>6} {cs:>11} {cchg:>6} "
              f"{esc:>5}  {tail}")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render))
