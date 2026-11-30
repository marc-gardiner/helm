#!/usr/bin/env python3
"""Release readiness: checklists with evidence, go/no-go owners, freeze readiness, rollout tracking.

    python scripts/release-readiness.py [--release VERSION] [--freeze START END]
                                        [--rollout VERSION] [--config PATH] [--json | --fact ID]

Reads `release.checklists` and `work.tickets` through the config, and the release
freeze from `calendar.business-events` (the event with `freeze: true`, from `date` to
`end`: the one in force today, else the next). `--freeze START END` overrides it and
then the calendar is not read. "Today" is the config's `today`, else the real date.

Per release (each `releases[]` record, checked against its `checklist_team`'s
release checklist):
  - go/no-go owner: the checklist's `go_no_go_owner`, or GAP. A GAP on a release
    whose `teams` has more than one team is flagged as cross-team.
  - rollback: GAP when the checklist has `has_rollback: false`.
  - post-release monitoring: GAP when `has_post_release_monitoring: false`.
  - every checklist item: `evidence` (with the reference), `skipped` (with the
    reason), or open. An empty or null `evidence` or `skipped_reason` counts as
    missing, so the item is open. An open item that needs evidence on a release whose date
    has passed is `no evidence`; on an upcoming release it is `not yet`.

Freeze readiness (the calendar's freeze window, or `--freeze START END`, inclusive ISO
dates): the releases dated
inside the window, and every ticket whose `fix_versions` names one of them (the
version itself, or its last part after a dash: `4.2.0` for `mobile-4.2.0`). A
ticket that is not done is risky when it is not started (to-do), stuck (more
than 10 days in its current in-progress status), or has no acceptance criteria.
A not-started item is proposed for **hold**; another risky item for **watch**.

Rollout tracking (`--rollout VERSION`): target date and days to it, tickets done
of those in the fix version, and test steps (the `tester entry` and `tester exit`
items that need evidence) done.

Facts (`--fact`):
    release.count, release.skipped
    release.gaps.go-no-go, release.gaps.go-no-go-ids, release.gaps.cross-team-go-no-go
    release.gaps.rollback, release.gaps.rollback-ids
    release.gaps.monitoring, release.gaps.monitoring-ids
    release.<version>.go-no-go          "set" or "GAP"
    release.<version>.rollback          "set" or "GAP"
    release.<version>.monitoring        "set" or "GAP"
    release.<version>.no-evidence       required items with neither evidence nor a skip reason, past releases
    release.<version>.open-required     the same count on any release
    freeze.window                       "<start> to <end>", from the calendar or --freeze
    freeze.releases, freeze.items, freeze.done, freeze.risky, freeze.not-started, freeze.risky-ids
    rollout.<version>.target, rollout.<version>.days-to-target,
    rollout.<version>.tickets-done ("done/total"), rollout.<version>.test-steps-done ("done/total")

A key with no data (`none`, missing, or not readable as JSON: a `docs` source, a
Markdown file, an `mcp` source) is not an error and never 0: with `release.checklists`
missing every `release.*`, `freeze.*` and `rollout.*` fact reads "no data for
release.checklists"; with `work.tickets` missing the ticket counts (freeze.items,
freeze.done, freeze.risky, freeze.not-started, freeze.risky-ids,
rollout.<version>.tickets-done) read "no data for work.tickets" and the checklist
facts still print. Exit 0. With no `--freeze` and no data for
`calendar.business-events`, every `freeze.*` fact reads "no data for
calendar.business-events" (the window is unknown, never guessed); with calendar data
but no freeze in force or ahead, `freeze.window` reads "none scheduled" and the
other `freeze.*` facts are not computed (exit 1 for them). A freeze event with no valid
`end` stops the run (exit 1).

Read-only. Standard library only.
"""

import argparse
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

STUCK_DAYS = 10
TEST_STAGES = ("tester entry", "tester exit")


def today_of(cfg):
    return ft.today(cfg)


def checklist_for(checklists, release):
    kind = "hotfix" if "hotfix" in release["version"].lower() else "release"
    for cl in checklists:
        if cl["team"] == release["checklist_team"] and cl["kind"] == kind:
            return cl
    return None


def assess_release(release, checklists, today):
    cl = checklist_for(checklists, release)
    done = {(s["stage"], s["item"]): s for s in release.get("steps_done") or []}
    shipped = date.fromisoformat(release["date"]) <= today
    stages, open_required, no_evidence, skipped = [], 0, 0, []
    for st in (cl or {}).get("stages", []):
        items = []
        for it in st["items"]:
            step = done.get((st["name"], it["text"]))
            # A blank or null reference is no evidence, and a blank reason is no skip.
            if step and str(step.get("evidence") or "").strip():
                status, detail = "evidence", step["evidence"]
            elif step and str(step.get("skipped_reason") or "").strip():
                status, detail = "skipped", step["skipped_reason"]
                skipped.append({"stage": st["name"], "item": it["text"], "reason": detail})
            else:
                status = ("no evidence" if shipped else "not yet") if it["evidence_required"] else "not recorded"
                detail = ""
                if it["evidence_required"]:
                    open_required += 1
                    no_evidence += shipped
            items.append({"text": it["text"], "evidence_required": it["evidence_required"],
                          "status": status, "detail": detail})
        stages.append({"name": st["name"], "items": items})
    owner = (cl or {}).get("go_no_go_owner")
    spans = len(release.get("teams") or []) > 1
    flags = []
    if cl is None:
        flags.append("no checklist for the checklist team")
    if not owner:
        flags.append("no go/no-go owner" + (" on a release that spans teams" if spans else ""))
    if cl is not None and not cl.get("has_rollback"):
        flags.append("no rollback step on the checklist")
    if cl is not None and not cl.get("has_post_release_monitoring"):
        flags.append("no post-release monitoring on the checklist")
    if no_evidence:
        flags.append(f"{no_evidence} required step(s) shipped with no evidence and no skip reason")
    return {
        "version": release["version"], "teams": release.get("teams") or [], "date": release["date"],
        "shipped": shipped, "checklist_team": release["checklist_team"],
        "checklist_source": (cl or {}).get("source"), "source": release.get("source"),
        "go_no_go_owner": owner, "go_no_go": "set" if owner else "GAP", "spans_teams": spans,
        "rollback": "set" if cl and cl.get("has_rollback") else "GAP",
        "monitoring": "set" if cl and cl.get("has_post_release_monitoring") else "GAP",
        "stages": stages, "skipped": skipped, "open_required": open_required, "no_evidence": no_evidence,
        "flags": flags,
    }


def in_version(ticket, version):
    tail = version.rsplit("-", 1)[-1]
    return any(fv == version or fv == tail for fv in ticket.get("fix_versions") or [])


def ticket_risks(t):
    if t.get("status_category") == "done":
        return []
    reasons = []
    if t.get("status_category") == "to-do":
        reasons.append("not started")
    else:
        days = (t.get("time_in_status") or {}).get(t.get("status"), 0)
        if days > STUCK_DAYS:
            reasons.append(f"stuck {days} days in {t.get('status')}")
    if t.get("has_acceptance_criteria") is False:
        reasons.append("no acceptance criteria")
    return reasons


def freeze(releases, tickets, start, end):
    window = [r for r in releases if start <= date.fromisoformat(r["date"]) <= end]
    items = []
    for r in window:
        for t in tickets:
            if in_version(t, r["version"]):
                reasons = ticket_risks(t)
                hold = "hold" if "not started" in reasons else ("watch" if reasons else "")
                items.append({"key": t["key"], "team": t["team"], "release": r["version"], "status": t["status"],
                              "done": t.get("status_category") == "done", "risks": reasons, "proposal": hold})
    return {"start": start.isoformat(), "end": end.isoformat(),
            "releases": [r["version"] for r in window], "items": items}


def rollout(version, releases, checklists, tickets, today):
    rel = next((r for r in releases if r["version"] == version), None)
    if rel is None:
        raise ls.SourceError(f"no release {version} in release.checklists")
    a = assess_release(rel, checklists, today)
    tix = [t for t in tickets if in_version(t, version)]
    tests = [it for st in a["stages"] if st["name"] in TEST_STAGES for it in st["items"] if it["evidence_required"]]
    tests_done = sum(1 for it in tests if it["status"] == "evidence")
    done = sum(1 for t in tix if t.get("status_category") == "done")
    return {
        "version": version, "target": rel["date"], "days_to_target": (date.fromisoformat(rel["date"]) - today).days,
        "tickets": [{"key": t["key"], "status": t["status"], "risks": ticket_risks(t)} for t in tix],
        "tickets_done": f"{done}/{len(tix)}", "test_steps_done": f"{tests_done}/{len(tests)}",
        "test_steps": [{"text": it["text"], "status": it["status"]} for it in tests],
    }


FIXED_FACTS = ("release.count", "release.skipped", "release.gaps.go-no-go", "release.gaps.go-no-go-ids",
               "release.gaps.cross-team-go-no-go", "release.gaps.rollback", "release.gaps.rollback-ids",
               "release.gaps.monitoring", "release.gaps.monitoring-ids")
TICKET_FACTS = ("freeze.items", "freeze.done", "freeze.risky", "freeze.not-started", "freeze.risky-ids")


def no_data_fact(result, fact_id):
    """The no-data text for a fact id the facts dict can't list (a per-release, freeze or rollout id
    when `release.checklists` has no data), or None."""
    if "release.checklists" in result["no_data"] and fact_id.startswith(("release.", "freeze.", "rollout.")):
        return ft.no_data_text("release.checklists")
    if ft.FREEZE_KEY in result["no_data"] and fact_id.startswith("freeze."):
        return ft.no_data_text(ft.FREEZE_KEY)
    return None


def facts(assessed, fz, ro, missing=()):
    """The facts; `missing` lists the keys with no data (see the docstring)."""
    if "release.checklists" in missing:
        return {k: ft.no_data_text("release.checklists") for k in FIXED_FACTS}
    gap = lambda field: [a for a in assessed if a[field] == "GAP"]  # noqa: E731
    out = {
        "release.count": len(assessed),
        "release.skipped": sum(len(a["skipped"]) for a in assessed),
        "release.gaps.go-no-go": len(gap("go_no_go")),
        "release.gaps.go-no-go-ids": ", ".join(a["version"] for a in gap("go_no_go")) or "none",
        "release.gaps.cross-team-go-no-go": sum(1 for a in gap("go_no_go") if a["spans_teams"]),
        "release.gaps.rollback": len(gap("rollback")),
        "release.gaps.rollback-ids": ", ".join(a["version"] for a in gap("rollback")) or "none",
        "release.gaps.monitoring": len(gap("monitoring")),
        "release.gaps.monitoring-ids": ", ".join(a["version"] for a in gap("monitoring")) or "none",
    }
    for a in assessed:
        v = a["version"]
        out[f"release.{v}.go-no-go"] = a["go_no_go"]
        out[f"release.{v}.rollback"] = a["rollback"]
        out[f"release.{v}.monitoring"] = a["monitoring"]
        out[f"release.{v}.no-evidence"] = a["no_evidence"]
        out[f"release.{v}.open-required"] = a["open_required"]
    if fz is not None:
        risky = [i for i in fz["items"] if i["risks"]]
        out.update({
            "freeze.window": f"{fz['start']} to {fz['end']}",
            "freeze.releases": len(fz["releases"]), "freeze.items": len(fz["items"]),
            "freeze.done": sum(1 for i in fz["items"] if i["done"]), "freeze.risky": len(risky),
            "freeze.not-started": sum(1 for i in fz["items"] if "not started" in i["risks"]),
            "freeze.risky-ids": ", ".join(i["key"] for i in risky) or "none",
        })
    if ro is not None:
        v = ro["version"]
        out.update({f"rollout.{v}.target": ro["target"], f"rollout.{v}.days-to-target": ro["days_to_target"],
                    f"rollout.{v}.tickets-done": ro["tickets_done"],
                    f"rollout.{v}.test-steps-done": ro["test_steps_done"]})
    if "work.tickets" in missing:
        for k in out:
            if k in TICKET_FACTS or (k.startswith("rollout.") and k.endswith(".tickets-done")):
                out[k] = ft.no_data_text("work.tickets")
    return out


def run(config=None, release=None, freeze_window=None, rollout_version=None):
    """`freeze_window` is the --freeze override (START, END); without it the window comes from
    calendar.business-events (fact_tool.freeze_window)."""
    cfg = ls.load_config(config)
    today = today_of(cfg)
    rc, tix = ls.load("release.checklists", cfg), ls.load("work.tickets", cfg)
    missing = [k for k, data in (("release.checklists", rc), ("work.tickets", tix)) if ft.no_data(data)]
    window = ft.freeze_window(cfg, freeze_window)
    if window["note"] and not window["read"]:
        missing.append(ft.FREEZE_KEY)  # no data for the calendar: the freeze facts say so
    sources = [k for k in ("release.checklists", "work.tickets") if k not in missing]
    if window["read"]:
        sources.append(ft.FREEZE_KEY)
    tickets = [] if "work.tickets" in missing else tix.get("tickets") or []
    if "release.checklists" in missing:
        return {"today": today.isoformat(), "no_data": missing, "sources_read": sources, "freeze_window": window,
                "releases": [], "freeze": None, "rollout": None, "facts": facts([], None, None, missing)}
    checklists, releases = rc.get("checklists") or [], rc.get("releases") or []
    chosen = [r for r in releases if release in (None, "all", r["version"])]
    if release not in (None, "all") and not chosen:
        raise ls.SourceError(f"no release {release} in release.checklists")
    assessed = [assess_release(r, checklists, today) for r in chosen]
    fz = None
    if window["start"] is not None:
        fz = freeze(releases, tickets, window["start"], window["end"])
        fz["source"] = window["source"]
    ro = rollout(rollout_version, releases, checklists, tickets, today) if rollout_version else None
    out = facts(assessed, fz, ro, missing)
    if fz is None and ft.FREEZE_KEY not in missing:
        out["freeze.window"] = "none scheduled"
    return {"today": today.isoformat(), "no_data": missing, "sources_read": sources, "freeze_window": window,
            "releases": assessed, "freeze": fz, "rollout": ro, "facts": out}


def table(result):
    out = [f"Release readiness (today {result['today']})", ""]
    for k in result["no_data"]:
        if k == ft.FREEZE_KEY:
            out.append(result["freeze_window"]["note"])
        else:
            out.append(ft.no_data_text(k) + (": freeze and rollout ticket counts are unknown" if k == "work.tickets" else ""))
    if "release.checklists" in result["no_data"]:
        return "\n".join(out)
    if result["no_data"]:
        out.append("")
    out.append(f"{'version':<22} {'date':<11} {'teams':<28} {'go/no-go':<9} {'rollback':<9} {'monitor':<8} flags")
    for a in result["releases"]:
        out.append(f"{a['version']:<22} {a['date']:<11} {','.join(a['teams']):<28} {a['go_no_go']:<9} "
                   f"{a['rollback']:<9} {a['monitoring']:<8} {'; '.join(a['flags'])}")
    for a in result["releases"]:
        for s in a["skipped"]:
            out.append(f"  skipped: {a['version']} {s['stage']}: {s['item']} ({s['reason']})")
    fz = result["freeze"]
    if fz is not None:
        out += ["", f"Freeze {fz['start']} -> {fz['end']} (from {fz['source']}): releases {', '.join(fz['releases']) or 'none'}"]
        for i in fz["items"]:
            out.append(f"  {i['key']:<9} {i['team']:<9} {i['status']:<12} {'; '.join(i['risks']) or '-':<28} {i['proposal']}")
    ro = result["rollout"]
    if ro is not None:
        out += ["", f"Rollout {ro['version']}: target {ro['target']} ({ro['days_to_target']} days); "
                    f"tickets done {ro['tickets_done']}; test steps done {ro['test_steps_done']}"]
        for t in ro["tickets"]:
            out.append(f"  {t['key']:<9} {t['status']:<12} {'; '.join(t['risks'])}")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--release", help="one release version (default: all)")
    ap.add_argument("--freeze", nargs=2, metavar=("START", "END"),
                    help="freeze window, ISO dates, inclusive (default: the freeze event in calendar.business-events)")
    ap.add_argument("--rollout", metavar="VERSION", help="track the rollout of one release")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="print every result as JSON")
    g.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        result = run(args.config, args.release, args.freeze, args.rollout)
    except (ls.SourceError, ft.SourceError, ValueError) as e:
        print(f"release-readiness: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in result["facts"] and no_data_fact(result, args.fact):
            print(no_data_fact(result, args.fact))
            return 0
        elif args.fact not in result["facts"]:
            why = (result["freeze_window"]["note"] if args.fact.startswith("freeze.") and result["freeze_window"]["note"]
                   else "rollout.* needs --rollout")
            print(f"release-readiness: no fact {args.fact} ({why})", file=sys.stderr)
            return 1
        print(result["facts"][args.fact])
    elif args.json:
        print(json.dumps(ls.read_log.stamp(result), indent=2, ensure_ascii=False, default=str))
    else:
        print(table(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
