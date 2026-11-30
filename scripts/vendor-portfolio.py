#!/usr/bin/env python3
"""Vendor portfolio: the whole tool estate, cost per engineer per category, overlaps, utilisation.

    python scripts/vendor-portfolio.py [--config PATH] [--json | --fact ID]

Reads `vendors.vendors` (contracts), `tools.ai-adoption` (AI tools: seats, stages,
30-day use), `vendors.usage-history` (6-month seat trend), `finops.cloud-spend`
(passthrough lines) and `org` (headcount, `totals.engineering_headcount`).

The tool estate is every vendor except cloud infrastructure (the cloud bill is
finops-review's subject, and is listed as excluded), plus every AI tool. Rules:
  cost          a vendor's `annual_cost_usd` x `engineering_share_pct` (default 100);
                an AI tool has no price on file, so its cost is unknown and it is
                left out of every cost total and named instead
  count once    a vendor billed through the cloud bill (`billed_via`, mirrored by
                `passthrough_lines` in finops.cloud-spend) is counted once, at its
                contract cost under its own category; the cloud line is the same
                money and is never added on top
  category      a vendor's `category`; an AI tool's category is each SDLC stage it
                is meant for ("ai:review"), since that is the work it supports
  overlap       two or more tools in one category
  per engineer  category cost / engineering headcount, whole dollars
  utilisation   active / licensed seats (AI tools: 30-day active users / seats);
                well used >= 70%, under-used < 70%, "not seat-based" without seats,
                "no usage data" for an AI tool with no usage export
  trend         first vs last month of active seats in vendors.usage-history:
                declining (<= -15%), growing (>= +15%), else stable
  right-size    a vendor's `right_size` block: saving and the estate cost after it

A key with no data: every fact that depends on it reads "no data for <key>" (with
no `vendors.vendors`, every fact does). Read-only. Standard library only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

WELL_USED = 70
TREND_PCT = 15
EXCLUDED_CATEGORIES = {"cloud-infrastructure"}
KEYS = ("vendors.vendors", "tools.ai-adoption", "vendors.usage-history", "finops.cloud-spend", "org")


def slug(name):
    return "".join(ch if ch.isalnum() else "-" for ch in str(name).lower()).strip("-")


def use_class(use):
    if use is None:
        return None
    return "well used" if use >= WELL_USED else "under-used"


def trend_of(series):
    if not series or len(series) < 2:
        return None
    months = sorted(series)
    first, last = series[months[0]], series[months[-1]]
    if not first:
        return None
    change = ft.pct(last - first, first)
    if change <= -TREND_PCT:
        return "declining"
    if change >= TREND_PCT:
        return "growing"
    return "stable"


def compute(cfg, args):
    data = {k: ft.load(k, cfg) for k in KEYS}
    missing = [k for k in KEYS if ft.no_data(data[k])]
    for k in missing:
        data[k] = {}
    vendors = data["vendors.vendors"].get("vendors", [])
    ai = data["tools.ai-adoption"].get("tools", [])
    hist = data["vendors.usage-history"].get("vendors", {})
    spend = data["finops.cloud-spend"]
    org = data["org"]

    tools, excluded = [], []
    for v in vendors:
        if v.get("category") in EXCLUDED_CATEGORIES:
            excluded.append({"id": v["id"], "name": v["name"], "category": v["category"]})
            continue
        share = v.get("engineering_share_pct", 100)
        seats, active = v.get("seats_licensed"), v.get("seats_active")
        use = ft.pct(active, seats) if seats else None
        h = hist.get(v["id"], {})
        if "vendors.usage-history" in missing:
            trend = "no data for vendors.usage-history"
        else:
            trend = trend_of(h.get("active_seats")) or "no seat history"
        tools.append({
            "id": v["id"], "name": v["name"], "kind": "vendor", "categories": [v["category"]],
            "annual_usd": round(v["annual_cost_usd"] * share / 100), "share_pct": share,
            "seats": seats, "active": active, "use_pct": use,
            "class": use_class(use) or "not seat-based", "trend": trend,
            "billed_via": v.get("billed_via"), "right_size": v.get("right_size"),
        })
    for t in ai:
        u = t.get("usage")
        active = u.get("active_users_30d") if u else None
        use = ft.pct(active, t["seats"]) if u else None
        tools.append({
            "id": slug(t["tool"]), "name": t["tool"], "kind": "ai-tool",
            "categories": [f"ai:{s}" for s in t.get("sdlc_stages", [])] or ["ai:unstaged"],
            "annual_usd": None, "share_pct": None, "seats": t["seats"], "active": active, "use_pct": use,
            "class": use_class(use) if u else "no usage data", "trend": "no seat history",
            "billed_via": None, "right_size": None,
        })

    # Passthrough: the vendor names its cloud line; the cloud bill names the vendor back.
    lines = spend.get("passthrough_lines", {}) if spend else {}
    latest = (spend.get("months") or [{}])[-1] if spend else {}
    passthrough = []
    for t in tools:
        via = t["billed_via"]
        if not via:
            continue
        line = via.get("line")
        named_back = lines.get(line, {}).get("vendor_id") == t["id"]
        monthly = latest.get("by_service", {}).get(line) if latest else None
        passthrough.append({"id": t["id"], "line": line, "named_back": named_back,
                            "monthly_usd": monthly, "month": latest.get("month")})

    headcount = (org.get("totals") or {}).get("engineering_headcount")
    cats = {}
    for t in tools:
        for c in t["categories"]:
            cats.setdefault(c, []).append(t)
    categories = []
    for c in sorted(cats):
        members = cats[c]
        known = [m["annual_usd"] for m in members if m["annual_usd"] is not None]
        annual = sum(known) if known else None
        categories.append({
            "category": c, "tools": [m["name"] for m in members],
            "annual_usd": annual,
            "per_engineer_usd": round(annual / headcount) if annual is not None and headcount else None,
            "cost_unknown": [m["name"] for m in members if m["annual_usd"] is None],
            "overlap": len(members) > 1,
        })

    costed = [t for t in tools if t["annual_usd"] is not None]
    total = sum(t["annual_usd"] for t in costed)
    saving = sum(t["right_size"]["annual_saving_usd"] for t in tools if t["right_size"])
    no_org = ft.no_data_text("org") if "org" in missing else None
    no_spend = ft.no_data_text("finops.cloud-spend") if "finops.cloud-spend" in missing else None
    no_ai = ft.no_data_text("tools.ai-adoption") if "tools.ai-adoption" in missing else None

    def per_eng(x):
        if no_org:
            return no_org
        return round(x / headcount) if headcount else "no headcount in org"

    facts = {
        "portfolio.tools": len(tools),
        "portfolio.vendors": sum(1 for t in tools if t["kind"] == "vendor"),
        "portfolio.ai-tools": no_ai or sum(1 for t in tools if t["kind"] == "ai-tool"),
        "portfolio.excluded": ft.keys_list(e["name"] for e in excluded),
        "portfolio.cost-unknown": ft.keys_list(t["name"] for t in tools if t["annual_usd"] is None),
        "portfolio.annual-cost": total,
        "portfolio.headcount": no_org or headcount,
        "portfolio.cost-per-engineer": per_eng(total),
        "portfolio.right-size-saving": saving,
        "portfolio.annual-cost-after-right-size": total - saving,
        "portfolio.cost-per-engineer-after-right-size": per_eng(total - saving),
        "portfolio.overlaps": ft.keys_list(c["category"] for c in categories if c["overlap"]),
        "portfolio.under-used": ft.keys_list(t["name"] for t in tools if t["class"] == "under-used"),
        "portfolio.declining": ft.keys_list(t["name"] for t in tools if t["trend"] == "declining"),
        "portfolio.no-usage-data": ft.keys_list(t["name"] for t in tools if t["class"] == "no usage data"),
        "portfolio.passthrough": ft.keys_list(p["id"] for p in passthrough),
    }
    for c in categories:
        k = slug(c["category"])
        facts[f"portfolio.{k}.annual"] = c["annual_usd"] if c["annual_usd"] is not None else "cost unknown"
        if c["annual_usd"] is not None:
            facts[f"portfolio.{k}.per-engineer"] = per_eng(c["annual_usd"])
        if c["overlap"]:
            facts[f"portfolio.{k}.tools"] = ft.keys_list(c["tools"])
    for t in tools:
        facts[f"portfolio.{t['id']}.use-pct"] = (t["use_pct"] if t["use_pct"] is not None else t["class"])
        if t["right_size"]:
            facts[f"portfolio.{t['id']}.right-size-saving"] = t["right_size"]["annual_saving_usd"]
    for p in passthrough:
        facts[f"portfolio.{p['id']}.passthrough-line"] = p["line"]
        facts[f"portfolio.{p['id']}.passthrough-monthly"] = no_spend or (
            p["monthly_usd"] if p["monthly_usd"] is not None else "no such line in finops.cloud-spend")
        facts[f"portfolio.{p['id']}.passthrough-named-back"] = no_spend or ("yes" if p["named_back"] else "no")

    if "vendors.vendors" in missing:
        msg = ft.no_data_text("vendors.vendors")
        return {"no_data": missing, "no_data_prefix": {"portfolio.": msg}, "facts": {k: msg for k in facts}}
    return {"as_of": data["vendors.vendors"].get("as_of"), "no_data": missing, "headcount": headcount,
            "tools": tools, "categories": categories, "excluded": excluded, "passthrough": passthrough,
            "facts": facts}


def money(x):
    return "-" if x is None else f"${x:,}"


def render(res):
    for k in res["no_data"]:
        print(ft.no_data_text(k))
    if "vendors.vendors" in res["no_data"]:
        return
    print(f"Tool estate — as of {res['as_of']} — {res['headcount']} engineering headcount")
    print()
    print(f"{'tool':<12} {'annual':>10} {'seats':>5} {'active':>6} {'use %':>6}  {'class':<15} {'trend':<15} categories")
    for t in res["tools"]:
        dash = "-"
        print(f"{t['name']:<12} {money(t['annual_usd']):>10} {t['seats'] if t['seats'] else dash:>5} "
              f"{t['active'] if t['active'] is not None else dash:>6} "
              f"{t['use_pct'] if t['use_pct'] is not None else dash:>6}  {t['class']:<15} {t['trend']:<15} "
              f"{', '.join(t['categories'])}")
    print()
    print(f"{'category':<22} {'annual':>10} {'per eng':>8}  tools")
    for c in res["categories"]:
        flag = "  OVERLAP" if c["overlap"] else ""
        print(f"{c['category']:<22} {money(c['annual_usd']):>10} {money(c['per_engineer_usd']):>8}  "
              f"{', '.join(c['tools'])}{flag}")
    for e in res["excluded"]:
        print(f"\nexcluded: {e['name']} ({e['category']}): the cloud bill is finops-review's subject")
    for p in res["passthrough"]:
        print(f"passthrough: {p['id']} is the cloud bill's {p['line']} line "
              f"({money(p['monthly_usd'])} in {p['month']}); counted once, at its contract cost")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render))
