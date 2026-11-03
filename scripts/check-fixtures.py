#!/usr/bin/env python3
"""Check that the summary numbers in mock-data/ match the detailed rows.

The fixtures state many totals twice: once as detail rows and once as a summary
field or a number in a note. When someone edits one and not the other, every
skill that reads the summary quotes a wrong number. This script recomputes each
summary from its rows and reports any mismatch.

Usage:
    python scripts/check-fixtures.py            # check ./mock-data
    python scripts/check-fixtures.py --data DIR # check another fixture folder
    python scripts/check-fixtures.py --strict   # warnings also fail the run
    python scripts/check-fixtures.py --verbose  # print passing checks too

Exit code: 0 if every check passes, 1 if any check fails (or, with --strict,
if anything warns), 2 if a fixture file is missing or is not valid JSON.

Standard library only.
"""

import argparse
import datetime as dt
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

TODAY = dt.date(2026, 9, 1)  # "today" for the fixtures, per mock-data/README.md
SPRINTS_PER_QUARTER = 6
WEEKS_PER_MONTH = 52 / 12


class FixtureError(Exception):
    """A fixture file is missing or unreadable — nothing else can be trusted."""


class Checker:
    def __init__(self, data_dir, verbose=False):
        self.data = Path(data_dir)
        self.verbose = verbose
        self.failures = []
        self.warnings = []
        self.passed = 0
        self._cache = {}

    # -- loading ---------------------------------------------------------
    def json(self, rel):
        if rel not in self._cache:
            path = self.data / rel
            try:
                with open(path, encoding="utf-8") as f:
                    self._cache[rel] = json.load(f)
            except FileNotFoundError:
                raise FixtureError(f"missing fixture: {path}")
            except json.JSONDecodeError as e:
                raise FixtureError(f"invalid JSON in {path}: {e}")
        return self._cache[rel]

    def frontmatter(self, rel):
        """Parse the simple `key: value` YAML frontmatter used in leads/*.md."""
        path = self.data / rel
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise FixtureError(f"missing fixture: {path}")
        m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
        if not m:
            raise FixtureError(f"no frontmatter in {path}")
        out = {}
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip('"')
        return out

    # -- recording -------------------------------------------------------
    def check(self, where, what, actual, expected, tol=0):
        """Record a pass/fail. `actual` is what the fixture states; `expected`
        is what the detail rows give."""
        if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
            ok = abs(actual - expected) <= tol
        else:
            ok = actual == expected
        if ok:
            self.passed += 1
            if self.verbose:
                print(f"  ok    {where}: {what}")
        else:
            self.failures.append(f"{where}: {what} -- fixture says {actual!r}, rows give {expected!r}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------
def pct(numer, denom):
    return 100.0 * numer / denom


def rnd(x, places=0):
    """Round half away from zero, the way the fixtures round (82.5 -> 83).
    Python's round() rounds half to even (82.5 -> 82), which would report
    false mismatches."""
    value = Decimal(str(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return float(value) if places else int(value)


def years_from_text(text):
    """'4 years 6 months' -> 4.5, '3 months' -> 0.25, '5 years' -> 5.0"""
    years = re.search(r"(\d+(?:\.\d+)?)\s*year", text)
    months = re.search(r"(\d+)\s*month", text)
    if not years and not months:
        raise ValueError(f"cannot read a tenure from {text!r}")
    return (float(years.group(1)) if years else 0.0) + (int(months.group(1)) / 12 if months else 0.0)


def tenure_band(years):
    if years < 1:
        return "under_1yr"
    if years < 3:
        return "1_to_3yr"
    if years < 5:
        return "3_to_5yr"
    return "5yr_plus"


def lead_ids(c):
    return sorted(p.stem for p in (c.data / "leads").glob("*.md"))


# ----------------------------------------------------------------------
# checks
# ----------------------------------------------------------------------
def check_org(c):
    org = c.json("org.json")
    squads = org["squads"]
    f = "org.json"
    for s in squads:
        c.check(f, f"{s['id']} headcount = engineers + 1 lead", s["headcount"], s["engineers"] + 1)
        c.check(f, f"{s['id']} lead_span = engineers", s["lead_span"], s["engineers"])
    t = org["totals"]
    c.check(f, "totals.engineering_headcount", t["engineering_headcount"], sum(s["headcount"] for s in squads))
    monthly = sum(s["monthly_people_cost_usd"] for s in squads)
    c.check(f, "totals.monthly_people_cost_usd", t["monthly_people_cost_usd"], monthly)
    c.check(f, "totals.annualised_people_cost_usd", t["annualised_people_cost_usd"], monthly * 12)


def check_dependency_edges(c):
    """Every `depends_on` edge must have a mirror `consumed_by` edge on the
    other squad (same via + mode), and the friction edges must match the
    service map's cross_team_edges."""
    org = c.json("org.json")
    f = "org.json"
    out_edges, in_edges = {}, {}
    for s in org["squads"]:
        for e in s.get("depends_on", []):
            out_edges[(s["id"], e["squad"], e["via"])] = e
        for e in s.get("consumed_by", []):
            # consumed_by on X from Y  ==  Y depends_on X
            in_edges[(e["squad"], s["id"], e["via"])] = e

    def health_word(e):
        return e["health"].split()[0].strip("—").lower()

    for key in sorted(set(out_edges) | set(in_edges)):
        frm, to, via = key
        label = f"edge {frm} -> {to} via {via}"
        if key not in in_edges:
            c.check(f, f"{label} mirrored in {to}.consumed_by", "missing", "present")
            continue
        if key not in out_edges:
            c.check(f, f"{label} mirrored in {frm}.depends_on", "missing", "present")
            continue
        c.check(f, f"{label} mode matches both sides", in_edges[key]["mode"], out_edges[key]["mode"])
        c.check(f, f"{label} health matches both sides", health_word(in_edges[key]), health_word(out_edges[key]))
        c.passed += 1  # the mirror itself

    friction_org = {k for k, e in out_edges.items() if health_word(e) == "friction"}
    sm = c.json("architecture/service-map.json")
    friction_map = {(e["from"], e["to"], e["via"]) for e in sm["cross_team_edges"]}
    c.check("org.json vs architecture/service-map.json", "friction edges (from, to, via)",
            sorted(friction_org), sorted(friction_map))


def check_engineers(c):
    eng = c.json("career/engineers.json")
    org = c.json("org.json")
    rows = eng["engineers"]
    f = "career/engineers.json"
    summ = eng["summary"]
    c.check(f, "summary.headcount", summ["headcount"], len(rows))
    for level in ("E2", "E3", "E4", "E5"):
        c.check(f, f"summary.by_level.{level}", summ["by_level"].get(level, 0),
                sum(1 for r in rows if r["level"] == level))
    c.check(f, "summary.promotion_ready_now", sorted(summ["promotion_ready_now"]),
            sorted(r["id"] for r in rows if r["promotion_readiness"] == "ready now"))
    c.check(f, "summary.high_flight_risk", sorted(summ["high_flight_risk"]),
            sorted(r["id"] for r in rows if r["flight_risk"] == "high"))
    ids = [r["id"] for r in rows]
    c.check(f, "engineer ids are unique", len(ids), len(set(ids)))
    for s in org["squads"]:
        c.check(f"{f} vs org.json", f"{s['id']} engineer count",
                sum(1 for r in rows if r["squad"] == s["id"]), s["engineers"])
    c.check(f"{f} vs org.json", "total engineers", len(rows), sum(s["engineers"] for s in org["squads"]))


def check_tenure_and_attrition(c):
    ret = c.json("career/retention-signals.json")
    eng = c.json("career/engineers.json")["engineers"]
    org = c.json("org.json")
    f = "career/retention-signals.json"
    tenures = [r["tenure_years"] for r in eng]
    for lid in lead_ids(c):
        fm = c.frontmatter(f"leads/{lid}.md")
        tenures.append(years_from_text(fm["tenure_at_company"]))
    bands = {"under_1yr": 0, "1_to_3yr": 0, "3_to_5yr": 0, "5yr_plus": 0}
    for y in tenures:
        bands[tenure_band(y)] += 1
    td = ret["tenure_distribution"]
    for band, n in bands.items():
        c.check(f, f"tenure_distribution.{band}", td[band], n)
    c.check(f, "tenure bands add up to department headcount",
            sum(td[b] for b in bands), org["totals"]["engineering_headcount"])

    a = ret["attrition_ytd"]
    c.check(f, "attrition_ytd regretted + non_regretted = departures",
            a["regretted"] + a["non_regretted"], a["departures"])
    as_of = dt.date.fromisoformat(ret["as_of"])
    months_elapsed = as_of.month - 1 if as_of.day == 1 else as_of.month  # whole months Jan..as_of
    annualised = pct(a["departures"] * 12 / months_elapsed, org["totals"]["engineering_headcount"])
    c.check(f, f"attrition_ytd.annualised_rate_pct ({a['departures']} leavers over {months_elapsed} months)",
            a["annualised_rate_pct"], rnd(annualised), tol=1)

    # watch list ratings must match the roster
    by_id = {r["id"]: r for r in eng}
    watched = {w["person"]: w for w in ret["watch_list"]}
    for r in eng:
        if r["flight_risk"] in ("medium", "high"):
            c.check(f"{f} vs career/engineers.json", f"{r['id']} ({r['flight_risk']} flight risk) is on the watch list",
                    r["id"] in watched, True)
    for pid, w in watched.items():
        if w["role"] == "engineer":
            c.check(f"{f} vs career/engineers.json", f"{pid} flight_risk", w["flight_risk"],
                    by_id[pid]["flight_risk"] if pid in by_id else "not on roster")
    levels = c.json("career/lead-levels.json")["leads"]
    for lid, lv in levels.items():
        rating = lv["retention_risk"].split()[0]
        if rating in ("medium", "high") and lid not in watched:
            c.warn(f, f"lead {lid} has retention_risk '{rating}' in lead-levels.json but is not on the watch list")


def check_leads(c):
    levels = c.json("career/lead-levels.json")["leads"]
    org = c.json("org.json")
    files = lead_ids(c)
    c.check("career/lead-levels.json vs leads/", "lead ids", sorted(levels), files)
    c.check("org.json vs leads/", "squad leads", sorted(s["lead"] for s in org["squads"]), files)


def check_capacity_and_demand(c):
    cap = c.json("planning/capacity.json")
    org = c.json("org.json")
    eng_by_squad = {s["id"]: s["engineers"] for s in org["squads"]}
    f = "planning/capacity.json"
    total_net = 0
    for sid, s in cap["squads"].items():
        c.check(f"{f} vs org.json", f"{sid} engineers", s["engineers"], eng_by_squad.get(sid))
        c.check(f, f"{sid} gross = engineers x {SPRINTS_PER_QUARTER} sprints",
                s["gross_sprints_per_quarter"], s["engineers"] * SPRINTS_PER_QUARTER)
        c.check(f, f"{sid} net = gross - draws", s["net_feature_sprints"],
                s["gross_sprints_per_quarter"] - sum(s["draws"].values()))
        c.check(f, f"{sid} allocation adds to 100%", sum(s["current_allocation_pct"].values()), 100)
        total_net += s["net_feature_sprints"]
    tot = cap["totals"]
    c.check(f, "totals.net_feature_sprints_available", tot["net_feature_sprints_available"], total_net)
    debt_adj = total_net * (1 - cap["debt_allocation_target_pct"] / 100)
    m = re.search(r"=\s*~?(\d+)", tot["if_debt_target_honoured"])
    if m:
        c.check(f, "totals.if_debt_target_honoured (debt-adjusted capacity)", int(m.group(1)), rnd(debt_adj))

    rc = c.json("planning/roadmap-candidates.json")
    f2 = "planning/roadmap-candidates.json"
    tiers = {"must-do": 0, "should-do": 0, "nice-to-have": 0}
    for cand in rc["candidates"]:
        tiers[cand["priority"]] += cand["size_sprints"]
    ds = rc["demand_summary"]
    c.check(f2, "demand_summary.must_do_sprints", ds["must_do_sprints"], tiers["must-do"])
    c.check(f2, "demand_summary.should_do_sprints", ds["should_do_sprints"], tiers["should-do"])
    c.check(f2, "demand_summary.nice_to_have_sprints", ds["nice_to_have_sprints"], tiers["nice-to-have"])
    total = sum(tiers.values())
    c.check(f2, "demand_summary.total_sprints", ds["total_sprints"], total)
    m = re.search(r"(\d+)\)", tot["note"])
    if m:
        c.check(f"{f} totals.note", "quoted demand", int(m.group(1)), total)
    ratio = rnd(total / debt_adj, 1)
    for where, text in ((f"{f2} demand_summary.note", ds["note"]),
                        ("hiring/pipeline.json fy27_headcount_ask.rationale",
                         c.json("hiring/pipeline.json")["fy27_headcount_ask"]["rationale"])):
        m = re.search(r"(\d+(?:\.\d+)?)x", text)
        if m:
            c.check(where, "demand / debt-adjusted capacity ratio", float(m.group(1)), ratio)


def check_tech_debt(c):
    td = c.json("quality/tech-debt.json")["investment_ratio"]
    cap = c.json("planning/capacity.json")["squads"]
    org = c.json("org.json")
    eng = {s["id"]: s["engineers"] for s in org["squads"]}
    f = "quality/tech-debt.json"
    for sid, v in td["by_squad_pct"].items():
        c.check(f"{f} vs planning/capacity.json", f"{sid} debt %", v, cap[sid]["current_allocation_pct"]["debt"])
    weighted = sum(td["by_squad_pct"][s] * eng[s] for s in eng) / sum(eng.values())
    c.check(f, "investment_ratio.actual_last_quarter_pct (engineer-weighted)",
            td["actual_last_quarter_pct"], rnd(weighted))
    c.check(f"{f} vs planning/capacity.json", "target_pct", td["target_pct"],
            c.json("planning/capacity.json")["debt_allocation_target_pct"])


def check_cloud_spend(c):
    cs = c.json("finops/cloud-spend.json")
    f = "finops/cloud-spend.json"
    for m in cs["months"]:
        mo = m["month"]
        c.check(f, f"{mo} actual_usd = sum of by_squad", m["actual_usd"], sum(m["by_squad"].values()))
        c.check(f, f"{mo} actual_usd = sum of by_service", m["actual_usd"], sum(m["by_service"].values()))
        c.check(f, f"{mo} budget = monthly_budget_usd", m["budget_usd"], cs["monthly_budget_usd"])
        c.check(f, f"{mo} variance_pct", m["variance_pct"],
                rnd(pct(m["actual_usd"] - m["budget_usd"], m["budget_usd"])))
    y = cs["ytd"]
    start, end = (int(p.split("-")[1]) for p in y["period"].split(" to "))
    c.check(f, "ytd.budget_usd = months in period x monthly budget",
            y["budget_usd"], (end - start + 1) * cs["monthly_budget_usd"])
    c.check(f, "ytd.variance_pct", y["variance_pct"], rnd(pct(y["actual_usd"] - y["budget_usd"], y["budget_usd"])))
    # the months on file must not exceed the YTD figure
    detail = sum(m["actual_usd"] for m in cs["months"])
    if detail > y["actual_usd"]:
        c.check(f, "ytd.actual_usd >= sum of listed months", y["actual_usd"], f">= {detail}")
    # "Jan-Apr ran ~N% under" — the months not listed are YTD minus the listed ones
    m = re.search(r"Jan-Apr ran ~(\d+)% under", y["note"])
    if m:
        unlisted_months = (end - start + 1) - len(cs["months"])
        unlisted_actual = y["actual_usd"] - detail
        unlisted_budget = unlisted_months * cs["monthly_budget_usd"]
        c.check(f, "ytd.note 'Jan-Apr ran ~N% under'", int(m.group(1)),
                rnd(pct(unlisted_budget - unlisted_actual, unlisted_budget)), tol=1)

    ue = c.json("finops/unit-economics.json")
    f2 = "finops/unit-economics.json"
    spend = {m["month"]: m["actual_usd"] for m in cs["months"]}
    for m in ue["months"]:
        mo = m["month"]
        c.check(f"{f2} vs {f}", f"{mo} cloud_cost_usd", m["cloud_cost_usd"], spend.get(mo))
        c.check(f2, f"{mo} cost_per_transaction_usd", m["cost_per_transaction_usd"],
                rnd(m["cloud_cost_usd"] / m["transactions"], 4), tol=0.00005)
        c.check(f2, f"{mo} cost_per_active_customer_usd", m["cost_per_active_customer_usd"],
                rnd(m["cloud_cost_usd"] / m["active_customers"], 2), tol=0.005)


def recoverable(item):
    """Recoverable $/month for a waste item: the '~$Nk/month recovered' figure
    in its fix text, or the whole line if the fix removes it outright."""
    m = re.search(r"~\$(\d+(?:\.\d+)?)(k?)/month recovered", item["fix"])
    if m:
        return float(m.group(1)) * (1000 if m.group(2) else 1)
    return item["monthly_usd"]


def check_waste(c):
    w = c.json("finops/waste.json")
    cs = c.json("finops/cloud-spend.json")
    f = "finops/waste.json"
    c.check(f, "total_monthly_waste_usd", w["total_monthly_waste_usd"], sum(i["monthly_usd"] for i in w["items"]))
    rec = sum(recoverable(i) for i in w["items"])
    c.check(f, "recoverable_monthly_usd (from each item's fix text)", w["recoverable_monthly_usd"], rec)
    latest = cs["months"][-1]
    m = re.search(r"from ~(\d+)% to ~(\d+)% over budget", w["note"])
    if m:
        c.check(f, "note: latest month % over budget before cleanup", int(m.group(1)), latest["variance_pct"])
        after = pct(latest["actual_usd"] - rec - latest["budget_usd"], latest["budget_usd"])
        c.check(f, "note: % over budget after recovering the waste", int(m.group(2)), rnd(after))


def check_okrs(c):
    """Recompute metric-backed KR `current` values from the metric fixtures."""
    okrs = c.json("okrs/okrs.json")
    kr = {k["id"]: k for o in okrs["objectives"] for k in o["key_results"]}
    org = c.json("org.json")
    hc = {s["id"]: s["headcount"] for s in org["squads"]}
    dora = c.json("metrics/dora.json")["squads"]
    flow = c.json("metrics/flow.json")["squads"]
    f = "okrs/okrs.json"

    def latest(rows):
        return rows[-1]

    def weighted(metric):
        return sum(latest(dora[s])[metric] * hc[s] for s in hc) / sum(hc.values())

    if "O2-KR1" in kr:
        planned = sum(latest(flow[s])["planned_items"] for s in flow)
        done = sum(latest(flow[s])["completed_items"] for s in flow)
        c.check(f, "O2-KR1 current (planned-weighted say/do, latest sprint)", kr["O2-KR1"]["current"],
                rnd(pct(done, planned)))
    if "O2-KR2" in kr:
        c.check(f, "O2-KR2 current (headcount-weighted CFR, latest sprint)", kr["O2-KR2"]["current"],
                rnd(weighted("change_failure_rate_pct")))
    if "O2-KR3" in kr:
        c.check(f, "O2-KR3 current (headcount-weighted lead time, latest sprint)", kr["O2-KR3"]["current"],
                rnd(weighted("lead_time_hours")))
    ue = c.json("finops/unit-economics.json")["months"]
    if "O3-KR1" in kr:
        c.check(f, "O3-KR1 current (latest cost per transaction)", kr["O3-KR1"]["current"],
                ue[-1]["cost_per_transaction_usd"], tol=0.00005)
    cs = c.json("finops/cloud-spend.json")["months"]
    if "O3-KR2" in kr:
        c.check(f, "O3-KR2 current (latest month % over budget)", kr["O3-KR2"]["current"], cs[-1]["variance_pct"])
    commits = {x["id"]: x for x in c.json("finops/commitments.json")["commitments"]}
    if "O3-KR3" in kr and "compute-sp-1yr" in commits:
        c.check(f, "O3-KR3 current (compute Savings Plan coverage)", kr["O3-KR3"]["current"],
                commits["compute-sp-1yr"]["coverage_pct"])


def check_support(c):
    t = c.json("support/tickets.json")
    f = "support/tickets.json"
    c.check(f, "backlog_total_open = sum of cluster counts", t["backlog_total_open"],
            sum(cl["count"] for cl in t["clusters"]))
    for cl in t["clusters"]:
        c.check(f, f"{cl['id']} count = sum of customer_tiers", cl["count"], sum(cl["customer_tiers"].values()))
        unknown = set(cl["customer_tiers"]) - set(t["tier_weights"])
        if unknown:
            c.check(f, f"{cl['id']} tiers have weights", sorted(unknown), [])
        if cl["severity"] not in t["severity_weights"]:
            c.check(f, f"{cl['id']} severity has a weight", cl["severity"], "one of " + ",".join(t["severity_weights"]))


def check_risks(c):
    r = c.json("risks/register.json")
    for risk in r["risks"]:
        c.check("risks/register.json", f"{risk['id']} exposure = likelihood x impact",
                risk["exposure"], risk["likelihood"] * risk["impact"])


def check_knowledge(c):
    k = c.json("knowledge/ownership.json")
    f = "knowledge/ownership.json"
    systems = k["systems"]
    for s in systems:
        c.check(f, f"{s['id']} bus_factor = number of primary owners", s["bus_factor"], len(s["primary"]))
    summ = k["summary"]
    c.check(f, "summary.critical_or_high_systems", summ["critical_or_high_systems"],
            sum(1 for s in systems if s["criticality"] in ("critical", "high")))
    c.check(f, "summary.bus_factor_1", sorted(summ["bus_factor_1"]),
            sorted(s["id"] for s in systems if s["bus_factor"] == 1))
    sm = {s["id"]: s for s in c.json("architecture/service-map.json")["services"]}
    for s in systems:
        if s["id"] in sm:
            c.check(f"{f} vs architecture/service-map.json", f"{s['id']} bus_factor",
                    sm[s["id"]]["bus_factor"], s["bus_factor"])
            sole = sm[s["id"]]["sole_technical_owner"]
            expected_sole = s["primary"][0] if len(s["primary"]) == 1 else None
            c.check(f"{f} vs architecture/service-map.json", f"{s['id']} sole_technical_owner", sole, expected_sole)
    # every person named must exist
    people = {r["id"] for r in c.json("career/engineers.json")["engineers"]} | set(lead_ids(c))
    for s in systems:
        for p in s["primary"] + s["secondary"]:
            if p not in people:
                c.check(f, f"{s['id']} owner id '{p}' exists in engineers.json or leads/", False, True)


def check_vendors(c):
    v = c.json("vendors/vendors.json")["vendors"]
    hist = c.json("vendors/usage-history.json")["vendors"]
    f = "vendors/vendors.json"
    for x in v:
        renew = dt.date.fromisoformat(x["renewal_date"])
        c.check(f, f"{x['id']} notice_deadline = renewal_date - notice_period_days",
                x["notice_deadline"], (renew - dt.timedelta(days=x["notice_period_days"])).isoformat())
        if x["seats_licensed"]:
            c.check(f, f"{x['id']} utilization_pct = active / licensed", x["utilization_pct"],
                    rnd(pct(x["seats_active"], x["seats_licensed"])))
            h = hist.get(x["id"])
            if h and "active_seats" in h:
                last = h["active_seats"][max(h["active_seats"])]
                c.check(f"{f} vs vendors/usage-history.json", f"{x['id']} latest active seats", x["seats_active"], last)
                c.check(f"{f} vs vendors/usage-history.json", f"{x['id']} licensed seats",
                        x["seats_licensed"], h["licensed_seats"])
    by_id = {x["id"]: x for x in v}
    cal = c.json("calendar/business-events.json")["events"]
    for e in cal:
        if e["id"].endswith("-notice"):
            vid = e["id"][: -len("-notice")]
            if vid in by_id:
                c.check(f"calendar/business-events.json vs {f}", f"{e['id']} date",
                        e["date"], by_id[vid]["notice_deadline"])


def check_oncall(c):
    rota = c.json("incidents/oncall-rota.json")
    org = c.json("org.json")
    f = "incidents/oncall-rota.json"
    for s in org["squads"]:
        pool = rota["pools"][s["id"]]
        c.check(f, f"{s['id']} pool size = number of responders", pool["size"], len(pool["responders"]))
        c.check(f, f"{s['id']} healthy = size >= 4", pool["healthy"], len(pool["responders"]) >= 4)
        c.check(f"{f} vs org.json", f"{s['id']} responders", sorted(pool["responders"]), sorted(s["oncall_pool"]))


def check_quality(c):
    q = c.json("quality/quality-signals.json")
    f = "quality/quality-signals.json"
    rs = q["escaped_defect_root_stage"]
    for sid, rows in q["squads"].items():
        stages = {k: v for k, v in rs[sid].items() if isinstance(v, (int, float))}
        c.check(f, f"{sid} latest-sprint escaped_defects = sum of escaped_defect_root_stage",
                rows[-1]["escaped_defects"], sum(stages.values()))


def check_hiring(c):
    h = c.json("hiring/pipeline.json")
    f = "hiring/pipeline.json"
    for r in h["open_reqs"]:
        p = r["pipeline"]
        stages = [p["sourced"], p["phone_screen"], p["onsite"], p["offer"]]
        c.check(f, f"{r['id']} funnel never grows stage to stage",
                stages == sorted(stages, reverse=True), True)
    ask = h["fy27_headcount_ask"]
    m = re.search(r"(\d+) to clear the current open reqs.*?(\d+) for FY27", ask["rationale"])
    if m:
        c.check(f, "fy27_headcount_ask: open-req part = number of open reqs", int(m.group(1)), len(h["open_reqs"]))
        c.check(f, "fy27_headcount_ask.requested = backfills + roadmap hires",
                ask["requested"], int(m.group(1)) + int(m.group(2)))


def check_meetings(c):
    """Marc's recurring hours/week, rebuilt from meeting cadences and the
    lead profiles' 1:1 cadence, against the number quoted in observations."""
    mt = c.json("meetings.json")
    per_week = {"daily": 5, "weekly": 1, "fortnightly": 0.5, "monthly": 1 / WEEKS_PER_MONTH}
    minutes = 0.0
    for m in mt["meetings"]:
        if not m["marc_attends"]:
            continue
        if m["id"] == "weekly-1-1s":
            for lid in lead_ids(c):
                cad = c.frontmatter(f"leads/{lid}.md")["one_on_one_cadence"]
                freq = per_week["fortnightly"] if cad.startswith("fortnightly") else per_week["weekly"]
                minutes += freq * int(re.search(r"(\d+)\s*min", cad).group(1))
            continue
        cadence = m["cadence"].split()[0]
        minutes += per_week[cadence] * m["duration_min"]
    hours = minutes / 60
    for obs in mt["observations"]:
        m = re.search(r"recurring scheduled load is ~(\d+(?:\.\d+)?) hours/week", obs)
        if m:
            c.check("meetings.json", "observations: Marc's recurring hours/week", float(m.group(1)),
                    rnd(hours, 1), tol=0.5)


def check_initiative(c):
    ini = c.json("initiatives/unified-checkout.json")
    f = "initiatives/unified-checkout.json"
    ms = {m["id"]: m for m in ini["milestones"]}
    on_cp = sorted(m["id"] for m in ini["milestones"] if m["on_critical_path"])
    cp = sorted(step.split(": ", 1)[-1] for step in ini["critical_path"])
    c.check(f, "critical_path list = milestones flagged on_critical_path", cp, on_cp)
    c.check(f, "launch date = ga-cutover current_due", ini["launch_commitment"]["date"],
            ms["ga-cutover"]["current_due"] if "ga-cutover" in ms else None)


def check_weekend_dates(c):
    """Deadlines that fall on a Saturday or Sunday are almost always a typo;
    the real deadline is the business day before. Warn, don't fail."""
    def scan(where, label, value):
        try:
            d = dt.date.fromisoformat(value)
        except (TypeError, ValueError):
            return
        if d.weekday() >= 5:
            c.warn(where, f"{label} {value} is a {d.strftime('%A')}")

    for s in c.json("org.json")["sprints"]:
        scan("org.json", f"sprint {s['id']} start", s["start"])
        scan("org.json", f"sprint {s['id']} end", s["end"])
    for v in c.json("vendors/vendors.json")["vendors"]:
        scan("vendors/vendors.json", f"{v['id']} notice_deadline", v["notice_deadline"])
    for e in c.json("calendar/business-events.json")["events"]:
        scan("calendar/business-events.json", e["id"], e["date"])
    for m in c.json("initiatives/unified-checkout.json")["milestones"]:
        scan("initiatives/unified-checkout.json", f"{m['id']} current_due", m["current_due"])
        scan("initiatives/unified-checkout.json", f"{m['id']} original_due", m["original_due"])
    for a in c.json("quality/adr-log.json")["adrs"]:
        if a.get("decision_needed_by"):
            scan("quality/adr-log.json", f"{a['id']} decision_needed_by", a["decision_needed_by"])
    for x in c.json("finops/commitments.json")["commitments"]:
        if x.get("decision_due"):
            scan("finops/commitments.json", f"{x['id']} decision_due", x["decision_due"])
    for r in c.json("risks/register.json")["risks"]:
        scan("risks/register.json", f"{r['id']} trigger_date", r["trigger_date"].split()[0])
    # Action tables in post-mortems and retros: any table cell that is a bare date.
    for folder, pattern in (("incidents", "INC-*.md"), ("retros", "*.md")):
        for p in sorted((c.data / folder).glob(pattern)):
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.startswith("|") and re.search(r"\d{4}-\d{2}-\d{2}", line):
                    cells = [x.strip() for x in line.strip("|").split("|")]
                    for cell in cells:
                        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", cell):
                            scan(f"{folder}/{p.name}", f"action '{cells[1][:40]}' due", cell)


CHECKS = [
    check_org, check_dependency_edges, check_engineers, check_leads, check_tenure_and_attrition,
    check_capacity_and_demand, check_tech_debt, check_cloud_spend, check_waste, check_okrs,
    check_support, check_risks, check_knowledge, check_vendors, check_oncall, check_quality,
    check_hiring, check_meetings, check_initiative, check_weekend_dates,
]


def main(argv=None):
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(root / "mock-data"), help="fixture folder (default: mock-data/)")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--verbose", "-v", action="store_true", help="print passing checks")
    args = ap.parse_args(argv)

    c = Checker(args.data, verbose=args.verbose)
    try:
        for fn in CHECKS:
            if args.verbose:
                print(fn.__name__)
            fn(c)
    except FixtureError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, ValueError) as e:
        print(f"ERROR fixture shape not as expected in {fn.__name__}: {e!r}", file=sys.stderr)
        return 2

    for w in c.warnings:
        print(f"WARN  {w}")
    for fl in c.failures:
        print(f"FAIL  {fl}")
    print(f"\n{c.passed} passed, {len(c.failures)} failed, {len(c.warnings)} warnings")
    if c.failures or (args.strict and c.warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
