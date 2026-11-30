#!/usr/bin/env python3
"""Effective bus factor per system and a teaching pair for each at-risk one (knowledge-map).

    python scripts/bus-factor.py [--config PATH] [--squad ID] [--compare REPORT] [--json | --fact FACT-ID]

Reads `knowledge.ownership` through the loader, so a `fields` map in the config
renames a real bus-factor export's fields to Helm's (`id`, `squad`, `primary`, ...).
Effective bus factor (knowledge-map phase 1): each primary counts 1; a primary who
is a squad lead counts 0.5; a primary who is high flight risk counts 0.5; a
high-flight-risk secondary is not coverage; no coverage at all is -0.5. Flight risk
is skipped (and said so) when `career.retention-signals` has no data.

At risk = nobody owns it ("none": raw bus factor 0 or no named primary), raw bus
factor 1 ("hard"), or effective below 2 ("one departure away"), ranked in that
order. A "none" system has no one to teach: its teacher is "gap" and its learner
is picked from the same-squad pool below (or "gap"). Teaching pair for the others: the teacher is the primary whose knowledge is most likely
to walk out (a lead or high flight risk first); the learner is the first secondary
who counts as coverage, else the same-squad engineer at E3 or above with the
fewest system roles (then lower flight risk, then longer tenure). A system the
source already pairs (`systems[].learner`) keeps that pair, unless that learner is
the teacher, another primary or high flight risk (then the pair is picked as above
and an adjustment says why). Owner team is checked
against `org.ownership-claims` (or the world-model snapshot in <output_dir>: the
newest `world-model-<date>.json` there that check-snapshot.py passes, matched with
or without its `system:` / `repo:` prefix; see team_data.find_snapshot).

--compare REPORT checks a hand-run report (the pilot): which at-risk systems the
report does not mention, and which systems it mentions that are not at risk
here. The new report explains each difference.

Fact ids: knowledge.systems, knowledge.no-owner, knowledge.hard-bf1 (raw exactly 1),
knowledge.one-away,
knowledge.compare.missing and knowledge.compare.extra (with --compare),
knowledge.raw.<system>, knowledge.effective.<system>, knowledge.teacher.<system>,
knowledge.learner.<system>. Read-only. Standard library only.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import team_data as td  # noqa: E402


def weight(pid, people, risk_of):
    p = people.get(pid) or {}
    if p.get("lead"):
        return 0.5, "lead"
    if risk_of(pid) == "high":
        return 0.5, "high flight risk"
    return 1.0, ""


def run(cfg, squad=None):
    data = td.load("knowledge.ownership", cfg)
    notes = []
    if data is None:
        return {}, {"notes": ["no data for knowledge.ownership"], "systems": [], "ownership_basis": None}
    people = td.roster(cfg)
    signals = td.retention(cfg)
    if signals is None:
        notes.append("no data for career.retention-signals: flight-risk adjustment skipped")
        risk_of = lambda pid: "low"  # noqa: E731
    else:
        risk_of = lambda pid: td.flight_risk(pid, people, signals)  # noqa: E731
    own = td.Ownership(cfg)
    notes.extend(own.skipped)  # a snapshot passed over (unreadable, or check-snapshot rejects it)
    if own.basis == "none":
        notes.append("no data for org.ownership-claims: owner team not checked")
    elif own.basis == "claims":
        notes.append("no snapshot: owner team checked against org.ownership-claims")
    systems = [s for s in data.get("systems", []) if not squad or s.get("squad") == squad]
    roles = {}
    for s in data.get("systems", []):
        for pid in list(s.get("primary") or []) + list(s.get("secondary") or []):
            roles[pid] = roles.get(pid, 0) + 1
    facts, rows = {}, []
    for s in systems:
        sid = s.get("id")
        primary = list(s.get("primary") or [])
        secondary = list(s.get("secondary") or [])
        raw = s.get("bus_factor", len(primary))
        parts, why = [], []
        for pid in primary:
            w, reason = weight(pid, people, risk_of)
            parts.append(w)
            if reason:
                why.append(f"{pid} {reason}: 0.5")
        cover = [pid for pid in secondary if risk_of(pid) != "high"]
        for pid in secondary:
            if pid not in cover:
                why.append(f"secondary {pid} is high flight risk: not coverage")
        eff = sum(parts) - (0.5 if not cover else 0)
        if not cover:
            why.append("no coverage: -0.5")
        # Nobody owns it (raw 0 or no named primary) is its own tier, ranked before bus factor 1:
        # there is no one left to depart, so it is not "one departure away" (HB-222).
        tier = "none" if raw == 0 or not primary else "hard" if raw == 1 else ("one-away" if eff < 2 else "ok")

        def pool_learner():
            team = s.get("squad")
            pool = [pid for pid, p in people.items()
                    if p.get("team") == team and not p.get("lead") and pid not in primary
                    and td.LEVEL_RANK.get(p.get("level"), 0) >= 3 and risk_of(pid) != "high"]
            pool.sort(key=lambda pid: (roles.get(pid, 0), td.RISK_RANK.get(risk_of(pid), 0),
                                       -(people[pid].get("tenure") or 0)))
            return pool[0] if pool else None

        teacher = learner = None
        if tier == "none":
            teacher = "gap"
            learner = cover[0] if cover else pool_learner()
        elif tier != "ok":
            teacher = min(primary, key=lambda pid: (weight(pid, people, risk_of)[0], primary.index(pid)))
            given = s.get("learner")
            # A source pair passes the same house rules as one picked here (HB-223).
            unfit = ("is the teacher" if given == teacher else "is a primary" if given in primary
                     else "is high flight risk" if given and risk_of(given) == "high" else None)
            if given and unfit:
                why.append(f"source learner {given} not kept: {unfit}")
                given = None
            if given:
                learner = given
            elif cover:
                learner = cover[0]
            else:
                learner = pool_learner()
        owner, status = own.owner(sid)
        claim = "agreed" if status == "agreed" else status
        if status == "agreed" and owner != s.get("squad"):
            claim = f"differs: claims say {owner}"
        rows.append({"id": sid, "squad": s.get("squad"), "criticality": s.get("criticality"),
                     "primary": primary, "secondary": secondary, "raw": raw, "effective": eff,
                     "adjustments": why, "tier": tier, "teacher": teacher, "learner": learner,
                     "owner_claims": claim, "source": s.get("source")})
        facts[f"knowledge.raw.{sid}"] = raw
        facts[f"knowledge.effective.{sid}"] = eff
        if teacher:
            facts[f"knowledge.teacher.{sid}"] = teacher
            facts[f"knowledge.learner.{sid}"] = learner or "gap"
    order = {"none": 0, "hard": 1, "one-away": 2, "ok": 3}
    crit = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    rows.sort(key=lambda r: (order[r["tier"]], crit.get(r["criticality"], 4), r["effective"], r["id"]))
    facts["knowledge.systems"] = len(rows)
    facts["knowledge.no-owner"] = sum(1 for r in rows if r["tier"] == "none")
    facts["knowledge.hard-bf1"] = sum(1 for r in rows if r["tier"] == "hard")
    facts["knowledge.one-away"] = sum(1 for r in rows if r["tier"] == "one-away")
    return facts, {"notes": notes, "systems": rows, "ownership_basis": own.basis, "snapshot": own.snapshot}


def table(info):
    out = [f"Note: {n}" for n in info["notes"]]
    rows = [[r["id"], r["squad"], r["criticality"], r["raw"], r["effective"], r["tier"],
             r["teacher"] or "", r["learner"] or ("gap" if r["teacher"] else ""), r["owner_claims"]]
            for r in info["systems"]]
    out.append(td.md_table(["System", "Squad", "Criticality", "Raw", "Effective", "Tier", "Teacher", "Learner",
                            "Owner claims"], rows))
    c = info.get("compare")
    if c:
        out.append(f"Compared with {c['report']}: same {len(c['same'])}; at risk here but not in it: "
                   f"{', '.join(c['missing']) or 'none'}; in it but not at risk here: {', '.join(c['extra']) or 'none'}")
    return "\n".join(out)


def compare(facts, info, report):
    """At-risk systems a hand-run report doesn't mention, and not-at-risk ones it does."""
    try:
        text = Path(report).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise td.ls.SourceError(f"--compare {report} is not UTF-8 text ({e.reason}): save it as UTF-8") from None
    named = {r["id"] for r in info["systems"]
             if re.search(rf"(?<![\w-]){re.escape(r['id'])}(?![\w-])", text)}
    risky = {r["id"] for r in info["systems"] if r["tier"] != "ok"}
    info["compare"] = {"report": str(report), "missing": sorted(risky - named),
                       "extra": sorted(named - risky), "same": sorted(risky & named)}
    facts["knowledge.compare.missing"] = len(info["compare"]["missing"])
    facts["knowledge.compare.extra"] = len(info["compare"]["extra"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--squad", help="only this squad's systems")
    ap.add_argument("--compare", metavar="REPORT", help="a hand-run report to compare the at-risk systems with")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", help="print one fact's value only")
    args = ap.parse_args(argv)
    td.reconfigure()
    try:
        cfg, _ = td.open_config(args.config)
        facts, info = run(cfg, args.squad)
        if args.compare:
            compare(facts, info, args.compare)
    except (td.ls.SourceError, OSError) as e:
        print(f"bus-factor: {e}", file=sys.stderr)
        return 1
    return td.finish(args, facts, info, lambda: table(info))


if __name__ == "__main__":
    sys.exit(main())
