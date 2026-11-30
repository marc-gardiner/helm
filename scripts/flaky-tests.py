#!/usr/bin/env python3
"""Flaky tests: flake rate per team and repo, the worst tests, quarantine, and the interest score.

    python scripts/flaky-tests.py [--config PATH]           # tables
    python scripts/flaky-tests.py --json                     # everything
    python scripts/flaky-tests.py --fact flaky.rate-pct      # one value (`--fact list`: every id)

Reads `quality.flaky-tests`: one record per test that failed and then passed on retry
at least once in the window (`window_days`).

  flake rate     flaky failures / runs, as a percent to one decimal (halves up), per
                 test, per repo, per team (the `team` whose repo runs it) and for all.
                 Quarantined tests count: they still run, in a non-blocking job.
  worst tests    the 5 with the most flaky failures (each one is a retry somebody
                 waited for); ties go to the higher rate, then the id.
  quarantined    `quarantined: true`
  chronic        first seen 90 or more days before today (the config's `today`)
  no owner       `owner_team` empty; owner elsewhere: `owner_team` is not `team`
  interest       the tech-debt interest score (1-5 scale in tech-debt's SKILL.md) a
                 team's flaky tests earn on their own, from the team's flake rate:
                   4  above 5%   a large recurring capacity drain (reruns, red builds,
                                 nobody trusts CI)
                   3  2% to 5%   a recurring cost: retried runs and CI minutes
                   2  above 0    developer friction, no effect outside the team
                   1  0          no flaky failures in the window
                 Flaky tests alone never score 5: that needs harm a customer sees, which
                 this key can't show.

Fact ids: flaky.tests, flaky.runs, flaky.failures, flaky.rate-pct, flaky.window-days,
flaky.quarantined, flaky.quarantined-ids, flaky.chronic, flaky.chronic-ids,
flaky.no-owner-ids, flaky.owner-elsewhere-ids, flaky.worst-ids,
flaky.team.<team>.{tests,runs,failures,rate-pct,quarantined,interest},
flaky.repo.<repo>.{tests,failures,rate-pct}, flaky.test.<id>.{failures,rate-pct}.

A key with no data (`none`, missing, or not readable as JSON: a `docs` source, an
`mcp` source) is not an error and never 0: every `flaky.*` fact reads "no data for
quality.flaky-tests" (exit 0). A record with runs below its flaky failures, or a
count that isn't a whole number, stops the run (exit 1, naming it).
Read-only. Standard library only.
"""

import argparse
import datetime as dt
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_kit as kit  # noqa: E402

KEY = "quality.flaky-tests"
TOP = 5
CHRONIC_DAYS = 90
HIGH_PCT = Decimal(5)   # above this: interest 4
MID_PCT = Decimal(2)    # at or above this: interest 3


def rate(failures, runs):
    """The exact flake rate in percent (a Decimal), or None with no runs."""
    return Decimal(100 * failures) / Decimal(runs) if runs else None


def shown(r):
    """A rate as reports write it: one decimal, halves up ("n/a" with no runs)."""
    return "n/a" if r is None else float(r.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def interest(r):
    """The interest score for a team's exact flake rate (see the docstring)."""
    if r is None or r == 0:
        return 1
    if r > HIGH_PCT:
        return 4
    if r >= MID_PCT:
        return 3
    return 2


def count(t, field):
    v = t.get(field)
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise ValueError(f"{KEY}: test {t.get('id')!r} {field} must be a whole number, not {v!r}")
    return v


def analyse(cfg):
    data = kit.load(KEY, cfg)
    today = kit.today(cfg)
    tests = []
    for t in data.get("tests") or []:
        runs, fails = count(t, "runs"), count(t, "flaky_failures")
        if fails > runs:
            raise ValueError(f"{KEY}: test {t.get('id')!r} has more flaky failures ({fails}) than runs ({runs})")
        first = t.get("first_seen")
        try:
            age = (today - dt.date.fromisoformat(str(first)[:10])).days if first else None
        except ValueError:
            raise ValueError(f"{KEY}: test {t.get('id')!r} first_seen is not an ISO date: {first!r}")
        r = rate(fails, runs)
        tests.append({
            "id": t.get("id"), "test": t.get("test", ""), "repo": t.get("repo") or "unknown",
            "team": t.get("team") or "unassigned", "owner_team": t.get("owner_team") or None,
            "runs": runs, "flaky_failures": fails, "rate_pct": shown(r), "_rate": r,
            "first_seen": first, "days_seen": age, "chronic": age is not None and age >= CHRONIC_DAYS,
            "quarantined": t.get("quarantined") is True, "source": t.get("source", ""),
        })

    def group(field):
        out = {}
        for t in tests:
            g = out.setdefault(t[field], {"tests": 0, "runs": 0, "failures": 0, "quarantined": 0, "ids": []})
            g["tests"] += 1
            g["runs"] += t["runs"]
            g["failures"] += t["flaky_failures"]
            g["quarantined"] += t["quarantined"]
            g["ids"].append(t["id"])
        for g in out.values():
            r = rate(g["failures"], g["runs"])
            g["rate_pct"] = shown(r)
            g["_rate"] = r
        return out

    teams, repos = group("team"), group("repo")
    for g in teams.values():
        g["interest"] = interest(g.pop("_rate"))
    for g in repos.values():
        g.pop("_rate")
    worst = sorted(tests, key=lambda t: (-t["flaky_failures"], -(t["_rate"] or 0), t["id"]))[:TOP]
    runs, fails = sum(t["runs"] for t in tests), sum(t["flaky_failures"] for t in tests)
    for t in tests:
        t.pop("_rate")
    return {
        "as_of": data.get("as_of"), "today": today.isoformat(), "window_days": data.get("window_days"),
        "tests": tests, "teams": teams, "repos": repos,
        "runs": runs, "failures": fails, "rate_pct": shown(rate(fails, runs)),
        "worst": [t["id"] for t in worst],
        "quarantined": [t["id"] for t in tests if t["quarantined"]],
        "chronic": [t["id"] for t in tests if t["chronic"]],
        "no_owner": [t["id"] for t in tests if not t["owner_team"]],
        "owner_elsewhere": [t["id"] for t in tests if t["owner_team"] and t["owner_team"] != t["team"]],
        "no_data": [],
    }


def facts(a):
    f = {"flaky.tests": len(a["tests"]), "flaky.runs": a["runs"], "flaky.failures": a["failures"],
         "flaky.rate-pct": a["rate_pct"],
         "flaky.window-days": a["window_days"] if a["window_days"] is not None else "not stated",
         "flaky.quarantined": len(a["quarantined"]), "flaky.quarantined-ids": a["quarantined"],
         "flaky.chronic": len(a["chronic"]), "flaky.chronic-ids": a["chronic"],
         "flaky.no-owner-ids": a["no_owner"], "flaky.owner-elsewhere-ids": a["owner_elsewhere"],
         "flaky.worst-ids": a["worst"]}
    for team, g in a["teams"].items():
        for m in ("tests", "runs", "failures", "rate_pct", "quarantined", "interest"):
            f[f"flaky.team.{team}.{m.replace('_pct', '-pct')}"] = g[m]
    for repo, g in a["repos"].items():
        for m in ("tests", "failures", "rate_pct"):
            f[f"flaky.repo.{repo}.{m.replace('_pct', '-pct')}"] = g[m]
    for t in a["tests"]:
        f[f"flaky.test.{t['id']}.failures"] = t["flaky_failures"]
        f[f"flaky.test.{t['id']}.rate-pct"] = t["rate_pct"]
    return f


def human(a):
    out = [f"Flaky tests as of {a['as_of']} ({a['window_days']}-day window): {len(a['tests'])} tests, "
           f"{a['failures']} flaky failures in {a['runs']} runs ({a['rate_pct']}%); "
           f"{len(a['quarantined'])} quarantined, {len(a['chronic'])} first seen {CHRONIC_DAYS}+ days ago", ""]
    out.append(kit.table([[t, g["tests"], g["runs"], g["failures"], g["rate_pct"], g["quarantined"], g["interest"]]
                          for t, g in a["teams"].items()],
                         ["team", "tests", "runs", "flaky failures", "rate %", "quarantined", "interest"]))
    out += ["", "Per repo"]
    out.append(kit.table([[r, g["tests"], g["runs"], g["failures"], g["rate_pct"]] for r, g in a["repos"].items()],
                         ["repo", "tests", "runs", "flaky failures", "rate %"]))
    by_id = {t["id"]: t for t in a["tests"]}
    out += ["", f"Worst {TOP} (most flaky failures)"]
    out.append(kit.table([[i, by_id[i]["repo"], by_id[i]["test"], by_id[i]["flaky_failures"], by_id[i]["rate_pct"],
                           by_id[i]["owner_team"] or "no owner", by_id[i]["quarantined"], by_id[i]["first_seen"]]
                          for i in a["worst"]],
                         ["id", "repo", "test", "flaky failures", "rate %", "owner team", "quarantined", "first seen"]))
    out += ["", f"No owner team: {kit.cell(a['no_owner'])}; owned by another team: {kit.cell(a['owner_elsewhere'])}"]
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
        kit.load(KEY, cfg, missing)
        a = None if missing else analyse(cfg)
    except (kit.ls.SourceError, ValueError) as e:
        print(f"flaky-tests: {e}", file=sys.stderr)
        return 1
    if a is None:  # no data is not an error and never 0
        text = kit.no_data_text([KEY])
        if args.fact:
            if args.fact != "list" and not args.fact.startswith("flaky."):
                print(f"no fact {args.fact!r}; with no data every flaky.* fact reads {text!r}", file=sys.stderr)
                return 1
            print(text)
        elif args.json:
            kit.print_json({"as_of": None, "no_data": [KEY]})
        else:
            print(text)
        return 0
    if args.fact:
        return kit.print_fact(facts(a), args.fact)
    if args.json:
        kit.print_json(a)
    else:
        print(human(a))
    return 0


if __name__ == "__main__":
    sys.exit(main())
