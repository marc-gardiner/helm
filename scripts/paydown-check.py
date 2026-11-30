#!/usr/bin/env python3
"""Who leads, reviews and covers each tech-debt paydown package, and the seniority rule (tech-debt).

    python scripts/paydown-check.py [--config PATH] [--squad ID] [--json | --fact FACT-ID]

Reads the `paydown.packages` of `quality.tech-debt` (each: id, item, domain,
lead_id, reviewer_id?, cover_id?, source). For each package:

  lead / reviewer / cover   the person id, or "gap" (missing, or the same person as the lead)
  domain owner              the team that owns the package's domain: the world-model snapshot
                            in <output_dir> when there is one (the newest valid
                            `world-model-<date>.json`; see team_data.find_snapshot), else `org.ownership-claims`.
                            When the claims disagree or name no owner, the debt item's squad
                            is used and the report says so
  most senior               is the lead at the highest engineer level (`career.engineers`,
                            E2-E5) on the owning team? Leads (TL levels) are not compared.
                            "unknown" (and a flag) when the lead is on no roster
  cover needed              yes when the lead is the most senior: escalations go to them,
                            so someone must take those while they lead the package

Fact ids: paydown.packages, paydown.reviewer-gaps, paydown.cover-gaps,
paydown.cover-gaps-needed, paydown.lead-most-senior, and per package
paydown.<id>.{lead,reviewer,cover,most-senior,owner}. Read-only. Standard library only.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import team_data as td  # noqa: E402


def run(cfg, squad=None):
    debt = td.load("quality.tech-debt", cfg)
    notes = []
    if debt is None:
        return {}, {"notes": ["no data for quality.tech-debt"], "packages": []}
    plan = (debt.get("paydown") or {}).get("packages")
    if not plan:
        notes.append("quality.tech-debt has no paydown plan (paydown.packages): nothing to check")
        plan = []
    items = {i.get("id"): i for i in debt.get("items", [])}
    people = td.roster(cfg)
    if not any(not p["lead"] for p in people.values()):
        notes.append("no data for career.engineers: seniority not checked")
    own = td.Ownership(cfg)
    notes.extend(own.skipped)  # a snapshot passed over (unreadable, or check-snapshot rejects it)
    notes.append({"snapshot": f"domain owners from the snapshot {own.snapshot}",
                  "claims": "no snapshot: domain owners from org.ownership-claims",
                  "none": "no data for org.ownership-claims and no snapshot: owner = the debt item's squad"}[own.basis])
    rows, facts = [], {}
    for pkg in plan:
        item = items.get(pkg.get("item")) or {}
        owner, status = own.owner(pkg.get("domain"))
        team = owner if status == "agreed" else item.get("squad")
        if squad and team != squad:
            continue
        lead = pkg.get("lead_id")
        reviewer = pkg.get("reviewer_id")
        cover = pkg.get("cover_id")
        reviewer_cell = reviewer if reviewer and reviewer != lead else "gap"
        cover_cell = cover if cover and cover != lead else "gap"
        engineers = {pid: p for pid, p in people.items() if p["team"] == team and not p["lead"]}
        top = max((td.LEVEL_RANK.get(p.get("level"), 0) for p in engineers.values()), default=0)
        seniors = sorted(pid for pid, p in engineers.items() if top and td.LEVEL_RANK.get(p.get("level"), 0) == top)
        if not lead:
            senior = "gap"
        elif not seniors:
            senior = "unknown"
        elif lead not in people:
            senior = "unknown"  # HB-224: their level isn't known, so "no" would be a guess
        else:
            senior = "yes" if lead in seniors else "no"
        need_cover = senior == "yes"
        flags = []
        if not lead:
            flags.append("no lead")
        if reviewer_cell == "gap":
            flags.append("no reviewer")
        if cover_cell == "gap" and need_cover:
            flags.append("most senior leads it and nobody covers their escalations")
        if lead and seniors and lead not in people:
            flags.append(f"lead {lead} is not on the roster (career.engineers or org): seniority unknown")
        if lead and people.get(lead, {}).get("team") not in (None, team):
            flags.append(f"lead is on {people[lead]['team']}, not the owning team")
        rows.append({"id": pkg.get("id"), "item": pkg.get("item"), "title": pkg.get("title") or item.get("title"),
                     "domain": pkg.get("domain"), "domain_status": status, "owner": team,
                     "lead": lead or "gap", "reviewer": reviewer_cell, "cover": cover_cell,
                     "most_senior": senior, "senior_level": next(
                         (k for k, v in td.LEVEL_RANK.items() if v == top), None),
                     "cover_needed": need_cover, "flags": flags, "source": pkg.get("source")})
        pid = pkg.get("id")
        facts[f"paydown.{pid}.lead"] = lead or "gap"
        facts[f"paydown.{pid}.reviewer"] = reviewer_cell
        facts[f"paydown.{pid}.cover"] = cover_cell
        facts[f"paydown.{pid}.most-senior"] = senior
        facts[f"paydown.{pid}.owner"] = team or "unknown"
    facts["paydown.packages"] = len(rows)
    facts["paydown.reviewer-gaps"] = sum(1 for r in rows if r["reviewer"] == "gap")
    facts["paydown.cover-gaps"] = sum(1 for r in rows if r["cover"] == "gap")
    facts["paydown.cover-gaps-needed"] = sum(1 for r in rows if r["cover"] == "gap" and r["cover_needed"])
    facts["paydown.lead-most-senior"] = sum(1 for r in rows if r["most_senior"] == "yes")
    return facts, {"notes": notes, "packages": rows, "ownership_basis": own.basis, "snapshot": own.snapshot}


def table(info):
    out = [f"Note: {n}" for n in info["notes"]]
    rows = [[r["id"], r["item"], r["domain"], r["owner"] if r["domain_status"] == "agreed"
             else f"{r['owner']}: {r['domain_status']}, so the item's squad", r["lead"], r["reviewer"],
             r["cover"], r["most_senior"], "; ".join(r["flags"]) or "-"] for r in info["packages"]]
    out.append(td.md_table(["Package", "Item", "Domain", "Owner", "Lead", "Reviewer", "Cover",
                            "Lead most senior", "Flags"], rows))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--squad", help="only packages whose domain this squad owns")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", help="print one fact's value only")
    args = ap.parse_args(argv)
    td.reconfigure()
    try:
        cfg, _ = td.open_config(args.config)
        facts, info = run(cfg, args.squad)
    except td.ls.SourceError as e:
        print(f"paydown-check: {e}", file=sys.stderr)
        return 1
    return td.finish(args, facts, info, lambda: table(info))


if __name__ == "__main__":
    sys.exit(main())
