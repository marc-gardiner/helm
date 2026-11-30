"""Rules shared by repo-standards.py (N4), ci-usage.py (E17) and sonar-baseline.py (E10).

Imported, not run. Each rule is a plain function over source data, so the
scorecard, the CI-minutes review and the Sonar baseline agree on what a gap is.

CI patterns (from `repos.settings` workflows and `ci.usage` runs):
  no-cancel-in-progress   a workflow with cancel_in_progress false: superseded runs run to the end
  full-history-checkout   fetch_depth 0: every run clones the whole history
  windows-runner          runner_os windows: twice the Linux rate, rarely needed for build tooling
  duplicate-checks        runs whose checks repeat another run on the same commit (`duplicate_of`)

Gate rules (from `quality.sonar`):
  condition_can_fail      a condition `metric op threshold` that no real value can trip
                          (percent metrics are 0-100, ratings 1-5) can't fail the gate
Standard library only.
"""

PERCENT_METRICS = ("coverage", "density", "reviewed", "success", "_pct")
RATING_METRICS = ("rating",)
CANCELLED_RUN_MINUTES = 1  # a superseded run with cancel-in-progress stops after about a minute
GATE_CHECK = "sonar/quality-gate"


def workflow_name(file):
    return str(file).rsplit("/", 1)[-1]


# -- CI patterns ------------------------------------------------------------

def workflow_patterns(repos):
    """[{repo, workflow, pattern, detail}] for every workflow setting that wastes minutes."""
    out = []
    for r in repos:
        for w in r.get("workflows") or []:
            name = workflow_name(w.get("file", ""))
            if w.get("cancel_in_progress") is False:
                out.append({"repo": r["repo"], "workflow": name, "pattern": "no-cancel-in-progress",
                            "detail": "superseded runs are not cancelled"})
            if w.get("fetch_depth") == 0:
                out.append({"repo": r["repo"], "workflow": name, "pattern": "full-history-checkout",
                            "detail": "fetch_depth 0 clones the full history"})
            if str(w.get("runner_os", "")).lower() == "windows":
                out.append({"repo": r["repo"], "workflow": name, "pattern": "windows-runner",
                            "detail": "runs on Windows"})
    return out


def duplicate_workflows(runs):
    """{(repo, workflow): minutes} for runs that repeat another run's checks."""
    out = {}
    for run in runs or []:
        if run.get("duplicate_of"):
            k = (run["repo"], run["workflow"])
            out[k] = out.get(k, 0) + run.get("minutes", 0)
    return out


def rate_for(usage, rates, repo, workflow, runner_os):
    """The per-minute rate for a run of a repo/workflow on `runner_os`.

    A matrix workflow has one usage row per runner SKU, so the row whose SKU is for the run's
    OS (`linux-4core` for linux) wins; else the workflow's first usage row; else the OS's 2-core rate."""
    rows = [u for u in usage or [] if u.get("repo") == repo and u.get("workflow") == workflow
            and u.get("runner_sku") in rates]
    same_os = [u for u in rows if str(u["runner_sku"]).startswith(f"{runner_os}-")]
    if same_os or rows:
        return rates[(same_os or rows)[0]["runner_sku"]]
    return rates.get(f"{runner_os}-2core", 0.0)


# -- Sonar gate rules -------------------------------------------------------

def metric_range(metric):
    m = str(metric).lower()
    if any(k in m for k in RATING_METRICS):
        return 1, 5
    if any(k in m for k in PERCENT_METRICS):
        return 0, 100
    return None


def condition_can_fail(cond):
    """False when no value in the metric's range can make `metric op threshold` true."""
    rng = metric_range(cond.get("metric"))
    if rng is None:
        return True
    lo, hi = rng
    op, t = cond.get("op"), cond.get("threshold")
    if not isinstance(t, (int, float)):
        return True
    if op == "lt":
        return t > lo
    if op == "gt":
        return t < hi
    return True


def version_tuple(v):
    parts = []
    for p in str(v).split("."):
        parts.append(int(p) if p.isdigit() else 0)
    return tuple(parts)


def coverage_bar(project):
    """The new-code coverage threshold the project's gate enforces, or None (no real bar)."""
    for c in project.get("conditions") or []:
        if c.get("metric") == "new_coverage" and c.get("op") == "lt" and condition_can_fail(c):
            return c["threshold"]
    return None
