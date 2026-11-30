#!/usr/bin/env python3
"""Sonar baseline per repo (for a quality key result) and mutation-testing status per team.

    python scripts/sonar-baseline.py [--config PATH]
    python scripts/sonar-baseline.py --json
    python scripts/sonar-baseline.py --fact sonar.payments-api.new-coverage

Reads `quality.sonar` (one project per repo). Per repo: overall and new-code
coverage, the new-code coverage bar the gate enforces (none when the gate's
coverage condition can't fail), whether new code meets it, blocker + critical
issues, scanner version. Per team: projects, how many measure mutation score, the
mean of those scores, and a status (all / partial "k of n" / not measured).
The numbers are the source's own, so they match the Sonar CLI's output for the
same projects. With `quality.sonar` set to none, missing, or not readable as JSON (a `docs`
source), every `sonar.*` / `mutation.*` fact reads "no data for quality.sonar" (exit 0),
never 0. Read-only. Standard library only.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repo_rules as rules  # noqa: E402
import script_kit as kit  # noqa: E402


def baseline(cfg):
    sonar = kit.load("quality.sonar", cfg)
    repos = []
    for p in sonar.get("projects") or []:
        bar = rules.coverage_bar(p)
        nc = p.get("new_coverage")
        if bar is None:
            meets = "no real bar"
        elif nc is None:
            meets = "not reported"
        else:
            meets = "meets" if nc >= bar else "below"
        sev = p.get("issues_by_severity") or {}
        repos.append({
            "repo": p["repo"], "project": p["project"], "team": p.get("team", ""), "gate": p.get("gate", ""),
            "coverage": p.get("coverage"), "new_coverage": nc, "coverage_bar": bar, "new_code": meets,
            "blocker": sev.get("blocker", 0), "critical": sev.get("critical", 0),
            "blocker_critical": sev.get("blocker", 0) + sev.get("critical", 0),
            "major": sev.get("major", 0), "minor": sev.get("minor", 0),
            "scanner_version": p.get("scanner_version"), "mutation_score": p.get("mutation_score"),
            "source": p.get("source", ""),
        })
    teams = {}
    for r in repos:
        t = teams.setdefault(r["team"] or "unassigned", {"projects": 0, "measured": 0, "scores": [], "repos": []})
        t["projects"] += 1
        t["repos"].append(r["repo"])
        if r["mutation_score"] is not None:
            t["measured"] += 1
            t["scores"].append(r["mutation_score"])
    for t in teams.values():
        t["status"] = ("not measured" if t["measured"] == 0 else
                       "all" if t["measured"] == t["projects"] else f"{t['measured']} of {t['projects']}")
        t["mean_score"] = round(sum(t["scores"]) / len(t["scores"]), 1) if t["scores"] else None
    covs = [r["coverage"] for r in repos if r["coverage"] is not None]
    return {
        "as_of": sonar.get("as_of"),
        "repos": repos,
        "teams": teams,
        "projects": len(repos),
        "coverage_mean": round(sum(covs) / len(covs), 1) if covs else None,
        "new_code_meets": sum(1 for r in repos if r["new_code"] == "meets"),
        "new_code_below": sum(1 for r in repos if r["new_code"] == "below"),
        "no_real_bar": [r["repo"] for r in repos if r["new_code"] == "no real bar"],
        "blocker_critical": sum(r["blocker_critical"] for r in repos),
    }


def facts(b):
    f = {"sonar.projects": b["projects"], "sonar.coverage-mean": b["coverage_mean"],
         "sonar.new-code-meets": b["new_code_meets"], "sonar.new-code-below": b["new_code_below"],
         "sonar.no-real-bar": b["no_real_bar"], "sonar.blocker-critical": b["blocker_critical"]}
    for r in b["repos"]:
        k = f"sonar.{r['repo']}"
        f[f"{k}.coverage"] = r["coverage"]
        f[f"{k}.new-coverage"] = r["new_coverage"]
        f[f"{k}.coverage-bar"] = "none" if r["coverage_bar"] is None else r["coverage_bar"]
        f[f"{k}.new-code"] = r["new_code"]
        f[f"{k}.blocker-critical"] = r["blocker_critical"]
        f[f"{k}.scanner"] = r["scanner_version"] or "not reported"
    for team, t in b["teams"].items():
        f[f"mutation.{team}.status"] = t["status"]
        f[f"mutation.{team}.mean"] = "n/a" if t["mean_score"] is None else t["mean_score"]
    return f


def human(b):
    out = [f"Sonar baseline as of {b['as_of']}: {b['projects']} projects, mean coverage {b['coverage_mean']}%, "
           f"new code meets its bar on {b['new_code_meets']}, below on {b['new_code_below']}, "
           f"no real bar on {len(b['no_real_bar'])}", ""]
    out.append(kit.table([[r["repo"], r["team"], r["coverage"], r["new_coverage"],
                           "none" if r["coverage_bar"] is None else r["coverage_bar"], r["new_code"],
                           r["blocker_critical"], r["scanner_version"] or "not reported"] for r in b["repos"]],
                         ["repo", "team", "coverage %", "new code %", "bar %", "new code", "blocker+critical", "scanner"]))
    out += ["", "Mutation testing per team"]
    out.append(kit.table([[team, t["projects"], t["measured"], t["status"],
                           "n/a" if t["mean_score"] is None else t["mean_score"]] for team, t in b["teams"].items()],
                         ["team", "projects", "measured", "status", "mean score"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", help="print one fact's value")
    args = ap.parse_args(argv)
    kit.setup_streams()
    try:
        cfg = kit.config(args.config)
        missing = []
        kit.load("quality.sonar", cfg, missing)
        b = None if missing else baseline(cfg)
    except kit.ls.SourceError as e:
        print(f"sonar-baseline: {e}", file=sys.stderr)
        return 1
    if b is None:  # no data is not an error and never 0
        text = kit.no_data_text(["quality.sonar"])
        if args.fact:
            if args.fact != "list" and not args.fact.startswith(("sonar.", "mutation.")):
                print(f"no fact {args.fact!r}; with no data every sonar.* and mutation.* fact reads {text!r}",
                      file=sys.stderr)
                return 1
            print(text)
        elif args.json:
            kit.print_json({"as_of": None, "no_data": ["quality.sonar"]})
        else:
            print(text)
        return 0
    if args.fact:
        return kit.print_fact(facts(b), args.fact)
    if args.json:
        kit.print_json(b)
    else:
        print(human(b))
    return 0


if __name__ == "__main__":
    sys.exit(main())
