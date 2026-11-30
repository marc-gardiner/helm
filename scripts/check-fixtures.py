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
    check_misplaced_platform(c)


NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def check_misplaced_platform(c):
    """How many platform-shaped capabilities sit in stream teams, and how many of those are
    on the Unified Checkout critical path, as the org notes and the service map state it
    (the same rule as scripts/org-move.py: a platform-capability owned by a non-platform squad)."""
    org = c.json("org.json")
    sm = c.json("architecture/service-map.json")
    types = {s["id"]: s.get("type") for s in org["squads"]}
    misplaced = [s for s in sm["services"] if s["shape"] == "platform-capability"
                 and s.get("owning_squad") in types and types[s["owning_squad"]] != "platform"]
    on_path = [s for s in misplaced if "unified-checkout" in s.get("on_critical_path", [])]
    words = "|".join(NUMBER_WORDS)
    for where, texts in (("org.json notes", org["notes"]), ("architecture/service-map.json observations", sm["observations"])):
        for text in texts:
            m = re.search(rf"\b({words}) platform-shaped capabilities", text, re.I)
            if not m:
                continue
            c.check(where, "platform-shaped capabilities in stream teams", NUMBER_WORDS[m.group(1).lower()], len(misplaced))
            for s in misplaced:
                c.check(where, f"names {s['id']}", s["id"] in text, True)
            m2 = re.search(rf"\b({words}) of them\b[^.]*critical path", text, re.I)
            c.check(where, "states how many are on the Unified Checkout critical path", bool(m2), True)
            if m2:
                c.check(where, "of those, on the Unified Checkout critical path", NUMBER_WORDS[m2.group(1).lower()], len(on_path))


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
            a["annualised_rate_pct"], rnd(annualised))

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
    check_lead_readiness(c)


def readiness_by_rule(scores, short_score, current_solid):
    """The lead ladder's readiness rule (career/lead-ladder.md): ready now when all five
    are solid (3); not yet when more than two dimensions are short or the current level
    is not yet consistently solid; otherwise 1-2 quarters."""
    if all(v == 3 for v in scores.values()):
        return "ready now"
    short = sum(1 for v in scores.values() if v <= short_score)
    if short > 2 or not current_solid:
        return "not yet"
    return "1-2 quarters"


def check_lead_readiness(c):
    """Each promotion_readiness label follows the ladder rule, or is a marked override
    that names the label the rule gives and a reason."""
    data = c.json("career/lead-levels.json")
    f = "career/lead-levels.json"
    short_score = data.get("short_when_score")
    c.check(f, "short_when_score is stated (a dimension is short when it scores this)", short_score, 1)
    for lid, lv in data["leads"].items():
        c.check(f, f"{lid} scores every dimension", sorted(lv["scores"]), sorted(data["dimensions"]))
        solid = lv.get("current_level_solid")
        c.check(f, f"{lid} current_level_solid is true or false", isinstance(solid, bool), True)
        rule = readiness_by_rule(lv["scores"], short_score or 1, solid is not False)
        label = lv["promotion_readiness"].replace("–", "-")
        ov = lv.get("readiness_override")
        if ov:
            c.check(f, f"{lid} readiness_override.rule_gives = the rule's label", ov.get("rule_gives"), rule)
            c.check(f, f"{lid} readiness_override has a reason", bool(str(ov.get("reason", "")).strip()), True)
            c.check(f, f"{lid} readiness_override differs from the rule (else it is not an override)",
                    label != rule, True)
        else:
            c.check(f, f"{lid} promotion_readiness follows the ladder rule", label, rule)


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
    check_demand_split(c, cap, rc, total_net, debt_adj)


RATIO = re.compile(r"\d(?:\.\d+)?x\b")


def check_demand_split(c, cap, rc, total_net, debt_adj):
    """Debt paydown is counted once, against the debt reservation, never as feature demand.
    Each multi-squad candidate splits its size by squad; the binding constraint is the squad
    whose demand (feature share + debt paydown) is furthest over its net sprints."""
    f2 = "planning/roadmap-candidates.json"
    ds = rc["demand_summary"]
    cands = rc["candidates"]
    target = cap["debt_allocation_target_pct"] / 100
    # Paydown candidates are the ones the tech-debt register links to.
    linked = set()
    for item in c.json("quality/tech-debt.json")["items"]:
        for ref in item.get("linked", []):
            if ref.startswith("initiative-candidate:"):
                linked.add(ref.split(":", 1)[1])
    marked = {x["id"] for x in cands if x.get("debt_paydown")}
    c.check(f"{f2} vs quality/tech-debt.json", "debt_paydown candidates = candidates the debt register links",
            sorted(marked), sorted(linked))
    paydown = sum(x["size_sprints"] for x in cands if x.get("debt_paydown"))
    total = sum(x["size_sprints"] for x in cands)
    feature = total - paydown
    reserve = total_net - rnd(debt_adj)
    c.check(f2, "demand_summary.debt_paydown_sprints", ds.get("debt_paydown_sprints"), paydown)
    c.check(f2, "demand_summary.feature_demand_sprints = total - debt paydown", ds.get("feature_demand_sprints"), feature)
    note = ds["note"]
    c.check(f2, "demand_summary.note has no demand / capacity ratio (paydown is not feature demand)",
            RATIO.search(note) is None, True)
    m = re.search(r"Feature demand is (\d+) .*?against (\d+) debt-adjusted", note)
    c.check(f2, "demand_summary.note states feature demand vs debt-adjusted capacity", bool(m), True)
    if m:
        c.check(f2, "note: feature demand", int(m.group(1)), feature)
        c.check(f2, "note: debt-adjusted capacity", int(m.group(2)), rnd(debt_adj))
    m = re.search(r"reservation is (\d+) \((\d+) net - (\d+)\), so the paydown is over it by (\d+)", note)
    c.check(f2, "demand_summary.note states the debt reservation and the overrun", bool(m), True)
    if m:
        c.check(f2, "note: debt reservation", int(m.group(1)), reserve)
        c.check(f2, "note: net capacity", int(m.group(2)), total_net)
        c.check(f2, "note: debt-adjusted capacity (reservation line)", int(m.group(3)), rnd(debt_adj))
        c.check(f2, "note: paydown over the reservation by", int(m.group(4)), paydown - reserve)

    # Per-squad demand from squad_split (a single-squad candidate is all that squad's).
    squads = cap["squads"]
    feat = {s: 0 for s in squads}
    debt = {s: 0 for s in squads}
    must = {s: 0 for s in squads}
    for x in cands:
        split = x.get("squad_split")
        if len(x["squads"]) > 1:
            c.check(f2, f"{x['id']} has a squad_split (it spans {len(x['squads'])} squads)", split is not None, True)
        if split is None:
            split = {x["squads"][0]: x["size_sprints"]} if len(x["squads"]) == 1 else {}
        else:
            c.check(f2, f"{x['id']} squad_split sums to size_sprints", sum(split.values()), x["size_sprints"])
            c.check(f2, f"{x['id']} squad_split names its squads", sorted(split), sorted(x["squads"]))
        for s, n in split.items():
            (debt if x.get("debt_paydown") else feat)[s] += n
            if x["priority"] == "must-do":
                must[s] += n
    over = {s: feat[s] + debt[s] - squads[s]["net_feature_sprints"] for s in squads}
    binding = max(over, key=over.get)
    b = ds["binding_constraint"]
    c.check(f2, "binding_constraint names the squad furthest over its net sprints", b.split()[0].lower(), binding)
    net = squads[binding]["net_feature_sprints"]
    feat_cap = rnd(net * (1 - target))
    for rx, want, what in (
        (r"^\w+ — (\d+) net feature sprints", net, "net feature sprints"),
        (r"\((\d+) for features once its \d+-sprint debt share", feat_cap, "feature sprints after the debt share"),
        (r"\(\d+ for features once its (\d+)-sprint debt share", net - feat_cap, "debt share"),
        (r"(\d+) sprints of demand", feat[binding] + debt[binding], "demand (feature share + debt paydown)"),
        (r"must-do share alone \((\d+)\)", must[binding], "must-do share"),
        (r"over its (\d+) feature sprints", feat_cap, "feature sprints (must-do comparison)"),
    ):
        m = re.search(rx, b)
        c.check(f2, f"binding_constraint states {what}", bool(m), True)
        if m:
            c.check(f2, f"binding_constraint: {binding} {what}", int(m.group(1)), want)
    for s in squads:
        if s != binding:
            fits = feat[s] <= squads[s]["net_feature_sprints"] * (1 - target)
            c.check(f2, f"{s} feature share ({feat[s]}) fits its debt-adjusted capacity", fits, True)

    # The headcount ask rests on the binding squad, not on the department total.
    ask = c.json("hiring/pipeline.json")["fy27_headcount_ask"]["rationale"]
    fh = "hiring/pipeline.json fy27_headcount_ask.rationale"
    c.check(fh, "no demand / capacity ratio", RATIO.search(ask) is None, True)
    m = re.search(r"feature demand \((\d+)\) fits debt-adjusted capacity \((\d+)\)", ask)
    c.check(fh, "states that department feature demand fits", bool(m), True)
    if m:
        c.check(fh, "feature demand", int(m.group(1)), feature)
        c.check(fh, "debt-adjusted capacity", int(m.group(2)), rnd(debt_adj))
    m = re.search(r"(\w+)'s share is (\d+) sprints against (\d+) net, (\d+) over: (\d+) engineers at "
                  r"\w+'s (\d+) net sprints per engineer", ask)
    c.check(fh, "states the binding squad's gap in sprints and engineers", bool(m), True)
    if m:
        per_eng = rnd(net / squads[binding]["engineers"])
        c.check(fh, "squad", m.group(1).lower(), binding)
        c.check(fh, f"{binding} demand", int(m.group(2)), feat[binding] + debt[binding])
        c.check(fh, f"{binding} net", int(m.group(3)), net)
        c.check(fh, f"{binding} over by", int(m.group(4)), over[binding])
        c.check(fh, f"{binding} net sprints per engineer", int(m.group(6)), per_eng)
        c.check(fh, f"{binding} engineers to close the gap", int(m.group(5)), -(-over[binding] // per_eng))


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

    # What waste plus the commitments leave against the budget, on August's run-rate:
    # the Savings Plan counts only its extra coverage, the search RI its whole saving.
    sp = check_savings_plan(c)
    commits = {x["id"]: x for x in c.json("finops/commitments.json")["commitments"]}
    ri = commits.get("search-cluster-ondemand")
    m_ri = re.search(r"~\$(\d+)k/year", ri["recommendation"]) if ri else None
    if sp is None or not m_ri:
        return
    ri_monthly = int(m_ri.group(1)) * 1000 / 12
    gap = latest["actual_usd"] - rec - sp - ri_monthly - latest["budget_usd"]
    m = re.search(r"Savings Plan re-up saves only its extra coverage \(~\$(\d+\.\d)k/month", w["note"])
    if m:
        c.check(f, "note: Savings Plan saving against August's run-rate ($k/month)", float(m.group(1)), rnd(sp / 1000, 1))
    m = re.search(r"leaves ~\$(\d+\.\d)k/month \(~(\d+)%\) over budget", w["note"])
    if m:
        c.check(f, "note: gap left after waste + Savings Plan + search RI ($k/month)", float(m.group(1)), rnd(gap / 1000, 1))
        c.check(f, "note: gap left after waste + Savings Plan + search RI (% of budget)", int(m.group(2)),
                rnd(pct(gap, latest["budget_usd"])))
    dw = next((x for x in c.json("vendors/vendors.json")["vendors"] if x.get("billed_via")), None)
    m = re.search(r"right-size \(~\$(\d+\.\d)k/month.*?would leave ~\$(\d+\.\d)k/month \(~(\d+)%\) over", w["note"])
    if m and dw and dw.get("right_size"):
        dw_monthly = dw["right_size"]["annual_saving_usd"] / 12
        c.check(f, "note: Datawatch right-size ($k/month)", float(m.group(1)), rnd(dw_monthly / 1000, 1))
        c.check(f, "note: gap left after the Datawatch right-size too ($k/month)", float(m.group(2)),
                rnd((gap - dw_monthly) / 1000, 1))
        c.check(f, "note: gap left after the Datawatch right-size too (% of budget)", int(m.group(3)),
                rnd(pct(gap - dw_monthly, latest["budget_usd"])))


def check_savings_plan(c):
    """compute-sp-1yr: coverage, the lapse cost, and the saving against August's run-rate
    and against on-demand, all from the stated discount. Returns the run-rate saving
    ($/month), or None when the plan carries no discount."""
    f = "finops/commitments.json"
    sp = next((x for x in c.json(f)["commitments"] if x["id"] == "compute-sp-1yr"), None)
    if not sp or "discount_vs_on_demand_pct" not in sp:
        return None
    d = sp["discount_vs_on_demand_pct"] / 100
    eligible, committed = sp["eligible_compute_monthly_usd"], sp["committed_monthly_usd"]
    c.check(f, "compute-sp-1yr coverage_pct = committed / eligible", sp["coverage_pct"], rnd(pct(committed, eligible)))
    lapse = committed * d / (1 - d)
    run_rate = (sp["target_coverage_pct"] - sp["coverage_pct"]) / 100 * eligible * d
    c.check(f, "compute-sp-1yr lapse_cost_monthly_usd = committed x d / (1 - d)", sp["lapse_cost_monthly_usd"], lapse, tol=1)
    c.check(f, "compute-sp-1yr saving_vs_run_rate_monthly_usd = extra coverage x eligible x d",
            sp["saving_vs_run_rate_monthly_usd"], run_rate, tol=1)
    c.check(f, "compute-sp-1yr saving_vs_on_demand_monthly_usd = lapse cost + run-rate saving",
            sp["saving_vs_on_demand_monthly_usd"], lapse + run_rate, tol=1)
    m = re.search(r"~\$(\d+)k/year against August's run-rate", sp["recommendation"])
    c.check(f, "compute-sp-1yr recommendation states the run-rate saving", bool(m), True)
    if m:
        c.check(f, "compute-sp-1yr recommendation: ~$Nk/year against August's run-rate", int(m.group(1)),
                rnd(run_rate * 12 / 1000))
    m = re.search(r"~\$(\d+)k/year against letting the plan lapse", sp["recommendation"])
    if m:
        c.check(f, "compute-sp-1yr recommendation: ~$Nk/year against a lapse", int(m.group(1)),
                rnd((lapse + run_rate) * 12 / 1000))
    m = re.search(r"\+\$(\d+)k/month", sp["risk_if_no_action"])
    if m:
        c.check(f, "compute-sp-1yr risk_if_no_action: +$Nk/month", int(m.group(1)), rnd(lapse / 1000))
    return run_rate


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
    check_vendor_pricing(c, v, hist)
    cal = c.json("calendar/business-events.json")["events"]
    for e in cal:
        if e["id"].endswith("-notice"):
            vid = e["id"][: -len("-notice")]
            if vid in by_id:
                c.check(f"calendar/business-events.json vs {f}", f"{e['id']} date",
                        e["date"], by_id[vid]["notice_deadline"])


def check_vendor_pricing(c, vendors, hist):
    """Structured pricing: the contract cost is the platform fee plus seats x seat price; a
    right-size states its cost and saving, and every "~$Nk" saving in the notes rounds to it.
    A vendor billed through the cloud bill names the line, the line names it back, and
    the latest month x 12 is the contract cost (it is the same money: count it once)."""
    f = "vendors/vendors.json"
    cs = c.json("finops/cloud-spend.json")
    lines = cs.get("passthrough_lines", {})
    for x in vendors:
        p = x.get("pricing")
        if p:
            c.check(f, f"{x['id']} annual_cost_usd = platform fee + seats x seat price", x["annual_cost_usd"],
                    p["platform_fee_usd"] + p["per_seat_usd"] * x["seats_licensed"])
            rs = x.get("right_size")
            if rs:
                after = p["platform_fee_usd"] + p["per_seat_usd"] * rs["to_seats"]
                c.check(f, f"{x['id']} right_size.annual_cost_usd at {rs['to_seats']} seats", rs["annual_cost_usd"], after)
                c.check(f, f"{x['id']} right_size.annual_saving_usd", rs["annual_saving_usd"], x["annual_cost_usd"] - after)
                texts = [(f, x.get("notes", ""))]
                h = hist.get(x["id"], {})
                texts.append(("vendors/usage-history.json", h.get("recommendation", "")))
                for where, text in texts:
                    for m in re.finditer(r"~\$(\d+)k", text):
                        c.check(where, f"{x['id']} '~${m.group(1)}k' saving matches the pricing",
                                int(m.group(1)), rnd(rs["annual_saving_usd"] / 1000))
        via = x.get("billed_via")
        if via:
            line = via["line"]
            latest = cs["months"][-1]
            c.check(f"{f} vs finops/cloud-spend.json", f"{x['id']} billed via cloud line '{line}' names it back",
                    lines.get(line, {}).get("vendor_id"), x["id"])
            c.check(f"{f} vs finops/cloud-spend.json", f"{x['id']} {latest['month']} {line} x 12 = annual cost",
                    latest["by_service"].get(line, 0) * 12, x["annual_cost_usd"])
    ids = {x["id"] for x in vendors}
    for line, rec in lines.items():
        c.check("finops/cloud-spend.json", f"passthrough line '{line}' names a vendor in vendors.json",
                rec.get("vendor_id") in ids, True)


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


# Meetings per week for each cadence word (cadence is free text, docs/SOURCES.md).
PER_WEEK = {"daily": 5, "weekly": 1, "fortnightly": 0.5, "biweekly": 0.5, "bi-weekly": 0.5,
            "monthly": 1 / WEEKS_PER_MONTH, "quarterly": 1 / (3 * WEEKS_PER_MONTH)}
CADENCE_WORD = re.compile(r"\b(" + "|".join(sorted(PER_WEEK, key=len, reverse=True)) + r")\b", re.I)


def per_week_of(text, who):
    """Meetings per week for a free-text cadence ("weekly, Mondays 30 min", "quarterly")."""
    m = CADENCE_WORD.search(text)
    if not m:
        raise ValueError(f"{who}: cannot read a cadence from {text!r}")
    return PER_WEEK[m.group(1).lower()]


def minutes_of(text, who):
    """A meeting length written in a cadence ("30 min", "1 hour", "1.5 h")."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(min|minutes?|hours?|hrs?|h)\b", text, re.I)
    if not m:
        raise ValueError(f"{who}: cannot read a meeting length from {text!r}")
    return float(m.group(1)) * (1 if m.group(2).lower().startswith("m") else 60)


def check_meetings(c):
    """Marc's recurring hours/week, rebuilt from meeting cadences and the
    lead profiles' 1:1 cadence, against the number quoted in observations."""
    mt = c.json("meetings.json")
    minutes = 0.0
    for m in mt["meetings"]:
        if not m["marc_attends"]:
            continue
        if m["id"] == "weekly-1-1s":
            for lid in lead_ids(c):
                cad = c.frontmatter(f"leads/{lid}.md")["one_on_one_cadence"]
                who = f"leads/{lid}.md one_on_one_cadence"
                minutes += per_week_of(cad, who) * minutes_of(cad, who)
            continue
        minutes += per_week_of(m["cadence"], f"meetings.json {m['id']}") * m["duration_min"]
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


# ----------------------------------------------------------------------
# New source keys (plan todo-list-features, Formats A): field lists and
# the figures each fixture states. One function per key.
# ----------------------------------------------------------------------
HORIZON_DAYS = 90  # ops-calendar's forward view


def parse_date(c, where, label, value):
    """An ISO date, or None (and a failure) if it doesn't parse."""
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        c.failures.append(f"{where}: {label} {value!r} is not an ISO date")
        return None


def fields_ok(c, where, rec, required, optional=(), dates=(), label=None):
    """Field-list check for one record: every required field present (pass
    `source` in required; every record carries one), nothing outside
    required + optional, and every date field present parses as an ISO date."""
    if not isinstance(rec, dict):
        c.failures.append(f"{where}: {label or 'record'} is not an object")
        return False
    label = label or rec.get("id") or rec.get("key") or "record"
    allowed = set(required) | set(optional)
    missing = [f for f in required if f not in rec]
    unknown = sorted(set(rec) - allowed)
    c.check(where, f"{label} has fields {', '.join(required)}", missing, [])
    c.check(where, f"{label} has no fields outside the field list", unknown, [])
    for f in dates:
        if rec.get(f) is not None:
            parse_date(c, where, f"{label} {f}", rec[f])
    return not missing


def person_ids(c):
    return set(c.json("people/names.json")["people"])


def squad_of(c):
    """person id -> squad id, for engineers and leads."""
    out = {r["id"]: r["squad"] for r in c.json("career/engineers.json")["engineers"]}
    for lid in lead_ids(c):
        out[lid] = c.frontmatter(f"leads/{lid}.md")["squad"]
    return out


def last_workday_on_or_before(d):
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def check_commitments_todo(c):
    f = "commitments/todo.json"
    items = c.json(f)["items"]
    for r in items:
        fields_ok(c, f, r, ("id", "title", "section", "do", "quick", "related", "source"),
                  ("due", "added", "parent"), dates=("do", "due", "added"))
    ids = [r["id"] for r in items]
    c.check(f, "item ids are unique", len(ids), len(set(ids)))
    for r in items:
        if "parent" in r:
            c.check(f, f"{r['id']} parent exists", r["parent"] in ids, True)
    goals = {g["goal_id"] for g in c.json("plan/onboarding.json")["goals"]}
    for r in items:
        for ref in r.get("related", []):
            if re.fullmatch(r"G\d+-\d+", ref):
                c.check(f, f"{r['id']} related goal {ref} is in plan/onboarding.json", ref in goals, True)
    # planted for tests (mock-data/README.md)
    c.check(f, "at least 25 items", len(items) >= 25, True)
    c.check(f, "some items are quick", any(r["quick"] for r in items), True)
    c.check(f, "some open items name the 'Platform sync' group meeting",
            any("Platform sync" in r["title"] for r in items if r["section"] != "Done"), True)
    c.check(f, "some Done items link an onboarding goal",
            any(r["section"] == "Done" and any(g in goals for g in r["related"]) for r in items), True)


def check_one_on_ones(c):
    files = sorted((c.data / "one-on-ones").glob("*.json"))
    names = person_ids(c)
    seen = {}
    subs = {
        "open_topics": (("text", "source"), (), ()),
        "follow_ups": (("text", "owner", "source"), ("by",), ("by",)),
        "skills_interests": (("text", "date", "source"), (), ("date",)),
        "log": (("date", "title", "source"), (), ("date",)),
        "performance_notes": (("text", "date", "source"), (), ("date",)),
        "framework_notes": (("text", "date", "source"), (), ("date",)),
    }
    for p in files:
        f = f"one-on-ones/{p.name}"
        r = c.json(f)
        fields_ok(c, f, r, ("person_id", "relationship", "open_topics", "follow_ups", "skills_interests", "log", "source"),
                  ("team", "performance_notes", "framework_notes"), label=p.stem)
        c.check(f, "file name = person_id", r.get("person_id"), p.stem)
        c.check(f, "person_id is in people/names.json", r.get("person_id") in names, True)
        c.check(f, "relationship is manager / lead / skip / peer",
                r.get("relationship") in ("manager", "lead", "skip", "peer"), True)
        seen.setdefault(r.get("relationship"), []).append(p.stem)
        for field, (req, opt, dates) in subs.items():
            for i, s in enumerate(r.get(field, [])):
                fields_ok(c, f, s, req, opt, dates, label=f"{field}[{i}]")
        for i, fu in enumerate(r.get("follow_ups", [])):
            c.check(f, f"follow_ups[{i}] owner is a person id", fu.get("owner") in names, True)
    # planted: one manager, two leads, two skip-level engineers, one peer
    c.check("one-on-ones/", "relationships (manager, lead, skip, peer)",
            [len(seen.get(k, [])) for k in ("manager", "lead", "skip", "peer")], [1, 2, 2, 1])


TRANSCRIPT_HEADER = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.S)


def read_transcript(path):
    """A transcript file: a `key: value` header block (repeatable `fact: <line> | <text>`),
    then body lines numbered `NNN `. Returns (header, {line number: text})."""
    text = path.read_text(encoding="utf-8-sig")
    m = TRANSCRIPT_HEADER.match(text)
    if not m:
        raise FixtureError(f"no header block in {path}")
    head, facts = {}, []
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = (x.strip() for x in line.split(":", 1))
        if k == "fact":
            ref, _, txt = v.partition("|")
            facts.append({"ref": ref.strip(), "text": txt.strip()})
        else:
            head[k] = v
    head["facts"] = facts
    if "attendee_ids" in head:
        head["attendee_ids"] = [x.strip() for x in head["attendee_ids"].split(",") if x.strip()]
    lines = {}
    for line in m.group(2).splitlines():
        n = re.match(r"^(\d{3})\s", line)
        if n:
            lines[int(n.group(1))] = line
    return head, lines


def check_transcripts(c):
    files = sorted((c.data / "transcripts").glob("*.md"))
    names = person_ids(c)
    facts = []
    for p in files:
        f = f"transcripts/{p.name}"
        head, lines = read_transcript(p)
        facts += [x["text"] for x in head["facts"]]
        fields_ok(c, f, head, ("date", "title", "attendee_ids", "transcript_path", "facts", "source"),
                  ("organizer", "notes_path"), dates=("date",), label=p.stem)
        c.check(f, "transcript_path names this file", head.get("transcript_path"), f)
        c.check(f, "lines are numbered 1..n with no gaps", sorted(lines), list(range(1, len(lines) + 1)))
        for a in head.get("attendee_ids", []) + ([head["organizer"]] if "organizer" in head else []):
            c.check(f, f"attendee {a} is in people/names.json", a in names, True)
        for fact in head["facts"]:
            c.check(f, f"fact ref {fact['ref']} is a line in the transcript",
                    fact["ref"].isdigit() and int(fact["ref"]) in lines, True)
    c.check("transcripts/", "two transcripts", len(files), 2)
    # planted: a fact that contradicts a commitments.todo due date (T-004 says 2026-09-30)
    todo = {r["id"]: r for r in c.json("commitments/todo.json")["items"]}
    c.check("transcripts/ vs commitments/todo.json", "a fact moves T-004's due date (2026-09-30 -> 2026-09-23)",
            todo.get("T-004", {}).get("due") == "2026-09-30"
            and any("2026-09-23" in x and "headcount" in x for x in facts), True)


def check_calendar_events(c):
    f = "calendar/events.json"
    cal = c.json(f)
    names = person_ids(c)
    lo = dt.date.fromisoformat(cal["window"]["start"])
    hi = dt.date.fromisoformat(cal["window"]["end"])
    for i, e in enumerate(cal["events"]):
        label = f"event {i} ({e.get('title')})"
        fields_ok(c, f, e, ("start", "end", "title", "organizer_id", "attendee_count", "recurring", "my_response",
                            "focus_block", "source"), ("series_id", "recorded"), label=label)
        try:
            s, t = dt.datetime.fromisoformat(e["start"]), dt.datetime.fromisoformat(e["end"])
        except (KeyError, TypeError, ValueError):
            c.failures.append(f"{f}: {label} start/end are not ISO date-times")
            continue
        c.check(f, f"{label} ends after it starts, same day", t > s and s.date() == t.date(), True)
        c.check(f, f"{label} is inside the stated window", lo <= s.date() <= hi, True)
        c.check(f, f"{label} recurring = has series_id", e.get("recurring"), "series_id" in e)
        c.check(f, f"{label} organizer is in people/names.json", e.get("organizer_id") in names, True)
        c.check(f, f"{label} my_response is organizer / accepted / tentative / declined",
                e.get("my_response") in ("organizer", "accepted", "tentative", "declined"), True)
        if e.get("focus_block"):
            c.check(f, f"{label} focus block is solo", e.get("attendee_count"), 1)
    # planted: organizers from engineering and product; recorded set both ways
    orgs = {e.get("organizer_id") for e in cal["events"]}
    c.check(f, "organizers include product (pm-lee) and engineering (a lead)",
            "pm-lee" in orgs and bool(orgs & set(lead_ids(c))), True)
    c.check(f, "recording flag set both ways", {e["recorded"] for e in cal["events"] if "recorded" in e}, {True, False})


def check_plan_onboarding(c):
    f = "plan/onboarding.json"
    plan = c.json(f)
    start = dt.date.fromisoformat(plan["plan_start"])
    todo_ids = {r["id"] for r in c.json("commitments/todo.json")["items"]}
    for g in plan["goals"]:
        fields_ok(c, f, g, ("goal_id", "text", "plan_ref", "phase", "deadline", "evidence_rule", "linked_items", "source"),
                  dates=("deadline",), label=g.get("goal_id"))
        gid = g.get("goal_id")
        c.check(f, f"{gid} phase is 30 / 60 / 90", g.get("phase") in (30, 60, 90), True)
        c.check(f, f"{gid} id matches its phase", str(gid).startswith(f"G{g.get('phase')}-"), True)
        if g.get("phase") in (30, 60, 90):
            want = last_workday_on_or_before(start + dt.timedelta(days=g["phase"]))
            c.check(f, f"{gid} deadline = last workday on or before plan_start + {g['phase']} days",
                    g.get("deadline"), want.isoformat())
        c.check(f, f"{gid} source points at plan_ref", str(g.get("source")).endswith(f":{g.get('plan_ref')}"), True)
        for t in g.get("linked_items", []):
            c.check(f, f"{gid} linked item {t} is in commitments/todo.json", t in todo_ids, True)
    for i, m in enumerate(plan["measures"]):
        fields_ok(c, f, m, ("text", "baseline_by", "linked_items", "source"), dates=("baseline_by",),
                  label=f"measures[{i}]")
        for t in m.get("linked_items", []):
            c.check(f, f"measures[{i}] linked item {t} is in commitments/todo.json", t in todo_ids, True)
    # planted: exactly one goal with no evidence anywhere (G60-3)
    c.check(f, "goals with no linked items", [g.get("goal_id") for g in plan["goals"] if not g.get("linked_items")],
            ["G60-3"])


def check_people_names(c):
    f = "people/names.json"
    doc = c.json(f)
    names = doc["people"]
    c.check(f, "has source", "source" in doc, True)
    c.check(f, "display names are unique", len(set(names.values())), len(names))
    c.check(f, "31 person ids, as mock-data/README.md says (jo-reyes included)", len(names), 31)  # HB-124
    for r in c.json("career/engineers.json")["engineers"]:
        c.check(f"{f} vs career/engineers.json", f"{r['id']} name", names.get(r["id"]), r["name"])
    for lid in lead_ids(c):
        c.check(f"{f} vs leads/", f"{lid} name", names.get(lid), c.frontmatter(f"leads/{lid}.md")["name"])
    c.check(f"{f} vs org.json", "director", names.get("marc"), c.json("org.json")["director"])
    # the on-call rota names people by display name; each must map back to an id
    rota = c.json("incidents/oncall-rota.json")
    shown = {n for w in rota["rota"] for n in (w.get("primary"), w.get("secondary")) if n}
    shown |= {n for p in rota["pools"].values() for n in p["responders"]}
    for n in sorted(shown):
        c.check(f"{f} vs incidents/oncall-rota.json", f"'{n}' has an id", n in names.values(), True)
    for extra in ("vp-morgan", "pm-lee", "sam-okafor"):
        c.check(f, f"covers {extra}", extra in names, True)
    cust = doc["customers"]
    c.check(f, "three customers, unique", (len(cust), len(set(cust))), (3, 3))


def check_people_leave(c):
    f = "people/leave.json"
    doc = c.json(f)
    names, squads = person_ids(c), squad_of(c)
    for r in doc["leave"]:
        label = f"{r.get('person_id')} {r.get('start')}"
        if not fields_ok(c, f, r, ("person_id", "team", "start", "end", "kind", "source"), dates=("start", "end"),
                         label=label):
            continue
        c.check(f, f"{label} person is in people/names.json", r["person_id"] in names, True)
        c.check(f, f"{label} team = the person's squad", r["team"], squads.get(r["person_id"]))
        c.check(f, f"{label} start <= end", r["start"] <= r["end"], True)
    # The freeze window lives in calendar/business-events.json now (check_freeze_window); one source of truth.
    c.check(f, "no freeze_window here (the freeze is a calendar.business-events event)", "freeze_window" in doc, False)
    # planted: exactly one on-call week where the on-call person is on leave (lee-park, week of 2026-09-08)
    names_to_id = {v: k for k, v in c.json("people/names.json")["people"].items()}
    clashes = []
    for w in c.json("incidents/oncall-rota.json")["rota"]:
        ws = dt.date.fromisoformat(w["week_of"])
        we = ws + dt.timedelta(days=6)
        for role in ("primary", "secondary"):
            pid = names_to_id.get(w.get(role))
            for r in doc["leave"]:
                if r.get("person_id") == pid and r["start"] <= we.isoformat() and r["end"] >= ws.isoformat():
                    clashes.append(f"{pid} {w['week_of']}")
    c.check(f"{f} vs incidents/oncall-rota.json", "on-call weeks with the on-call person on leave",
            clashes, ["lee-park 2026-09-08"])


def next_anniversary(start, as_of):
    """The first anniversary of `start` on or after `as_of` (None before the first one)."""
    for year in (as_of.year, as_of.year + 1):
        try:
            d = start.replace(year=year)
        except ValueError:  # a 29 February start
            d = dt.date(year, 3, 1)
        if d >= as_of:
            return d if d.year > start.year else None
    return None


def check_people_dates(c):
    f = "people/dates.json"
    doc = c.json(f)
    as_of = dt.date.fromisoformat(doc["as_of"])
    rows = doc["people"]
    names = person_ids(c)
    tenure = {r["id"]: r["tenure_years"] for r in c.json("career/engineers.json")["engineers"]}
    for lid in lead_ids(c):
        tenure[lid] = years_from_text(c.frontmatter(f"leads/{lid}.md")["tenure_at_company"])
    good = []
    for r in rows:
        pid = r.get("person_id")
        if not fields_ok(c, f, r, ("person_id", "start_date", "opt_out", "source"), ("birthday",), ("start_date",),
                         label=pid):
            continue
        try:
            dt.date.fromisoformat(r["start_date"])
        except (TypeError, ValueError):
            continue
        good.append(r)
        c.check(f, f"{pid} is in people/names.json", pid in names, True)
        if "birthday" in r:
            ok = bool(re.fullmatch(r"\d{2}-\d{2}", str(r["birthday"])))
            if ok:
                try:
                    dt.date(2024, *map(int, r["birthday"].split("-")))  # a leap year, so 02-29 is valid
                except ValueError:
                    ok = False
            c.check(f, f"{pid} birthday is MM-DD", ok, True)
        if pid in tenure:
            years = (as_of - dt.date.fromisoformat(r["start_date"])).days / 365.25
            c.check(f, f"{pid} start_date agrees with stated tenure ({tenure[pid]} years)",
                    round(years, 2), tenure[pid], tol=0.1)
    ids = [r.get("person_id") for r in rows]
    c.check(f, "person ids are unique", len(ids), len(set(ids)))
    # planted: one anniversary in the 90-day window (lee-park), one opted-out person with one (sam-okafor)
    in_window = {True: [], False: []}
    for r in good:
        a = next_anniversary(dt.date.fromisoformat(r["start_date"]), as_of)
        if a and (a - as_of).days <= HORIZON_DAYS:
            in_window[bool(r["opt_out"])].append(r["person_id"])
    c.check(f, "work anniversaries in the next 90 days (not opted out)", in_window[False], ["lee-park"])
    c.check(f, "work anniversaries in the next 90 days (opted out)", in_window[True], ["sam-okafor"])


def check_credentials(c):
    f = "credentials/expiry.json"
    doc = c.json(f)
    as_of = dt.date.fromisoformat(doc["as_of"])
    squads = {s["id"] for s in c.json("org.json")["squads"]}
    soon = []
    for r in doc["credentials"]:
        if not fields_ok(c, f, r, ("id", "system", "owner_team", "expires", "kind", "source"), dates=("expires",)):
            continue
        c.check(f, f"{r['id']} owner_team is a squad", r["owner_team"] in squads, True)
        d = parse_date(c, f, f"{r['id']} expires", r["expires"])
        if d and (d - as_of).days <= HORIZON_DAYS:
            soon.append(r["id"])
    ids = [r.get("id") for r in doc["credentials"]]
    c.check(f, "credential ids are unique", len(ids), len(set(ids)))
    c.check(f, "credentials expiring in the next 90 days", soon, ["CRED-02"])


def check_principles(c):
    f = "principles.json"
    rows = c.json(f)["principles"]
    for r in rows:
        if fields_ok(c, f, r, ("id", "text", "kind", "source")):
            c.check(f, f"{r['id']} kind is principle / initiative test",
                    r["kind"] in ("principle", "initiative test"), True)
    ids = [r.get("id") for r in rows]
    c.check(f, "principle ids are unique", len(ids), len(set(ids)))


def check_drop_fields(c):
    """`performance` is a Drop field of career.engineers: every engineer record
    carries it (so the loader test has something to drop) and no other fixture
    does: no JSON fixture at any depth, and no Markdown fixture in its header
    block (HB-123)."""
    eng = c.json("career/engineers.json")["engineers"]
    c.check("career/engineers.json", "every engineer has performance", all("performance" in r for r in eng), True)

    def has_key(node, key):
        if isinstance(node, dict):
            return key in node or any(has_key(v, key) for v in node.values())
        if isinstance(node, list):
            return any(has_key(v, key) for v in node)
        return False
    for p in sorted(c.data.rglob("*.json")):
        rel = p.relative_to(c.data).as_posix()
        if rel == "career/engineers.json":
            continue
        try:
            node = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as e:
            raise FixtureError(f"invalid JSON in {p}: {e}")
        c.check(rel, "has no `performance` field (a career.engineers Drop field)", has_key(node, "performance"), False)
    # A Markdown fixture's fields are its header block between the first two `---` lines (HB-123).
    for p in sorted(c.data.rglob("*.md")):
        rel = p.relative_to(c.data).as_posix()
        if rel == "README.md":
            continue
        try:
            lines = p.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeDecodeError) as e:
            raise FixtureError(f"can't read {p}: {e}")
        if not lines or lines[0].strip() != "---":
            continue
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), len(lines))
        found = any(re.match(r"\s*performance\s*:", line, re.I) for line in lines[1:end])
        c.check(rel, "has no `performance` field (a career.engineers Drop field)", found, False)


F_DATA1_CHECKS = [
    check_people_names, check_commitments_todo, check_one_on_ones, check_transcripts, check_calendar_events,
    check_plan_onboarding, check_people_leave, check_people_dates, check_credentials, check_principles,
    check_drop_fields,
]


# ----------------------------------------------------------------------
# operations, delivery and code keys (incidents.escalations, incidents.reviews,
# policies.incident, alerts.rules, work.*, repos.settings, quality.sonar,
# ci.usage, decisions, org.ownership-claims, release.checklists,
# security.findings, code.activity, tools.ai-adoption)
#
# Each fixture is checked against its field list in docs/SOURCES.md (required
# fields present, nothing unknown, ISO dates, `source` on every record), its
# cross-references, and every derived figure it states.
# ----------------------------------------------------------------------
NOW_UTC = dt.datetime(2026, 9, 1, tzinfo=dt.timezone.utc)  # open escalations count up to here
SQUADS = ("ledger", "platform", "growth", "mobile")
QUALITY_GATE_CHECK = "sonar/quality-gate"
RELEASE_STAGES = ["scope", "handoff", "tester entry", "PO sign-off", "tester exit",
                  "go/no-go and deploy", "post-release"]
TICKET_KEY = re.compile(r"^(LED|PLT|GRW|MOB)-\d+$")
# Planted gaps documented in mock-data/README.md ("Planted for tests").
CLAIMED_REPOS_NOT_IN_SETTINGS = {"legacy-billing"}   # archived repo still in the team-topology config
CLAIMED_PEOPLE_NOT_IN_ROSTER = {"jo-reyes"}       # left in June, still in the team-topology config
# The support-triage match test (E19), fixed before the data is read: which code
# module each support cluster's complaints land in.
CODE_SUPPORT_MAP = {
    "payments-api/src/webhooks/": "TICK-PAY-01",
    "web-checkout/src/decline/": "TICK-CHK-01",
    "mobile-app/sdk/analytics/": "TICK-MOB-01",
    "auth-service/src/refresh/": "TICK-AUTH-01",
    "growth-web/src/activity-feed/": "TICK-PERF-01",
    "data-pipelines/export/": "TICK-RPT-01",
    "settlement-engine/src/tax/": "TICK-BILL-01",
}


class Problems:
    """Collects record-level problems for one fixture and records a single
    pass/fail for it, so a 75-ticket file is one line in the report."""

    def __init__(self, c, where, what):
        self.c, self.where, self.what, self.items = c, where, what, []

    def fields(self, label, rec, required, optional=()):
        if not isinstance(rec, dict):
            self.items.append(f"{label}: not an object")
            return False
        missing = sorted(set(required) - set(rec))
        unknown = sorted(set(rec) - set(required) - set(optional))
        if missing:
            self.items.append(f"{label}: missing {missing}")
        if unknown:
            self.items.append(f"{label}: unknown fields {unknown}")
        return not missing

    def date(self, label, value, kind="date"):
        try:
            if kind == "date":
                dt.date.fromisoformat(value)
            else:
                dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (TypeError, ValueError, AttributeError):
            self.items.append(f"{label}: {value!r} is not an ISO {kind}")

    def need(self, ok, msg):
        if not ok:
            self.items.append(msg)

    def done(self):
        shown = self.items[:8] + ([f"... and {len(self.items) - 8} more"] if len(self.items) > 8 else [])
        self.c.check(self.where, self.what, shown, [])


def _utc(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _hours(a, b):
    return (_utc(b) - _utc(a)).total_seconds() / 3600


def roster_ids(c):
    """Person ids on the HR roster stand-in: career.engineers plus the leads in org."""
    ids = {e["id"]: e["squad"] for e in c.json("career/engineers.json")["engineers"]}
    ids.update({s["lead"]: s["id"] for s in c.json("org.json")["squads"]})
    return ids


def ticket_keys(c):
    return {t["key"] for t in c.json("work/tickets.json")["tickets"]}


def incident_ids(c):
    return {p.stem for p in (c.data / "incidents").glob("INC-*.md")}


def check_incident_policy(c):
    f = "policies/incident.json"
    pol = c.json(f)
    p = Problems(c, f, "field list")
    p.fields("policy", pol, {"as_of", "source", "pickup_sla_hours", "update_interval_hours",
                             "channel_required", "severity_triggers"}, {"description"})
    p.date("as_of", pol.get("as_of"))
    for t in pol.get("severity_triggers", []):
        p.fields(f"trigger {t.get('severity')}", t, {"severity", "escalate_to", "within_minutes", "source"})
    for prio in pol.get("channel_required", []):
        p.need(prio in pol["pickup_sla_hours"], f"channel_required names unknown priority {prio}")
    p.need(set(pol["pickup_sla_hours"]) == set(pol["update_interval_hours"]),
           "pickup_sla_hours and update_interval_hours cover different priorities")
    p.done()


def check_escalations(c):
    f = "incidents/escalations.json"
    data = c.json(f)
    pol = c.json("policies/incident.json")
    tickets, incs = ticket_keys(c), incident_ids(c)
    p = Problems(c, f, "field list, dates and cross-references")
    required = {"key", "summary", "created", "priority", "team", "type", "status", "linked",
                "first_response", "updates", "history", "pickup_hours", "time_in_status", "source"}
    optional = {"resolved", "severity", "root_cause", "product", "channel", "customer", "customer_impact"}
    for e in data["escalations"]:
        k = e.get("key", "?")
        if not p.fields(k, e, required, optional):
            continue
        for fld in ("created", "first_response", "resolved"):
            if fld in e:
                p.date(f"{k} {fld}", e[fld], "datetime")
        for u in e["updates"]:
            p.date(f"{k} update", u, "datetime")
        p.need(e["priority"] in pol["pickup_sla_hours"], f"{k}: priority {e['priority']} not in policies.incident")
        p.need(e["team"] in SQUADS, f"{k}: unknown team {e['team']}")
        p.need((e["status"] == "resolved") == ("resolved" in e), f"{k}: status {e['status']} vs resolved field")
        for ref in e["linked"]:
            ok = ref in tickets if TICKET_KEY.match(ref) else ref in incs
            p.need(ok, f"{k}: linked {ref} is not a work.tickets key or an incident file")
        for h in e["history"]:
            p.fields(f"{k} history", h, {"status", "at"})
        p.need(e["source"] == k, f"{k}: source should be the ticket key")
    p.done()

    # Derived figures: pickup_hours and time_in_status from first_response and history.
    for e in data["escalations"]:
        k = e["key"]
        c.check(f, f"{k} pickup_hours = first_response - created", e["pickup_hours"],
                round(_hours(e["created"], e["first_response"]), 2), tol=0.01)
        hist = e["history"]
        derived = {}
        for i, h in enumerate(hist):
            if i + 1 < len(hist):
                derived[h["status"]] = round(_hours(h["at"], hist[i + 1]["at"]), 2)
            elif h["status"] != "resolved":
                derived[h["status"]] = round((NOW_UTC - _utc(h["at"])).total_seconds() / 3600, 2)
        c.check(f, f"{k} time_in_status = history durations", e["time_in_status"], derived)
        c.check(f, f"{k} history starts at created", hist[0]["at"], e["created"])

    # Every ticket labelled `escalation` is linked from an escalation, and back.
    linked = {t for e in data["escalations"] for t in e["linked"] if TICKET_KEY.match(t)}
    labelled = {t["key"] for t in c.json("work/tickets.json")["tickets"] if "escalation" in t["labels"]}
    c.check(f"{f} vs work/tickets.json", "tickets labelled escalation = tickets escalations link",
            sorted(labelled), sorted(linked))


def check_reviews(c):
    f = "incidents/reviews.json"
    data = c.json(f)
    tickets, people = ticket_keys(c), roster_ids(c)
    escs = {e["key"] for e in c.json("incidents/escalations.json")["escalations"]}
    p = Problems(c, f, "field list, dates and cross-references")
    for r in data["reviews"]:
        rid = r.get("id", "?")
        if not p.fields(rid, r, {"id", "date", "kind", "escalation_keys", "actions", "source"}, {"title"}):
            continue
        p.date(f"{rid} date", r["date"])
        p.need(r["kind"] in ("pir", "rca", "retro"), f"{rid}: kind {r['kind']!r}")
        for k in r["escalation_keys"]:
            p.need(k in escs, f"{rid}: escalation {k} not in incidents.escalations")
        for a in r["actions"]:
            p.fields(f"{rid} action", a, {"text"}, {"owner_id", "ticket"})
            if "ticket" in a:
                p.need(a["ticket"] in tickets, f"{rid}: action ticket {a['ticket']} not in work.tickets")
            if "owner_id" in a:
                p.need(a["owner_id"] in people, f"{rid}: owner {a['owner_id']} not on the roster")
    p.done()


def check_alerts(c):
    f = "alerts/rules.json"
    p = Problems(c, f, "field list")
    for a in c.json(f)["alerts"]:
        aid = a.get("id", "?")
        if not p.fields(aid, a, {"id", "name", "service", "fires_30d", "actioned_30d", "source"},
                        {"owner_team", "route"}):
            continue
        p.need(a["actioned_30d"] <= a["fires_30d"], f"{aid}: actioned more often than it fired")
        if "owner_team" in a:
            p.need(a["owner_team"] in SQUADS, f"{aid}: unknown owner_team {a['owner_team']}")
    p.done()


def check_tickets(c):
    f = "work/tickets.json"
    tix = c.json(f)["tickets"]
    sprints = {s["id"] for s in c.json("org.json")["sprints"]}
    people = roster_ids(c)
    boards = {b["team"]: b for b in c.json("work/boards.json")["boards"]}
    p = Problems(c, f, "field list, dates and cross-references")
    required = {"key", "summary", "type", "priority", "status", "status_category", "created", "updated",
                "team", "labels", "components", "fix_versions", "sprints", "time_in_status", "source"}
    optional = {"resolution", "resolved", "story_points", "parent", "assignee_id",
                "has_acceptance_criteria", "description_words"}
    keys = [t.get("key") for t in tix]
    p.need(len(keys) == len(set(keys)), "duplicate ticket keys")
    for t in tix:
        k = t.get("key", "?")
        if not p.fields(k, t, required, optional):
            continue
        for fld in ("created", "updated", "resolved"):
            if fld in t:
                p.date(f"{k} {fld}", t[fld])
        p.need(t["team"] in SQUADS, f"{k}: unknown team {t['team']}")
        p.need(t["status_category"] in ("to-do", "in-progress", "done"), f"{k}: status_category {t['status_category']!r}")
        p.need((t["status_category"] == "done") == ("resolved" in t), f"{k}: done tickets, and only they, have resolved")
        for s in t["sprints"]:
            p.need(s in sprints, f"{k}: sprint {s} not in org.json")
        if "assignee_id" in t:
            p.need(t["assignee_id"] in people, f"{k}: assignee {t['assignee_id']} not on the roster")
        if "parent" in t:
            p.need(t["parent"] in keys, f"{k}: parent {t['parent']} not a ticket")
        if t["team"] in boards:
            p.need(t["status"] in boards[t["team"]]["columns"], f"{k}: status {t['status']!r} is not a column on the {t['team']} board")
        p.need(t["source"] == k, f"{k}: source should be the ticket key")
    p.done()
    # Derived: whole days in each status add up to the ticket's age (to resolved, or to today).
    bad = []
    for t in tix:
        end = dt.date.fromisoformat(t.get("resolved") or TODAY.isoformat())
        age = (end - dt.date.fromisoformat(t["created"])).days
        if sum(t["time_in_status"].values()) != age:
            bad.append(f"{t['key']}: {sum(t['time_in_status'].values())} != {age}")
        if t["status_category"] != "done" and t["status"] not in t["time_in_status"]:
            bad.append(f"{t['key']}: current status {t['status']} has no time_in_status entry")
    c.check(f, "time_in_status days add up to each ticket's age", bad, [])


def check_boards(c):
    f = "work/boards.json"
    p = Problems(c, f, "field list")
    boards = c.json(f)["boards"]
    for b in boards:
        bid = b.get("id", "?")
        if not p.fields(bid, b, {"id", "team", "order_by", "columns", "wip_limits", "source"}):
            continue
        p.need(set(b["wip_limits"]) <= set(b["columns"]), f"{bid}: WIP limit on a column the board does not have")
    p.done()
    c.check(f, "one board per squad", sorted(b["team"] for b in boards), sorted(SQUADS))


def check_repos(c):
    f = "repos/settings.json"
    people = roster_ids(c)
    p = Problems(c, f, "field list and dates")
    for r in c.json(f)["repos"]:
        name = r.get("repo", "?")
        if not p.fields(name, r, {"repo", "teams", "default_branch", "branch_count", "protected",
                                  "dependabot_alerts", "codeowners", "pr_template", "workflows", "as_of", "source"},
                        {"open_alerts"}):
            continue
        p.date(f"{name} as_of", r["as_of"])
        for t in r["teams"]:
            p.need(t in SQUADS, f"{name}: unknown team {t}")
        p.need(r["dependabot_alerts"] or "open_alerts" not in r, f"{name}: open_alerts given with Dependabot off")
        for b in r["protected"]:
            p.fields(f"{name} protected", b, {"branch", "required_checks", "bypass"})
            for who in b.get("bypass", []):
                p.need(who in people, f"{name}: bypass {who} not on the roster")
        for w in r["workflows"]:
            p.fields(f"{name} workflow", w, {"file", "runner_os", "fetch_depth", "cancel_in_progress", "path_filters"},
                     {"branches"})
            p.need(w.get("runner_os") in ("linux", "windows", "macos"), f"{name}: runner_os {w.get('runner_os')!r}")
    p.done()


def check_sonar(c):
    f = "quality/sonar.json"
    projects = c.json(f)["projects"]
    repos = {r["repo"]: r for r in c.json("repos/settings.json")["repos"]}
    p = Problems(c, f, "field list and cross-references")
    for pr in projects:
        name = pr.get("project", "?")
        if not p.fields(name, pr, {"project", "repo", "gate", "gate_builtin", "conditions", "issues_by_severity",
                                   "as_of", "source"},
                        {"new_coverage", "coverage", "scanner_version", "mutation_score", "team"}):
            continue
        p.date(f"{name} as_of", pr["as_of"])
        p.need(pr["repo"] in repos, f"{name}: repo {pr['repo']} not in repos.settings")
        if "team" in pr and pr["repo"] in repos:
            p.need(pr["team"] in repos[pr["repo"]]["teams"], f"{name}: team {pr['team']} does not own {pr['repo']}")
        for cond in pr["conditions"]:
            p.fields(f"{name} condition", cond, {"metric", "op", "threshold"})
            p.need(cond.get("op") in ("lt", "gt"), f"{name}: op {cond.get('op')!r}")
    p.done()
    # A gate is one definition: every project on it states the same conditions.
    gates = {}
    for pr in projects:
        gates.setdefault(pr["gate"], []).append(pr)
    for g, prs in gates.items():
        c.check(f, f"gate '{g}' has the same conditions and builtin flag on every project",
                len({json.dumps([x["conditions"], x["gate_builtin"]], sort_keys=True) for x in prs}), 1)
    # mutation_score is the squad's latest mutation_score_pct in quality-signals.
    qs = c.json("quality/quality-signals.json")["squads"]
    for pr in projects:
        if "mutation_score" in pr:
            c.check(f"{f} vs quality/quality-signals.json", f"{pr['project']} mutation_score",
                    pr["mutation_score"], qs[pr["team"]][-1]["mutation_score_pct"])


def check_ci_usage(c):
    f = "ci/usage.json"
    data = c.json(f)
    rates = data["rates"]
    repos = {r["repo"]: {w["file"].rsplit("/", 1)[-1]: w for w in r["workflows"]}
             for r in c.json("repos/settings.json")["repos"]}
    p = Problems(c, f, "field list and cross-references")
    for u in data["usage"]:
        label = f"usage {u.get('repo')}/{u.get('workflow')}"
        if not p.fields(label, u, {"repo", "workflow", "runner_sku", "minutes", "cost", "period", "source"}):
            continue
        for x in u["period"]:
            p.date(f"{label} period", x)
        p.need(u["runner_sku"] in rates, f"{label}: no rate for {u['runner_sku']}")
        p.need(u["workflow"] in repos.get(u["repo"], {}), f"{label}: workflow not in repos.settings")
    run_ids = {r.get("source"): r for r in data["runs"]}
    for r in data["runs"]:
        label = f"run {r.get('source')}"
        if not p.fields(label, r, {"repo", "workflow", "runner_os", "minutes", "cancelled_superseded", "source"},
                        {"duplicate_of"}):
            continue
        wf = repos.get(r["repo"], {}).get(r["workflow"])
        p.need(wf is not None, f"{label}: {r['repo']}/{r['workflow']} not in repos.settings")
        if wf:
            p.need(wf["runner_os"] == r["runner_os"], f"{label}: runner_os differs from the workflow's")
        if "duplicate_of" in r:
            dup = run_ids.get(r["duplicate_of"])
            p.need(dup is not None and dup["repo"] == r["repo"], f"{label}: duplicate_of {r['duplicate_of']} is not a run in the same repo")
    p.done()
    # Derived: each usage row's minutes are the sum of its runs; cost = minutes x rate.
    for u in data["usage"]:
        runs = [r for r in data["runs"] if r["repo"] == u["repo"] and r["workflow"] == u["workflow"]]
        c.check(f, f"{u['repo']}/{u['workflow']} minutes = sum of runs", u["minutes"], sum(r["minutes"] for r in runs))
        c.check(f, f"{u['repo']}/{u['workflow']} cost = minutes x rate", u["cost"],
                round(u["minutes"] * rates[u["runner_sku"]], 2), tol=0.005)
        c.check(f, f"{u['repo']}/{u['workflow']} sku OS = runs' OS", {r["runner_os"] for r in runs},
                {u["runner_sku"].split("-")[0]})


def check_decisions(c):
    f = "decisions/decisions.json"
    tickets = ticket_keys(c)
    people = roster_ids(c)
    principle_ids = None
    if (c.data / "principles.json").exists():  # the principles source, when present
        principle_ids = {x.get("id") for x in c.json("principles.json").get("principles", [])}
    p = Problems(c, f, "field list and cross-references")
    for x in c.json(f)["decisions"]:
        xid = x.get("id", "?")
        if not p.fields(xid, x, {"id", "kind", "date", "title", "question", "options", "principles", "open",
                                 "status", "source"},
                        {"decision", "measure", "owner_id", "links"}):
            continue
        p.date(f"{xid} date", x["date"])
        p.need(x["kind"] in ("decision", "notice"), f"{xid}: kind {x['kind']!r}")
        p.need(x["status"] in ("proposed", "decided", "superseded"), f"{xid}: status {x['status']!r}")
        p.need((x["status"] == "decided") <= ("decision" in x), f"{xid}: decided but no decision")
        if "owner_id" in x:
            p.need(x["owner_id"] in people, f"{xid}: owner {x['owner_id']} not on the roster")
        for pr in x["principles"]:
            p.fields(f"{xid} principle", pr, {"id", "stance"})
            p.need(pr.get("stance") in ("upholds", "breaks"), f"{xid}: stance {pr.get('stance')!r}")
            if principle_ids is not None:
                p.need(pr.get("id") in principle_ids, f"{xid}: principle {pr.get('id')} not in principles.json")
        for link in x.get("links", []):
            if TICKET_KEY.match(link):
                p.need(link in tickets, f"{xid}: link {link} not in work.tickets")
            else:
                p.need(re.match(r"^pr:[a-z0-9-]+#\d+$", link) is not None, f"{xid}: link {link!r} is neither a ticket nor pr:<repo>#<n>")
    p.done()


def check_ownership_claims(c):
    f = "org/ownership-claims.json"
    repos = {r["repo"] for r in c.json("repos/settings.json")["repos"]}
    systems = {s["id"] for s in c.json("architecture/service-map.json")["services"]}
    people = roster_ids(c)
    p = Problems(c, f, "field list and cross-references")
    for cl in c.json(f)["claims"]:
        label = f"{cl.get('unit_kind')} {cl.get('unit_id')} ({cl.get('source')})"
        if not p.fields(label, cl, {"unit_kind", "unit_id", "owner_team", "source", "as_of"}, {"workstream"}):
            continue
        p.date(f"{label} as_of", cl["as_of"])
        p.need(cl["owner_team"] is None or cl["owner_team"] in SQUADS, f"{label}: unknown owner_team {cl['owner_team']}")
        kind, unit = cl["unit_kind"], cl["unit_id"]
        if kind == "repo":
            p.need(unit in repos or unit in CLAIMED_REPOS_NOT_IN_SETTINGS, f"{label}: repo not in repos.settings")
        elif kind == "path":
            p.need(unit.split("/", 1)[0] in repos, f"{label}: path's repo not in repos.settings")
        elif kind == "system":
            p.need(unit in systems, f"{label}: system not in architecture.service-map")
        elif kind == "person":
            p.need(unit in people or unit in CLAIMED_PEOPLE_NOT_IN_ROSTER, f"{label}: person not on the roster")
        elif kind != "workstream":
            p.items.append(f"{label}: unit_kind {kind!r}")
    p.done()


def check_release_checklists(c):
    f = "release/checklists.json"
    data = c.json(f)
    people = roster_ids(c)
    p = Problems(c, f, "field list, dates and cross-references")
    lists = {}
    for cl in data["checklists"]:
        label = f"{cl.get('team')} {cl.get('kind')}"
        if not p.fields(label, cl, {"team", "kind", "stages", "has_rollback", "has_post_release_monitoring", "source"},
                        {"go_no_go_owner"}):
            continue
        lists[(cl["team"], cl["kind"])] = cl
        p.need(cl["kind"] in ("release", "hotfix"), f"{label}: kind {cl['kind']!r}")
        p.need([s.get("name") for s in cl["stages"]] == RELEASE_STAGES, f"{label}: stages are not the seven in order")
        for s in cl["stages"]:
            for it in s.get("items", []):
                p.fields(f"{label} item", it, {"text", "evidence_required"})
        if "go_no_go_owner" in cl:
            p.need(cl["go_no_go_owner"] in people, f"{label}: go/no-go owner not on the roster")
    c.check(f, "5 releases, as mock-data/README.md says (checkout-2026.09.22 included)",
            len(data["releases"]), 5)  # HB-124
    for r in data["releases"]:
        v = r.get("version", "?")
        if not p.fields(v, r, {"version", "teams", "date", "checklist_team", "steps_done", "source"}):
            continue
        p.date(f"{v} date", r["date"])
        p.need(r["checklist_team"] in r["teams"], f"{v}: checklist_team is not one of its teams")
        cl = lists.get((r["checklist_team"], "release"))
        p.need(cl is not None, f"{v}: no release checklist for {r['checklist_team']}")
        items = {(s["name"], it["text"]) for s in (cl or {}).get("stages", []) for it in s["items"]}
        for st in r["steps_done"]:
            p.fields(f"{v} step", st, {"stage", "item"}, {"evidence", "skipped_reason"})
            p.need((st.get("stage"), st.get("item")) in items, f"{v}: step {st.get('item')!r} is not on the checklist")
            p.need(("evidence" in st) != ("skipped_reason" in st), f"{v}: step {st.get('item')!r} needs evidence or a skip reason")
    p.done()
    # Derived: the two flags say what the stage items say.
    for (team, kind), cl in lists.items():
        go = next(s for s in cl["stages"] if s["name"] == "go/no-go and deploy")
        post = next(s for s in cl["stages"] if s["name"] == "post-release")
        c.check(f, f"{team} {kind} has_rollback = a rollback item exists", cl["has_rollback"],
                any("rollback" in it["text"].lower() for it in go["items"]))
        c.check(f, f"{team} {kind} has_post_release_monitoring = a monitoring item exists",
                cl["has_post_release_monitoring"], any("monitoring" in it["text"].lower() for it in post["items"]))


def check_security_findings(c):
    f = "security/findings.json"
    repos = {r["repo"] for r in c.json("repos/settings.json")["repos"]}
    tickets = ticket_keys(c)
    p = Problems(c, f, "field list and cross-references")
    for x in c.json(f)["findings"]:
        xid = x.get("id", "?")
        if not p.fields(xid, x, {"id", "repo", "summary", "severity", "source"}, {"owner_team", "ticket"}):
            continue
        p.need(x["repo"] in repos, f"{xid}: repo {x['repo']} not in repos.settings")
        p.need(x["severity"] in ("critical", "high", "medium", "low"), f"{xid}: severity {x['severity']!r}")
        if "ticket" in x:
            p.need(x["ticket"] in tickets, f"{xid}: ticket {x['ticket']} not in work.tickets")
        if "owner_team" in x:
            p.need(x["owner_team"] in SQUADS, f"{xid}: unknown owner_team {x['owner_team']}")
    p.done()


def check_code_activity(c):
    f = "code/activity.json"
    mods = c.json(f)["modules"]
    repos = {r["repo"] for r in c.json("repos/settings.json")["repos"]}
    clusters = {x["id"] for x in c.json("support/tickets.json")["clusters"]}
    p = Problems(c, f, "field list and cross-references")
    paths = {f"{m.get('repo')}/{m.get('path')}": m for m in mods}
    for m in mods:
        label = f"{m.get('repo')}/{m.get('path')}"
        if not p.fields(label, m, {"repo", "path", "churn_90d", "defects_90d", "owner_team", "co_change", "source"}):
            continue
        p.need(m["repo"] in repos, f"{label}: repo not in repos.settings")
        p.need(m["owner_team"] in SQUADS, f"{label}: unknown owner_team {m['owner_team']}")
        p.need(m["defects_90d"] <= m["churn_90d"], f"{label}: more defect fixes than commits")
        for cc in m["co_change"]:
            p.fields(f"{label} co_change", cc, {"path", "count"})
            p.need(cc.get("path") in paths, f"{label}: co_change {cc.get('path')} is not a module")
    for path, cid in CODE_SUPPORT_MAP.items():
        p.need(path in paths, f"CODE_SUPPORT_MAP: {path} is not a module")
        p.need(cid in clusters, f"CODE_SUPPORT_MAP: {cid} is not a support.tickets cluster")
    p.done()
    # Derived: co-change counts are the same seen from either side.
    for label, m in paths.items():
        for cc in m["co_change"]:
            other = paths.get(cc["path"])
            if other:
                back = next((x["count"] for x in other["co_change"] if x["path"] == label), None)
                c.check(f, f"co_change {label} <-> {cc['path']} is symmetric", cc["count"], back)


PR_STATES = ("open", "merged", "closed")
PR_REF = re.compile(r"^[a-z0-9-]+#\d+$")
# Planted: a decision-log PR link the code host doesn't hold (mock-data/README.md).
DECISION_PRS_NOT_IN_SOURCE = {"pr:payments-api#540"}


def check_pull_requests(c):
    f = "code/pull-requests.json"
    data = c.json(f)
    prs = data["pull_requests"]
    repos = {r["repo"] for r in c.json("repos/settings.json")["repos"]}
    people = person_ids(c)
    roster = roster_ids(c)
    released_on = {r["version"]: r["date"] for r in c.json("release/checklists.json")["releases"]}
    window = data["window"]
    p = Problems(c, f, "field list, dates and cross-references")
    by_ref = {}
    for x in prs:
        ref = f"{x.get('repo')}#{x.get('number')}"
        if not p.fields(ref, x, {"repo", "number", "title", "author_id", "team", "state", "opened", "merged", "updated",
                                 "release", "released", "reverted_by", "source"}, {"reverts"}):
            continue
        p.need(ref not in by_ref, f"{ref}: listed twice")
        by_ref[ref] = x
        for k in ("opened", "updated", "merged", "released"):
            if x[k] is not None:
                p.date(f"{ref} {k}", x[k])
        p.need(x["repo"] in repos, f"{ref}: repo not in repos.settings")
        p.need(x["author_id"] in people, f"{ref}: author {x['author_id']} not in people.names")
        p.need(x["state"] in PR_STATES, f"{ref}: state {x['state']!r}")
        p.need((x["state"] == "merged") == (x["merged"] is not None), f"{ref}: state and merged disagree")
        # team is the author's squad, or null for an author outside the squads
        p.need(x["team"] == roster.get(x["author_id"]), f"{ref}: team {x['team']} is not the author's squad")
        p.need(x["source"] == f"github:{x['repo']}/pull/{x['number']}", f"{ref}: source does not name the PR")
        dates = [d for d in (x["opened"], x["merged"], x["released"]) if d]
        p.need(dates == sorted(dates), f"{ref}: opened <= merged <= released does not hold")
        p.need(x["updated"] == max(dates + [x["updated"]]), f"{ref}: updated is before another date on the PR")
        p.need(x["released"] is None or (x["merged"] and x["release"]), f"{ref}: released with no merge or release")
        if x["release"] in released_on and x["released"] is not None:
            p.need(x["released"] == released_on[x["release"]], f"{ref}: released is not {x['release']}'s date")
        if x["merged"]:
            p.need(window["start"] <= x["merged"] <= window["end"], f"{ref}: merged outside the window")
        else:
            p.need(x["state"] == "open", f"{ref}: not merged and not open (the list holds merges and open PRs)")
    # One date per release version; a revert points back at what it reverts.
    when = {}
    for ref, x in by_ref.items():
        if x["released"]:
            when.setdefault(x["release"], set()).add(x["released"])
        if x["reverted_by"] is not None:
            r = by_ref.get(x["reverted_by"])
            p.need(r is not None and r.get("reverts") == ref, f"{ref}: reverted_by {x['reverted_by']} does not revert it")
            p.need(r is None or (r["merged"] or "") >= (x["merged"] or ""), f"{ref}: reverted before it merged")
        if "reverts" in x:
            p.need(PR_REF.match(x["reverts"]) is not None and by_ref.get(x["reverts"], {}).get("reverted_by") == ref,
                   f"{ref}: reverts {x['reverts']}, which does not name it as reverted_by")
    for version, dates in when.items():
        p.need(len(dates) == 1, f"release {version}: PRs give {len(dates)} release dates")
    # The decision log's PR links resolve here, apart from the planted dangling one.
    for d in c.json("decisions/decisions.json")["decisions"]:
        for link in d.get("links", []):
            if link.startswith("pr:") and link not in DECISION_PRS_NOT_IN_SOURCE:
                p.need(link[3:] in by_ref, f"decisions {d['id']}: {link} not in code.pull-requests")
            if link in DECISION_PRS_NOT_IN_SOURCE:
                p.need(link[3:] not in by_ref, f"decisions {d['id']}: planted dangling {link} is in the source")
    p.done()
    # Planted figures (mock-data/README.md "Planted for tests").
    team_merged = [x for x in by_ref.values() if x["merged"] and x["team"]]
    for team, want in (("ledger", (8, 2)), ("platform", (7, 1)), ("growth", (9, 2)), ("mobile", (5, 1))):
        changes = [x for x in team_merged if x["team"] == team and "reverts" not in x]
        c.check(f, f"{team}: merged PRs (reverts left out) and how many were reverted",
                (len(changes), sum(1 for x in changes if x["reverted_by"])), want)
    unreleased_reverts = sorted(ref for ref, x in by_ref.items() if "reverts" in x and x["merged"] and not x["released"])
    c.check(f, "reverts merged but not released", unreleased_reverts,
            ["auth-service#416", "growth-web#667", "mobile-app#320"])
    marc = sorted((x["merged"], ref) for ref, x in by_ref.items() if x["author_id"] == "marc" and x["merged"])
    c.check(f, "the plan owner's first merged PR (plan.onboarding owner)", marc[:1], [("2026-07-15", "ci-pipeline#72")])


def check_support_trends(c):
    f = "support/trends.json"
    data = c.json(f)
    repos = {r["repo"] for r in c.json("repos/settings.json")["repos"]}
    clusters = {x["id"]: x for x in c.json("support/tickets.json")["clusters"]}
    esc_products = {e.get("product") for e in c.json("incidents/escalations.json")["escalations"] if e.get("product")}
    p = Problems(c, f, "field list, weeks and cross-references")
    products = {}
    for x in data["products"]:
        pid = x.get("id", "?")
        if not p.fields(pid, x, {"id", "name", "repos", "teams", "clusters", "escalation_products", "source"}):
            continue
        products[pid] = x
        for r in x["repos"]:
            p.need(r in repos, f"{pid}: repo {r} not in repos.settings")
        for t in x["teams"]:
            p.need(t in SQUADS, f"{pid}: unknown team {t}")
        for cl in x["clusters"]:
            p.need(cl in clusters, f"{pid}: cluster {cl} not in support.tickets")
    owned = [r for x in products.values() for r in x["repos"]]
    p.need(len(owned) == len(set(owned)), "a repo reaches two products")
    claimed = [cl for x in products.values() for cl in x["clusters"]]
    p.need(len(claimed) == len(set(claimed)), "a support cluster sits in two products")
    covered = {e for x in products.values() for e in x["escalation_products"]}
    p.need(esc_products <= covered, f"escalation products with no support product: {sorted(esc_products - covered)}")
    start, end = dt.date.fromisoformat(data["window"]["start"]), dt.date.fromisoformat(data["window"]["end"])
    weeks = []
    w = start
    while w <= end:
        weeks.append(w.isoformat())
        w += dt.timedelta(weeks=1)
    p.need(start.weekday() == 0 and end.weekday() == 6, "window must run Monday to Sunday")
    series = {}
    for r in data["weekly"]:
        label = f"{r.get('product')} {r.get('week')}"
        if not p.fields(label, r, {"product", "week", "tickets", "csat_pct", "csat_responses", "source"}):
            continue
        p.date(label, r["week"])
        p.need(r["product"] in products, f"{label}: unknown product")
        p.need(0 <= r["csat_pct"] <= 100, f"{label}: csat_pct out of 0-100")
        p.need(r["tickets"] >= 0 and r["csat_responses"] >= 0, f"{label}: negative count")
        series.setdefault(r["product"], []).append(r)
    for pid in products:
        p.need([r["week"] for r in series.get(pid, [])] == weeks, f"{pid}: weeks are not every Monday of the window, in order")
    p.done()
    # Derived: the August weeks hold the August clusters' tickets, product by product.
    aug = [w for w in weeks if "2026-08-03" <= w <= "2026-08-24"]
    for pid, x in products.items():
        c.check(f, f"{pid}: tickets in the weeks of 2026-08-03 to 2026-08-24 = its support.tickets clusters' count",
                sum(r["tickets"] for r in series.get(pid, []) if r["week"] in aug),
                sum(clusters[cl]["count"] for cl in x["clusters"] if cl in clusters))


def check_ai_adoption(c):
    f = "tools/ai-adoption.json"
    p = Problems(c, f, "field list")
    for t in c.json(f)["tools"]:
        name = t.get("tool", "?")
        if not p.fields(name, t, {"tool", "seats", "sdlc_stages", "source"}, {"usage"}):
            continue
        if "usage" in t:
            p.fields(f"{name} usage", t["usage"], {"active_users_30d", "source"})
            p.need(t["usage"].get("active_users_30d", 0) <= t["seats"], f"{name}: more active users than seats")
    p.done()


def check_freeze_window(c):
    """The release freeze is one dated event in calendar.business-events (`freeze: true`, `date` to
    `end`), and the fixtures that plan around it agree with it."""
    f = "calendar/business-events.json"
    freezes = [e for e in c.json(f)["events"] if e.get("freeze") is True]
    c.check(f, "exactly one release freeze event", [e.get("id") for e in freezes], ["release-freeze-2026-09"])
    if len(freezes) != 1:
        return
    e = freezes[0]
    start, end = parse_date(c, f, "freeze date", e.get("date")), parse_date(c, f, "freeze end", e.get("end"))
    if not (start and end):
        return
    c.check(f, "freeze starts on or before it ends", start <= end, True)
    win = c.json("planning/capacity.json")["hours_view"]["window"]
    c.check(f"{f} vs planning/capacity.json", "hours_view window = the freeze", (win["start"], win["end"]),
            (e["date"], e["end"]))
    # planted: exactly one release dated inside the freeze
    inside = [r["version"] for r in c.json("release/checklists.json")["releases"]
              if start <= dt.date.fromisoformat(r["date"]) <= end]
    c.check(f"{f} vs release/checklists.json", "releases dated inside the freeze", inside, ["checkout-2026.09.22"])
    # planted: working days of leave inside the freeze, per team (mock-data/README.md)
    lost = {}
    for r in c.json("people/leave.json")["leave"]:
        d, last = max(dt.date.fromisoformat(r["start"]), start), min(dt.date.fromisoformat(r["end"]), end)
        while d <= last:
            if d.weekday() < 5:
                lost[r["team"]] = lost.get(r["team"], 0) + 1
            d += dt.timedelta(days=1)
    c.check(f"{f} vs people/leave.json", "leave weekdays inside the freeze per team", lost,
            {"growth": 10, "mobile": 7, "ledger": 6, "platform": 2})


def check_flaky_tests(c):
    """quality.flaky-tests: field list, cross-references to repos.settings and org, counts that
    make sense, and the planted results in mock-data/README.md."""
    f = "quality/flaky-tests.json"
    data = c.json(f)
    repos = {r["repo"]: r for r in c.json("repos/settings.json")["repos"]}
    p = Problems(c, f, "field list, dates and cross-references")
    p.need(isinstance(data.get("window_days"), int) and data["window_days"] > 0, "window_days is not a positive whole number")
    p.date("as_of", data.get("as_of"))
    tests = data["tests"]
    for t in tests:
        name = t.get("id", "?")
        if not p.fields(name, t, {"id", "test", "repo", "team", "owner_team", "runs", "flaky_failures", "first_seen",
                                  "quarantined", "source"}):
            continue
        p.date(f"{name} first_seen", t["first_seen"])
        p.need(str(t["first_seen"]) <= data["as_of"], f"{name}: first seen after as_of")
        p.need(t["repo"] in repos, f"{name}: repo {t['repo']} not in repos.settings")
        if t["repo"] in repos:
            p.need(t["team"] in repos[t["repo"]]["teams"], f"{name}: team {t['team']} does not own {t['repo']}")
        p.need(t["owner_team"] is None or t["owner_team"] in SQUADS, f"{name}: unknown owner_team {t['owner_team']!r}")
        p.need(isinstance(t["quarantined"], bool), f"{name}: quarantined is not true/false")
        ok = all(isinstance(t[k], int) and not isinstance(t[k], bool) and t[k] >= 0 for k in ("runs", "flaky_failures"))
        p.need(ok, f"{name}: runs and flaky_failures must be whole numbers")
        p.need(not ok or 0 < t["flaky_failures"] <= t["runs"], f"{name}: flaky_failures must be 1..runs")
    p.done()
    ids = [t.get("id") for t in tests]
    c.check(f, "test ids are unique", len(ids), len(set(ids)))
    # The teams rank the same way as flaky_test_rate_pct in quality-signals (latest sprint), though the units differ.
    runs, fails = {}, {}
    for t in tests:
        runs[t["team"]] = runs.get(t["team"], 0) + t["runs"]
        fails[t["team"]] = fails.get(t["team"], 0) + t["flaky_failures"]
    mine = sorted(runs, key=lambda s: -fails[s] / runs[s])
    qs = c.json("quality/quality-signals.json")["squads"]
    theirs = sorted(qs, key=lambda s: -qs[s][-1]["flaky_test_rate_pct"])
    c.check(f"{f} vs quality/quality-signals.json", "teams rank the same by flake rate", mine, theirs)
    # planted (mock-data/README.md "Planted for tests")
    as_of = dt.date.fromisoformat(data["as_of"])
    c.check(f, "planted: totals (tests, runs, flaky failures)", (len(tests), sum(runs.values()), sum(fails.values())),
            (15, 5830, 221))
    c.check(f, "planted: flaky failures per team", fails, {"growth": 143, "ledger": 46, "mobile": 23, "platform": 9})
    c.check(f, "planted: quarantined", [t["id"] for t in tests if t["quarantined"]], ["FT-02", "FT-05", "FT-08", "FT-11"])
    c.check(f, "planted: no owner team", [t["id"] for t in tests if not t["owner_team"]], ["FT-05"])
    c.check(f, "planted: owned by another team", [t["id"] for t in tests if t["owner_team"] and t["owner_team"] != t["team"]],
            ["FT-06", "FT-13"])
    c.check(f, "planted: first seen 90+ days before as_of",
            [t["id"] for t in tests if (as_of - dt.date.fromisoformat(t["first_seen"])).days >= 90],
            ["FT-01", "FT-02", "FT-05", "FT-11"])
    c.check(f, "planted: FT-13 is the analytics SDK test in the disputed mobile-app/sdk/analytics/ path",
            any(cl.get("unit_id") == "mobile-app/sdk/analytics/" for cl in c.json("org/ownership-claims.json")["claims"]),
            True)


OPS_CHECKS = [
    check_incident_policy, check_escalations, check_reviews, check_alerts, check_tickets, check_boards,
    check_repos, check_sonar, check_ci_usage, check_decisions, check_ownership_claims,
    check_release_checklists, check_security_findings, check_code_activity, check_ai_adoption,
    check_freeze_window, check_flaky_tests,
    check_pull_requests, check_support_trends,
]


CHECKS = [
    check_org, check_dependency_edges, check_engineers, check_leads, check_tenure_and_attrition,
    check_capacity_and_demand, check_tech_debt, check_cloud_spend, check_waste, check_okrs,
    check_support, check_risks, check_knowledge, check_vendors, check_oncall, check_quality,
    check_hiring, check_meetings, check_initiative, check_weekend_dates,
]
CHECKS += F_DATA1_CHECKS  # new source keys (todo-list-features)
CHECKS += OPS_CHECKS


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
