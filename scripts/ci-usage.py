#!/usr/bin/env python3
"""CI minutes as a spend line: by repo, workflow and runner OS, and the minutes waste costs.

    python scripts/ci-usage.py [--config PATH]          # tables
    python scripts/ci-usage.py --json                    # everything
    python scripts/ci-usage.py --fact ci.waste-minutes   # one value

Reads `ci.usage` (usage rows, rates, runs) and `repos.settings` (workflow settings).

Waste minutes = minutes of superseded runs (a newer push overtook them) + minutes of
duplicate runs (`duplicate_of`: same commit, another workflow repeats the checks), each
run counted once: a duplicate that was also overtaken is wasted once, not twice. A run
is costed at the rate of its workflow's usage row for the run's OS (a matrix workflow
has one row per runner SKU; the per-workflow table lists each, `<repo>/<wf> (<sku>)`).

Estimated minutes saved, per pattern (investigate only; nothing is changed):
  no-cancel-in-progress   superseded minutes on workflows without cancel-in-progress,
                          minus about 1 minute per run (a cancelled run still starts)
  duplicate-checks        every duplicate minute
  windows-runner          no minutes saved; the Windows premium over Linux 2-core is a cost saving
  full-history-checkout   not measurable from run data (no checkout timing); listed, not estimated
Superseded minutes on workflows that already cancel are the floor; they stay as waste.
A superseded run that is also a duplicate is saved by the duplicate fix, not counted again.

A key with no data (`none`, missing, or not readable as JSON) is not an error and never 0:
with `ci.usage` missing every `ci.*` fact reads "no data for ci.usage" (exit 0); with
`repos.settings` missing the savings (ci.minutes-saved, ci.cost-saved, ci.patterns,
ci.waste-left-after-fixes, ci.saved.*) read "no data for repos.settings".
Read-only. Standard library only.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repo_rules as rules  # noqa: E402
import script_kit as kit  # noqa: E402


def money(x):
    return round(x + 1e-9, 2)


SETTINGS_FACTS = ("ci.minutes-saved", "ci.cost-saved", "ci.patterns", "ci.waste-left-after-fixes")


def analyse(cfg):
    missing = []  # keys with no data: the facts counted from them read "no data for <key>"
    ci = kit.load("ci.usage", cfg, missing)
    settings = kit.load("repos.settings", cfg, missing)
    usage, rates, runs = ci.get("usage") or [], ci.get("rates") or {}, ci.get("runs") or []
    repos = settings.get("repos") or []

    def rate(run):
        return rules.rate_for(usage, rates, run["repo"], run["workflow"], run.get("runner_os", "linux"))

    by_repo, by_workflow, by_os = {}, {}, {}
    # One by_workflow row per repo/workflow; a matrix workflow (several runner SKUs) gets one row
    # per SKU, keyed "<repo>/<workflow> (<sku>)", so no row is overwritten and the rows sum to the total.
    skus = {}
    for u in usage:
        skus.setdefault((u["repo"], u["workflow"]), set()).add(u["runner_sku"])
    for u in usage:
        by_repo.setdefault(u["repo"], {"minutes": 0, "cost": 0.0})
        by_repo[u["repo"]]["minutes"] += u["minutes"]
        by_repo[u["repo"]]["cost"] += u["cost"]
        wf = f"{u['repo']}/{u['workflow']}"
        if len(skus[(u["repo"], u["workflow"])]) > 1:
            wf += f" ({u['runner_sku']})"
        row = by_workflow.setdefault(wf, {"minutes": 0, "cost": 0.0, "runner_sku": u["runner_sku"],
                                          "source": u.get("source", "")})
        row["minutes"] += u["minutes"]
        row["cost"] = money(row["cost"] + u["cost"])
        osname = u["runner_sku"].split("-")[0]
        by_os.setdefault(osname, {"minutes": 0, "cost": 0.0})
        by_os[osname]["minutes"] += u["minutes"]
        by_os[osname]["cost"] += u["cost"]
    for d in (by_repo, by_os):
        for v in d.values():
            v["cost"] = money(v["cost"])

    cancels = {(r["repo"], rules.workflow_name(w["file"])): w.get("cancel_in_progress")
               for r in repos for w in r.get("workflows") or []}
    superseded = [r for r in runs if r.get("cancelled_superseded")]
    duplicates = [r for r in runs if r.get("duplicate_of")]
    sup_by_wf = {}
    for r in superseded:
        k = f"{r['repo']}/{r['workflow']}"
        sup_by_wf.setdefault(k, {"runs": 0, "minutes": 0, "cancel_in_progress": cancels.get((r["repo"], r["workflow"]))})
        sup_by_wf[k]["runs"] += 1
        sup_by_wf[k]["minutes"] += r["minutes"]
    dup_by_wf = {f"{k[0]}/{k[1]}": m for k, m in rules.duplicate_workflows(runs).items()}

    # a duplicate is saved by dropping it, so the cancel saving counts only superseded runs that aren't
    no_cancel = [r for r in superseded if cancels.get((r["repo"], r["workflow"])) is False and not r.get("duplicate_of")]
    saved_cancel = sum(max(r["minutes"] - rules.CANCELLED_RUN_MINUTES, 0) for r in no_cancel)
    saved_cancel_cost = sum(max(r["minutes"] - rules.CANCELLED_RUN_MINUTES, 0) * rate(r) for r in no_cancel)
    dup_minutes = sum(r["minutes"] for r in duplicates)
    dup_cost = sum(r["minutes"] * rate(r) for r in duplicates)
    win_minutes = sum(u["minutes"] for u in usage if u["runner_sku"].startswith("windows"))
    win_premium = sum(u["minutes"] * (rates[u["runner_sku"]] - rates.get("linux-2core", 0))
                      for u in usage if u["runner_sku"].startswith("windows"))
    sup_minutes = sum(r["minutes"] for r in superseded)
    sup_cost = sum(r["minutes"] * rate(r) for r in superseded)
    wasted = [r for r in runs if r.get("cancelled_superseded") or r.get("duplicate_of")]  # each run once
    waste_minutes = sum(r["minutes"] for r in wasted)
    waste_cost = sum(r["minutes"] * rate(r) for r in wasted)

    patterns = rules.workflow_patterns(repos)
    for k in dup_by_wf:
        repo, wf = k.split("/", 1)
        patterns.append({"repo": repo, "workflow": wf, "pattern": "duplicate-checks",
                         "detail": "repeats the checks of another workflow on the same commit"})
    estimates = []
    for p in patterns:
        k = f"{p['repo']}/{p['workflow']}"
        if p["pattern"] == "no-cancel-in-progress":
            runs_k = [r for r in no_cancel if f"{r['repo']}/{r['workflow']}" == k]
            m = sum(max(r["minutes"] - rules.CANCELLED_RUN_MINUTES, 0) for r in runs_k)
            c = sum(max(r["minutes"] - rules.CANCELLED_RUN_MINUTES, 0) * rate(r) for r in runs_k)
            estimates.append({**p, "minutes_saved": m, "cost_saved": money(c),
                              "basis": f"{len(runs_k)} superseded runs would stop after ~1 min"})
        elif p["pattern"] == "duplicate-checks":
            runs_k = [r for r in duplicates if f"{r['repo']}/{r['workflow']}" == k]
            estimates.append({**p, "minutes_saved": sum(r["minutes"] for r in runs_k),
                              "cost_saved": money(sum(r["minutes"] * rate(r) for r in runs_k)),
                              "basis": f"{len(runs_k)} runs repeat checks another workflow already ran"})
        elif p["pattern"] == "windows-runner":
            rows = [u for u in usage if u["repo"] == p["repo"] and u["workflow"] == p["workflow"]]
            prem = sum(u["minutes"] * (rates[u["runner_sku"]] - rates.get("linux-2core", 0)) for u in rows)
            estimates.append({**p, "minutes_saved": 0, "cost_saved": money(prem),
                              "basis": f"{sum(u['minutes'] for u in rows)} min at the Windows rate instead of Linux 2-core"})
        else:
            estimates.append({**p, "minutes_saved": None, "cost_saved": None,
                              "basis": "not measurable from run data (no checkout timing)"})

    total_minutes = sum(u["minutes"] for u in usage)
    total_cost = money(sum(u["cost"] for u in usage))
    saved_minutes = sum(e["minutes_saved"] or 0 for e in estimates)
    saved_cost = money(sum(e["cost_saved"] or 0 for e in estimates))
    period = sorted({p for u in usage for p in u.get("period") or []})
    return {
        "as_of": ci.get("as_of"),
        "period": [period[0], period[-1]] if period else [],
        "total_minutes": total_minutes,
        "total_cost": total_cost,
        "by_repo": by_repo,
        "by_workflow": by_workflow,
        "by_os": by_os,
        "superseded": {"runs": len(superseded), "minutes": sup_minutes, "cost": money(sup_cost), "by_workflow": sup_by_wf},
        "duplicates": {"runs": len(duplicates), "minutes": dup_minutes, "cost": money(dup_cost), "by_workflow": dup_by_wf},
        "waste_minutes": waste_minutes,
        "waste_cost": money(waste_cost),
        "both_minutes": sup_minutes + dup_minutes - waste_minutes,
        "windows": {"minutes": win_minutes, "premium": money(win_premium)},
        "patterns": estimates,
        "minutes_saved": saved_minutes,
        "cost_saved": saved_cost,
        "waste_left_after_fixes": waste_minutes - saved_cancel - dup_minutes,
        "no_data": missing,
    }


def facts(a):
    f = {
        "ci.total-minutes": a["total_minutes"],
        "ci.total-cost": a["total_cost"],
        "ci.waste-minutes": a["waste_minutes"],
        "ci.waste-cost": a["waste_cost"],
        "ci.superseded-minutes": a["superseded"]["minutes"],
        "ci.duplicate-minutes": a["duplicates"]["minutes"],
        "ci.windows-minutes": a["windows"]["minutes"],
        "ci.windows-premium": a["windows"]["premium"],
        "ci.minutes-saved": a["minutes_saved"],
        "ci.cost-saved": a["cost_saved"],
        "ci.waste-left-after-fixes": a["waste_left_after_fixes"],
        "ci.patterns": len(a["patterns"]),
    }
    for repo, v in a["by_repo"].items():
        f[f"ci.repo.{repo}.minutes"] = v["minutes"]
        f[f"ci.repo.{repo}.cost"] = v["cost"]
    for osname, v in a["by_os"].items():
        f[f"ci.os.{osname}.minutes"] = v["minutes"]
        f[f"ci.os.{osname}.cost"] = v["cost"]
    for p in a["patterns"]:
        f[f"ci.saved.{p['pattern']}.{p['repo']}/{p['workflow']}"] = (
            "n/a" if p["minutes_saved"] is None else p["minutes_saved"])
    if "ci.usage" in a["no_data"]:
        return {k: kit.no_data_text(["ci.usage"]) for k in f}
    if "repos.settings" in a["no_data"]:
        for k in f:
            if k in SETTINGS_FACTS or k.startswith("ci.saved."):
                f[k] = kit.no_data_text(["repos.settings"])
    return f


def no_data_fact(a, fact_id):
    """The "no data" value for a fact id the facts can't list because its key had no data
    (a per-repo or per-pattern id), or None."""
    if "ci.usage" in a["no_data"] and fact_id.startswith("ci."):
        return kit.no_data_text(["ci.usage"])
    if "repos.settings" in a["no_data"] and fact_id.startswith("ci.saved."):
        return kit.no_data_text(["repos.settings"])
    return None


def human(a):
    if "ci.usage" in a["no_data"]:
        return kit.no_data_text(["ci.usage"])
    p = a["period"]
    span = f"{p[0]} to {p[-1]}" if p else "(no usage rows)"
    out = [f"CI minutes {span}: {a['total_minutes']} min, ${a['total_cost']:.2f}", ""]
    out.append(kit.table([[k, v["minutes"], f"{v['cost']:.2f}"] for k, v in a["by_repo"].items()], ["repo", "minutes", "cost $"]))
    out.append("")
    out.append(kit.table([[k, v["runner_sku"], v["minutes"], f"{v['cost']:.2f}"] for k, v in a["by_workflow"].items()],
                         ["workflow", "runner", "minutes", "cost $"]))
    out.append("")
    out.append(kit.table([[k, v["minutes"], f"{v['cost']:.2f}"] for k, v in a["by_os"].items()], ["os", "minutes", "cost $"]))
    out += ["", f"Waste: {a['waste_minutes']} min (${a['waste_cost']:.2f}) = superseded {a['superseded']['minutes']} "
                f"+ duplicates {a['duplicates']['minutes']}"
                + (f" - {a['both_minutes']} in runs that are both, counted once" if a["both_minutes"] else ""), ""]
    out.append(kit.table([[p["pattern"], f"{p['repo']}/{p['workflow']}",
                           "n/a" if p["minutes_saved"] is None else p["minutes_saved"],
                           "n/a" if p["cost_saved"] is None else f"{p['cost_saved']:.2f}", p["basis"]]
                          for p in a["patterns"]], ["pattern", "workflow", "min saved", "$ saved", "basis"]))
    if "repos.settings" in a["no_data"]:
        out += ["", f"Estimated saving: {kit.no_data_text(['repos.settings'])} (the workflow settings the patterns "
                    "come from)"]
    else:
        out += ["", f"Estimated saving: {a['minutes_saved']} min, ${a['cost_saved']:.2f}; "
                    f"{a['waste_left_after_fixes']} waste minutes stay (superseded runs on workflows that already "
                    f"cancel, and ~1 min per cancelled run)"]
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
        a = analyse(cfg)
    except kit.ls.SourceError as e:
        print(f"ci-usage: {e}", file=sys.stderr)
        return 1
    if args.fact:
        f = facts(a)
        if args.fact not in f and no_data_fact(a, args.fact):
            print(no_data_fact(a, args.fact))
            return 0
        return kit.print_fact(f, args.fact)
    if args.json:
        kit.print_json({"as_of": None, "no_data": a["no_data"]} if "ci.usage" in a["no_data"] else a)
    else:
        print(human(a))
    return 0


if __name__ == "__main__":
    sys.exit(main())
