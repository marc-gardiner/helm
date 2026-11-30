#!/usr/bin/env python3
"""FinOps spend: actual vs budget, variance, spend by squad and service, run-rate, waste, commitments.

    python scripts/finops-spend.py [--config PATH] [--json | --fact ID]

Reads `finops.cloud-spend`, `finops.unit-economics`, `finops.waste`,
`finops.commitments`, `vendors.vendors` (contracts outside the cloud bill, and the
right-size of a vendor billed through it) and `org` (people cost and headcount, for
the total-cost-of-engineering context). Money is whole dollars, percentages one
decimal place, halves rounded away from zero; every figure is computed from the raw
numbers, never from a rounded figure in the source.

  month         the latest month in finops.cloud-spend `months` (the run-rate month);
                variance = actual - budget, % of budget; month-on-month against the
                month before; "since first" against the first month on file
  ytd           finops.cloud-spend `ytd`; the months of its period not listed in
                `months` are the earlier months (YTD actual minus the listed ones)
  squad/service the latest month's `by_squad` / `by_service`, against the first
                month on file (the mock budget is held at department level only)
  run-rate      the latest month x 12. FY projection: YTD actual + the run-rate for
                each month left in the fiscal year (the 12 months from the YTD
                period's start); "with lapse" adds each expiring commitment's lapse
                cost for the fiscal-year months after it expires
  unit          finops.unit-economics: cost per transaction and per active customer,
                first month vs latest, from the raw cost and volume
  waste         finops.waste items. Recoverable $/month: the item's
                `recoverable_monthly_usd`, else the "~$N(k)/month recovered" figure in
                its `fix`, else the whole line (the fix removes it outright) - the
                rule scripts/check-fixtures.py uses
  commitments   finops.commitments. Lapse cost = committed x d / (1 - d) at the stated
                `discount_vs_on_demand_pct` d (else the stated lapse_cost_monthly_usd).
                Saving against today's bill (the run-rate) counts only coverage the
                bill doesn't already have: (target - current coverage) x eligible x d;
                else the stated saving_vs_run_rate_monthly_usd; else, for a workload
                with no coverage at all, the "~$Nk/year" or "~$Nk/month" saving in its
                recommendation (all of it is against today's bill). Against on-demand
                = lapse cost + the run-rate saving
  optimization  every waste item plus each commitment gap (a workload with 0%
                coverage), ranked by recoverable / effort (low 1, medium 2, high 3; a
                commitment gap with no effort on file counts as low, assumed), ties
                in file order, waste first
  gap           what is left over budget in the latest month after, in order: the
                recoverable waste, each commitment's saving against today's bill,
                each right-size of a vendor billed through the cloud bill
  counted once  a vendor billed through the cloud bill (`billed_via` in
                vendors.vendors, `passthrough_lines` in finops.cloud-spend; Datawatch
                in the mock data) is inside the cloud total: it is left out of the
                vendor side of every total, and its right-size comes off the cloud
                line. A cloud-infrastructure contract (the cloud bill itself) is
                excluded from the vendor side too. Vendor cost is the engineering
                share (`engineering_share_pct`, default 100)

A key with no data: every fact that depends on it reads "no data for <key>", never 0.
Read-only. Standard library only.
"""

import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

CLOUD, UNIT, WASTE, COMMIT = "finops.cloud-spend", "finops.unit-economics", "finops.waste", "finops.commitments"
VENDORS, ORG = "vendors.vendors", "org"
KEYS = (CLOUD, UNIT, WASTE, COMMIT, VENDORS, ORG)
EFFORT = {"low": 1, "medium": 2, "high": 3}
EXCLUDED_CATEGORIES = {"cloud-infrastructure"}


def rnd(x, places=0):
    """x rounded half away from zero: an int for 0 places, else a float."""
    if x is None:
        return None
    q = Decimal(1).scaleb(-places)
    v = Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP)
    return int(v) if places == 0 else float(v)


def pct1(part, whole):
    """part / whole as a percentage, one decimal place, or None when whole is 0."""
    return rnd(100 * part / whole, 1) if whole else None


def slug(name):
    return "".join(ch if ch.isalnum() else "-" for ch in str(name).lower()).strip("-")


def month_add(ym, n):
    y, m = (int(p) for p in ym.split("-"))
    m += n
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"


def months_between(a, b):
    """Months from a to b inclusive (YYYY-MM)."""
    ya, ma = (int(p) for p in a.split("-"))
    yb, mb = (int(p) for p in b.split("-"))
    return (yb - ya) * 12 + (mb - ma) + 1


# ---- waste and commitments -------------------------------------------------------------

def recoverable(item):
    if item.get("recoverable_monthly_usd") is not None:
        return item["recoverable_monthly_usd"]
    m = re.search(r"~\$(\d+(?:\.\d+)?)(k?)/month recovered", str(item.get("fix") or ""))
    if m:
        return float(m.group(1)) * (1000 if m.group(2) else 1)
    return item["monthly_usd"]


def commitment_figures(c):
    """{lapse, run_rate, on_demand, basis} for one commitment, in $/month (None when not stated)."""
    d = c.get("discount_vs_on_demand_pct")
    d = d / 100 if d is not None else None
    committed, eligible = c.get("committed_monthly_usd") or 0, c.get("eligible_compute_monthly_usd") or 0
    cover, target = c.get("coverage_pct"), c.get("target_coverage_pct")
    lapse = committed * d / (1 - d) if d is not None and committed else c.get("lapse_cost_monthly_usd")
    if d is not None and target is not None and cover is not None:
        run_rate = max(target - cover, 0) / 100 * eligible * d
        basis = f"extra coverage {cover}% to {target}% x ${eligible:,} eligible x {c['discount_vs_on_demand_pct']}%"
    elif c.get("saving_vs_run_rate_monthly_usd") is not None:
        run_rate, basis = c["saving_vs_run_rate_monthly_usd"], "stated saving_vs_run_rate_monthly_usd"
    elif cover == 0 and eligible:
        run_rate, basis = None, None
        text = str(c.get("recommendation") or "")
        m = re.search(r"~\$(\d+(?:\.\d+)?)k/year", text)
        if m:
            run_rate, basis = float(m.group(1)) * 1000 / 12, "recommendation's ~$Nk/year / 12 (all on-demand today)"
        else:
            m = re.search(r"~\$(\d+(?:\.\d+)?)k/month", text)
            if m:
                run_rate, basis = float(m.group(1)) * 1000, "recommendation's ~$Nk/month (all on-demand today)"
    else:
        run_rate, basis = None, None
    on_demand = lapse + run_rate if lapse is not None and run_rate is not None else None
    return {"lapse": lapse, "run_rate": run_rate, "on_demand": on_demand, "basis": basis}


# ---- compute -----------------------------------------------------------------------------

def compute(cfg, args):
    data = {k: ft.load(k, cfg) for k in KEYS}
    missing = [k for k in KEYS if ft.no_data(data[k])]
    nd = {k: ft.no_data_text(k) for k in missing}

    def first_missing(*keys):
        return next((nd[k] for k in keys if k in nd), None)

    facts, res = {}, {"no_data": missing}
    spend = None if CLOUD in nd else data[CLOUD]
    unit = None if UNIT in nd else data[UNIT]
    waste = None if WASTE in nd else data[WASTE]
    commits = None if COMMIT in nd else data[COMMIT]
    vendors = None if VENDORS in nd else data[VENDORS]
    org = None if ORG in nd else data[ORG]

    # -- monthly actual vs budget --------------------------------------------------------
    cloud_ids = ["finops.as-of", "finops.month", "finops.actual", "finops.budget", "finops.variance",
                 "finops.variance-pct", "finops.mom-change", "finops.mom-change-pct", "finops.first-month",
                 "finops.change-since-first", "finops.change-since-first-pct",
                 "finops.ytd.period", "finops.ytd.actual", "finops.ytd.budget", "finops.ytd.variance",
                 "finops.ytd.variance-pct", "finops.ytd.earlier-months", "finops.ytd.earlier-actual",
                 "finops.ytd.earlier-budget", "finops.ytd.earlier-variance", "finops.ytd.earlier-variance-pct",
                 "finops.ytd.listed-actual", "finops.ytd.listed-variance", "finops.ytd.listed-variance-pct",
                 "finops.run-rate.monthly", "finops.run-rate.annual", "finops.fy.months-left", "finops.fy.budget",
                 "finops.fy.projection", "finops.fy.projection-variance", "finops.fy.projection-variance-pct"]
    latest = None
    if spend is None:
        facts.update({k: nd[CLOUD] for k in cloud_ids})
    else:
        months = sorted(spend.get("months") or [], key=lambda m: m["month"])
        if not months:
            raise ValueError(f"{CLOUD}: no months on file")
        first, latest = months[0], months[-1]
        prev = months[-2] if len(months) > 1 else None
        rows = []
        for i, m in enumerate(months):
            p = months[i - 1] if i else None
            var = m["actual_usd"] - m["budget_usd"]
            rows.append({"month": m["month"], "actual": m["actual_usd"], "budget": m["budget_usd"],
                         "variance": var, "variance_pct": pct1(var, m["budget_usd"]),
                         "mom_change": m["actual_usd"] - p["actual_usd"] if p else None,
                         "mom_pct": pct1(m["actual_usd"] - p["actual_usd"], p["actual_usd"]) if p else None})
        res["months"] = rows
        lr = rows[-1]
        since = latest["actual_usd"] - first["actual_usd"]
        facts.update({
            "finops.as-of": spend.get("as_of") or "no as_of in finops.cloud-spend",
            "finops.month": latest["month"],
            "finops.actual": latest["actual_usd"],
            "finops.budget": latest["budget_usd"],
            "finops.variance": lr["variance"],
            "finops.variance-pct": lr["variance_pct"],
            "finops.mom-change": lr["mom_change"] if prev else "no earlier month on file",
            "finops.mom-change-pct": lr["mom_pct"] if prev else "no earlier month on file",
            "finops.first-month": first["month"],
            "finops.change-since-first": since,
            "finops.change-since-first-pct": pct1(since, first["actual_usd"]),
        })
        for r in rows:
            k = f"finops.month.{r['month']}"
            facts[f"{k}.actual"] = r["actual"]
            facts[f"{k}.variance"] = r["variance"]
            facts[f"{k}.variance-pct"] = r["variance_pct"]
            if r["mom_change"] is not None:
                facts[f"{k}.mom-change"] = r["mom_change"]
                facts[f"{k}.mom-change-pct"] = r["mom_pct"]

        # YTD, the months before the ones on file, and the fiscal-year projection
        budget = spend.get("monthly_budget_usd", latest["budget_usd"])
        ytd = spend.get("ytd")
        run_rate = latest["actual_usd"]
        facts["finops.run-rate.monthly"] = run_rate
        facts["finops.run-rate.annual"] = run_rate * 12
        if not ytd:
            for k in cloud_ids:
                if k.startswith(("finops.ytd.", "finops.fy.")):
                    facts[k] = f"no ytd in {CLOUD}"
        else:
            start, end = (p.strip() for p in ytd["period"].split(" to "))
            listed = [m for m in months if start <= m["month"] <= end]
            listed_actual = sum(m["actual_usd"] for m in listed)
            listed_budget = sum(m["budget_usd"] for m in listed)
            n_period = months_between(start, end)
            n_earlier = n_period - len(listed)
            earlier_actual = ytd["actual_usd"] - listed_actual
            earlier_budget = ytd["budget_usd"] - listed_budget
            ytd_var = ytd["actual_usd"] - ytd["budget_usd"]
            facts.update({
                "finops.ytd.period": ytd["period"],
                "finops.ytd.actual": ytd["actual_usd"],
                "finops.ytd.budget": ytd["budget_usd"],
                "finops.ytd.variance": ytd_var,
                "finops.ytd.variance-pct": pct1(ytd_var, ytd["budget_usd"]),
                "finops.ytd.earlier-months": (f"{start} to {month_add(listed[0]['month'], -1)}"
                                              if listed and n_earlier else "none"),
                "finops.ytd.earlier-actual": earlier_actual,
                "finops.ytd.earlier-budget": earlier_budget,
                "finops.ytd.earlier-variance": earlier_actual - earlier_budget,
                "finops.ytd.earlier-variance-pct": pct1(earlier_actual - earlier_budget, earlier_budget),
                "finops.ytd.listed-actual": listed_actual,
                "finops.ytd.listed-variance": listed_actual - listed_budget,
                "finops.ytd.listed-variance-pct": pct1(listed_actual - listed_budget, listed_budget),
            })
            left = 12 - n_period
            fy_budget = budget * 12
            projection = ytd["actual_usd"] + left * run_rate
            facts.update({
                "finops.fy.months-left": left,
                "finops.fy.budget": fy_budget,
                "finops.fy.projection": projection,
                "finops.fy.projection-variance": projection - fy_budget,
                "finops.fy.projection-variance-pct": pct1(projection - fy_budget, fy_budget),
            })
            res["fy"] = {"start": start, "end": month_add(start, 11), "months_left": left}

        # by squad and by service: the latest month against the first on file
        for kind, field in (("squad", "by_squad"), ("service", "by_service")):
            out = []
            for name, amount in (latest.get(field) or {}).items():
                was = (first.get(field) or {}).get(name)
                was_prev = ((prev or {}).get(field) or {}).get(name)
                row = {"name": name, "actual": amount, "first": was,
                       "change": amount - was if was is not None else None,
                       "change_pct": pct1(amount - was, was) if was else None,
                       "mom_change": amount - was_prev if was_prev is not None else None,
                       "share_pct": pct1(amount, latest["actual_usd"])}
                out.append(row)
                k = f"finops.{kind}.{slug(name)}"
                facts[f"{k}.actual"] = amount
                facts[f"{k}.share-pct"] = row["share_pct"]
                facts[f"{k}.first"] = was if was is not None else "not on file in the first month"
                facts[f"{k}.change"] = row["change"] if was is not None else "not on file in the first month"
                facts[f"{k}.change-pct"] = (row["change_pct"] if row["change_pct"] is not None
                                            else "not on file in the first month")
                if row["mom_change"] is not None:
                    facts[f"{k}.mom-change"] = row["mom_change"]
            res[f"by_{kind}"] = out

    # -- unit economics --------------------------------------------------------------------
    unit_ids = ["finops.unit.first-month", "finops.unit.month", "finops.unit.cost-per-transaction",
                "finops.unit.cost-per-transaction-first", "finops.unit.cost-per-transaction-change-pct",
                "finops.unit.transactions-change-pct", "finops.unit.cost-per-customer",
                "finops.unit.cost-per-customer-first", "finops.unit.cost-per-customer-change-pct",
                "finops.unit.customers-change-pct", "finops.unit.cloud-cost-change-pct",
                "finops.unit.cost-at-first-unit-cost", "finops.unit.efficiency-saving"]
    if unit is None:
        facts.update({k: nd[UNIT] for k in unit_ids})
    else:
        um = sorted(unit.get("months") or [], key=lambda m: m["month"])
        if not um:
            raise ValueError(f"{UNIT}: no months on file")
        a, b = um[0], um[-1]
        cpt_a, cpt_b = a["cloud_cost_usd"] / a["transactions"], b["cloud_cost_usd"] / b["transactions"]
        cpc_a, cpc_b = a["cloud_cost_usd"] / a["active_customers"], b["cloud_cost_usd"] / b["active_customers"]
        at_first = b["transactions"] * cpt_a
        facts.update({
            "finops.unit.first-month": a["month"],
            "finops.unit.month": b["month"],
            "finops.unit.cost-per-transaction": rnd(cpt_b, 4),
            "finops.unit.cost-per-transaction-first": rnd(cpt_a, 4),
            "finops.unit.cost-per-transaction-change-pct": pct1(cpt_b - cpt_a, cpt_a),
            "finops.unit.transactions-change-pct": pct1(b["transactions"] - a["transactions"], a["transactions"]),
            "finops.unit.cost-per-customer": rnd(cpc_b, 2),
            "finops.unit.cost-per-customer-first": rnd(cpc_a, 2),
            "finops.unit.cost-per-customer-change-pct": pct1(cpc_b - cpc_a, cpc_a),
            "finops.unit.customers-change-pct": pct1(b["active_customers"] - a["active_customers"],
                                                     a["active_customers"]),
            "finops.unit.cloud-cost-change-pct": pct1(b["cloud_cost_usd"] - a["cloud_cost_usd"], a["cloud_cost_usd"]),
            "finops.unit.cost-at-first-unit-cost": rnd(at_first),
            "finops.unit.efficiency-saving": rnd(at_first - b["cloud_cost_usd"]),
        })
        res["unit"] = um

    # -- waste ---------------------------------------------------------------------------
    waste_ids = ["finops.waste.items", "finops.waste.total", "finops.waste.total-annual",
                 "finops.waste.recoverable", "finops.waste.recoverable-annual"]
    items = []
    if waste is None:
        facts.update({k: nd[WASTE] for k in waste_ids})
    else:
        for i in waste.get("items") or []:
            r = recoverable(i)
            items.append({"id": i["id"], "kind": "waste", "title": i.get("title"), "monthly": i["monthly_usd"],
                          "recoverable": r, "owner": i.get("owner"), "squad": i.get("squad"),
                          "effort": i.get("effort"), "risk": i.get("risk"), "effort_assumed": False})
        total = sum(x["monthly"] for x in items)
        rec = sum(x["recoverable"] for x in items)
        facts.update({
            "finops.waste.items": len(items),
            "finops.waste.total": rnd(total),
            "finops.waste.total-annual": rnd(total * 12),
            "finops.waste.recoverable": rnd(rec),
            "finops.waste.recoverable-annual": rnd(rec * 12),
        })
        for x in items:
            facts[f"finops.waste.{x['id']}.monthly"] = rnd(x["monthly"])
            facts[f"finops.waste.{x['id']}.recoverable"] = rnd(x["recoverable"])
        if unit is not None:
            b = sorted(unit["months"], key=lambda m: m["month"])[-1]
            facts["finops.unit.cost-per-transaction-without-waste"] = rnd((b["cloud_cost_usd"] - total)
                                                                         / b["transactions"], 4)
        else:
            facts["finops.unit.cost-per-transaction-without-waste"] = nd[UNIT]
        if spend is not None:
            over = latest["actual_usd"] - latest["budget_usd"]
            facts["finops.waste.share-of-overage-pct"] = pct1(rec, over) if over > 0 else "not over budget"
        else:
            facts["finops.waste.share-of-overage-pct"] = nd[CLOUD]
    if waste is None:
        facts["finops.unit.cost-per-transaction-without-waste"] = nd[WASTE] if unit is not None else nd[UNIT]
        facts["finops.waste.share-of-overage-pct"] = nd[WASTE]

    # -- commitments ---------------------------------------------------------------------
    commit_ids = ["finops.commitments.decisions", "finops.commitments.saving-vs-run-rate",
                  "finops.commitments.saving-vs-run-rate-annual", "finops.commitments.lapse-cost"]
    clist = []
    if commits is None:
        facts.update({k: nd[COMMIT] for k in commit_ids})
    else:
        for c in commits.get("commitments") or []:
            fig = commitment_figures(c)
            clist.append({**fig, "id": c["id"], "instrument": c.get("instrument"), "coverage": c.get("coverage_pct"),
                          "target": c.get("target_coverage_pct"), "eligible": c.get("eligible_compute_monthly_usd"),
                          "expires": c.get("expires"), "decision_due": c.get("decision_due"),
                          "discount": c.get("discount_vs_on_demand_pct"), "okr": c.get("blocks_okr"),
                          "effort": c.get("effort")})
        saving = sum(c["run_rate"] for c in clist if c["run_rate"])
        lapse_expiring = sum(c["lapse"] for c in clist if c["lapse"] and c["expires"])
        facts.update({
            "finops.commitments.decisions": ft.keys_list(c["id"] for c in clist if c["decision_due"]),
            "finops.commitments.saving-vs-run-rate": rnd(saving),
            "finops.commitments.saving-vs-run-rate-annual": rnd(saving * 12),
            "finops.commitments.lapse-cost": rnd(lapse_expiring),
        })
        for c in clist:
            k = f"finops.commitment.{c['id']}"
            facts[f"{k}.coverage-pct"] = c["coverage"]
            if c["target"] is not None:
                facts[f"{k}.target-coverage-pct"] = c["target"]
            if c["discount"] is not None:
                facts[f"{k}.discount-pct"] = c["discount"]
            facts[f"{k}.expires"] = c["expires"] or "no expiry"
            facts[f"{k}.decision-due"] = c["decision_due"] or "no decision due"
            if c["run_rate"] is not None:
                facts[f"{k}.saving-vs-run-rate"] = rnd(c["run_rate"])
                facts[f"{k}.saving-vs-run-rate-annual"] = rnd(c["run_rate"] * 12)
            if c["lapse"] is not None and c["expires"]:
                facts[f"{k}.lapse-cost"] = rnd(c["lapse"])
                facts[f"{k}.lapse-cost-annual"] = rnd(c["lapse"] * 12)
            if c["on_demand"] is not None and c["expires"]:
                facts[f"{k}.saving-vs-on-demand"] = rnd(c["on_demand"])
                facts[f"{k}.saving-vs-on-demand-annual"] = rnd(c["on_demand"] * 12)
    res["commitments"] = clist

    # fiscal-year projection if expiring commitments lapse to on-demand
    lapse_ids = ["finops.fy.lapse-cost", "finops.fy.projection-with-lapse",
                 "finops.fy.projection-with-lapse-variance", "finops.fy.projection-with-lapse-variance-pct"]
    why = first_missing(CLOUD, COMMIT)
    if why or "fy" not in res:
        facts.update({k: why or f"no ytd in {CLOUD}" for k in lapse_ids})
    else:
        fy_end = res["fy"]["end"]
        extra = 0
        for c in clist:
            if c["lapse"] and c["expires"]:
                after = month_add(c["expires"][:7], 1)
                if after <= fy_end:
                    extra += c["lapse"] * months_between(after, fy_end)
        proj = facts["finops.fy.projection"] + extra
        fyb = facts["finops.fy.budget"]
        facts.update({
            "finops.fy.lapse-cost": rnd(extra),
            "finops.fy.projection-with-lapse": rnd(proj),
            "finops.fy.projection-with-lapse-variance": rnd(proj - fyb),
            "finops.fy.projection-with-lapse-variance-pct": pct1(proj - fyb, fyb),
        })

    # -- optimization list: waste plus commitment gaps, ranked by recoverable / effort ----
    opt_ids = ["finops.optimization.ranked", "finops.optimization.recoverable",
               "finops.optimization.recoverable-annual"]
    why = first_missing(WASTE, COMMIT)
    if why:
        facts.update({k: why for k in opt_ids})
        res["optimization"] = []
    else:
        gaps = [{"id": c["id"], "kind": "commitment gap", "title": c["instrument"], "monthly": c["eligible"],
                 "recoverable": c["run_rate"], "owner": None, "squad": None,
                 "effort": c["effort"] or "low", "risk": None, "effort_assumed": not c["effort"]}
                for c in clist if c["coverage"] == 0 and c["eligible"] and c["run_rate"]]
        pool = items + gaps
        for n, x in enumerate(pool):
            x["score"] = x["recoverable"] / EFFORT.get(str(x["effort"]).lower(), 1)
            x["order"] = n
        ranked = sorted(pool, key=lambda x: (-x["score"], x["order"]))
        rec = sum(x["recoverable"] for x in ranked)
        facts.update({
            "finops.optimization.ranked": ft.keys_list(x["id"] for x in ranked),
            "finops.optimization.recoverable": rnd(rec),
            "finops.optimization.recoverable-annual": rnd(rec * 12),
        })
        for x in ranked:
            facts[f"finops.optimization.{x['id']}.score"] = rnd(x["score"])
        res["optimization"] = ranked

    # -- vendors, the passthrough line counted once, and the total cost of engineering ----
    vend_ids = ["finops.vendors.annual", "finops.vendors.monthly", "finops.vendors.excluded", "finops.passthrough"]
    passthrough = []
    if vendors is None:
        facts.update({k: nd[VENDORS] for k in vend_ids})
        vend_monthly = None
    else:
        inside, outside, excluded = [], [], []
        for v in vendors.get("vendors") or []:
            via = v.get("billed_via")
            if v.get("category") in EXCLUDED_CATEGORIES:
                excluded.append(v)
            elif via and via.get("source", CLOUD) == CLOUD:
                inside.append(v)
            else:
                outside.append(v)
        annual = sum(v["annual_cost_usd"] * v.get("engineering_share_pct", 100) / 100 for v in outside)
        vend_monthly = annual / 12
        facts.update({
            "finops.vendors.annual": rnd(annual),
            "finops.vendors.monthly": rnd(vend_monthly),
            "finops.vendors.excluded": ft.keys_list(v["name"] for v in excluded),
            "finops.passthrough": ft.keys_list(v["id"] for v in inside),
        })
        lines = (spend or {}).get("passthrough_lines") or {}
        for v in inside:
            line = v["billed_via"].get("line")
            k = f"finops.passthrough.{v['id']}"
            amount = (latest or {}).get("by_service", {}).get(line) if spend is not None else None
            rs = (v.get("right_size") or {}).get("annual_saving_usd")
            passthrough.append({"id": v["id"], "name": v["name"], "line": line, "line_monthly": amount,
                                "contract_annual": v["annual_cost_usd"], "right_size_monthly":
                                rs / 12 if rs is not None else None})
            facts[f"{k}.line"] = line
            facts[f"{k}.contract-annual"] = v["annual_cost_usd"]
            facts[f"{k}.contract-monthly"] = rnd(v["annual_cost_usd"] / 12)
            facts[f"{k}.line-monthly"] = (nd[CLOUD] if spend is None else
                                          amount if amount is not None else f"no such line in {CLOUD}")
            facts[f"{k}.named-back"] = (nd[CLOUD] if spend is None else
                                        "yes" if lines.get(line, {}).get("vendor_id") == v["id"] else "no")
            if rs is not None:
                facts[f"{k}.right-size-monthly"] = rnd(rs / 12)
                facts[f"{k}.right-size-annual"] = rs
        res["vendors"] = {"outside": [v["id"] for v in outside], "inside": [v["id"] for v in inside],
                          "excluded": [v["id"] for v in excluded], "annual": annual}
    res["passthrough"] = passthrough

    # -- the path to budget ----------------------------------------------------------------
    why = first_missing(CLOUD, WASTE, COMMIT)
    ladder = []
    if why:
        for k in ("finops.gap.after-waste", "finops.gap.after-waste-pct"):
            facts[k] = why
    else:
        budget = latest["budget_usd"]
        gap = latest["actual_usd"] - budget - sum(x["recoverable"] for x in items)
        ladder.append(("waste", "recoverable waste", gap))
        for c in clist:
            if c["run_rate"]:
                gap -= c["run_rate"]
                ladder.append((c["id"], f"{c['id']} (its saving against today's bill)", gap))
        if vendors is not None:
            for p in passthrough:
                if p["right_size_monthly"]:
                    gap -= p["right_size_monthly"]
                    ladder.append((f"{p['id']}-right-size", f"{p['name']} right-size (off the {p['line']} line)", gap))
        for step, _, g in ladder:
            facts[f"finops.gap.after-{step}"] = rnd(g)
            facts[f"finops.gap.after-{step}-pct"] = pct1(g, budget)
    res["ladder"] = [{"step": s, "label": label, "gap": g} for s, label, g in ladder]

    # -- total cost of engineering (cloud + vendors outside the bill + people) -------------
    tot_ids = ["finops.total.cloud-and-vendors-monthly", "finops.total.people-monthly", "finops.total.monthly",
               "finops.total.annual", "finops.total.cloud-share-pct", "finops.total.people-share-pct",
               "finops.total.vendors-share-pct", "finops.headcount", "finops.cloud-per-engineer-monthly"]
    why = first_missing(CLOUD, VENDORS)
    if why:
        facts["finops.total.cloud-and-vendors-monthly"] = why
    else:
        facts["finops.total.cloud-and-vendors-monthly"] = rnd(latest["actual_usd"] + vend_monthly)
    totals = (org or {}).get("totals") or {}
    people, headcount = totals.get("monthly_people_cost_usd"), totals.get("engineering_headcount")
    if org is None:
        for k in tot_ids[1:]:
            facts[k] = nd[ORG]
    else:
        facts["finops.total.people-monthly"] = people if people is not None else "no people cost in org"
        facts["finops.headcount"] = headcount if headcount is not None else "no headcount in org"
        facts["finops.cloud-per-engineer-monthly"] = (nd[CLOUD] if spend is None else
                                                      rnd(latest["actual_usd"] / headcount) if headcount
                                                      else "no headcount in org")
        rest = ["finops.total.monthly", "finops.total.annual", "finops.total.cloud-share-pct",
                "finops.total.people-share-pct", "finops.total.vendors-share-pct"]
        why = first_missing(CLOUD, VENDORS)
        if why or people is None:
            facts.update({k: why or "no people cost in org" for k in rest})
        else:
            total = latest["actual_usd"] + vend_monthly + people
            facts.update({
                "finops.total.monthly": rnd(total),
                "finops.total.annual": rnd(total * 12),
                "finops.total.cloud-share-pct": pct1(latest["actual_usd"], total),
                "finops.total.people-share-pct": pct1(people, total),
                "finops.total.vendors-share-pct": pct1(vend_monthly, total),
            })

    # Per-item ids the script can't list when their key has no data (most specific first).
    prefix = {}
    for p, k in (("finops.month.", CLOUD), ("finops.squad.", CLOUD), ("finops.service.", CLOUD),
                 ("finops.waste.", WASTE), ("finops.commitment.", COMMIT), ("finops.optimization.", WASTE),
                 ("finops.passthrough.", VENDORS), ("finops.gap.", CLOUD)):
        if k in nd:
            prefix[p] = nd[k]
    if "finops.optimization." not in prefix and COMMIT in nd:
        prefix["finops.optimization."] = nd[COMMIT]
    if "finops.gap." not in prefix:
        why = first_missing(WASTE, COMMIT, VENDORS)
        if why:
            prefix["finops.gap."] = why
    res["no_data_prefix"] = prefix
    res["facts"] = facts
    return res


# ---- render ------------------------------------------------------------------------------

def money(x):
    if x is None:
        return "-"
    x = rnd(x)
    return f"-${-x:,}" if x < 0 else f"${x:,}"


def signed(x):
    if x is None:
        return "-"
    x = rnd(x)
    return f"+${x:,}" if x >= 0 else f"-${-x:,}"


def pc(x):
    return "-" if x is None else f"{x:+.1f}%"


def render(res):
    for k in res["no_data"]:
        print(ft.no_data_text(k))
    f = res["facts"]
    if res.get("months"):
        print(f"Cloud spend vs budget (as of {f['finops.as-of']})")
        print(f"{'month':<8} {'actual':>10} {'budget':>10} {'variance':>10} {'var %':>7} {'MoM':>10} {'MoM %':>7}")
        for r in res["months"]:
            print(f"{r['month']:<8} {money(r['actual']):>10} {money(r['budget']):>10} {signed(r['variance']):>10} "
                  f"{pc(r['variance_pct']):>7} {signed(r['mom_change']):>10} {pc(r['mom_pct']):>7}")
        if isinstance(f.get("finops.ytd.actual"), int):
            print(f"YTD {f['finops.ytd.period']}: {money(f['finops.ytd.actual'])} vs {money(f['finops.ytd.budget'])} "
                  f"({signed(f['finops.ytd.variance'])}, {pc(f['finops.ytd.variance-pct'])}); earlier months "
                  f"{f['finops.ytd.earlier-months']} {signed(f['finops.ytd.earlier-variance'])}")
            print(f"Run-rate {money(f['finops.run-rate.monthly'])}/month; FY projection "
                  f"{money(f['finops.fy.projection'])} vs {money(f['finops.fy.budget'])} "
                  f"({signed(f['finops.fy.projection-variance'])}, {pc(f['finops.fy.projection-variance-pct'])})")
        for kind in ("squad", "service"):
            print()
            print(f"{'by ' + kind:<26} {'first':>10} {'latest':>10} {'change':>10} {'chg %':>7} {'MoM':>10} {'share':>6}")
            for r in res[f"by_{kind}"]:
                print(f"{r['name']:<26} {money(r['first']):>10} {money(r['actual']):>10} {signed(r['change']):>10} "
                      f"{pc(r['change_pct']):>7} {signed(r['mom_change']):>10} {r['share_pct']:>5}%")
    if res.get("optimization"):
        print()
        print(f"{'optimization (ranked)':<36} {'$/mo':>9} {'recover':>9} {'effort':>16} {'score':>7}")
        for x in res["optimization"]:
            eff = f"{x['effort']} (assumed)" if x["effort_assumed"] else str(x["effort"])
            print(f"{x['id']:<36} {money(x['monthly']):>9} {money(x['recoverable']):>9} {eff:>16} {rnd(x['score']):>7}")
    if res.get("commitments"):
        print()
        print(f"{'commitment':<26} {'cover':>5} {'vs run-rate':>12} {'lapse':>9} {'vs on-demand':>13}  decision due")
        for c in res["commitments"]:
            print(f"{c['id']:<26} {c['coverage']:>4}% {money(c['run_rate']):>12} {money(c['lapse']):>9} "
                  f"{money(c['on_demand']):>13}  {c['decision_due'] or '-'}")
    if res.get("ladder"):
        print()
        print("Over budget in the latest month, after:")
        for s in res["ladder"]:
            print(f"  {s['label']:<62} {signed(s['gap']):>10}")
    for p in res.get("passthrough", []):
        print(f"\ncounted once: {p['name']} is the cloud bill's {p['line']} line "
              f"({money(p['line_monthly'])} a month); left out of the vendor side of every total")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render))
