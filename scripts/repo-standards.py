#!/usr/bin/env python3
"""Per-repo standards scorecard: pass / fail / n.a. for each check, and what changed since last run.

    python scripts/repo-standards.py [--config PATH]          # scorecard, changes, gaps, proposals
    python scripts/repo-standards.py --json                    # everything
    python scripts/repo-standards.py --save                    # also save <output_dir>/repo-standards-<today>.json
    python scripts/repo-standards.py --previous PATH           # compare with this scorecard JSON
    python scripts/repo-standards.py --fact repo-standards.fails

Reads `repos.settings`, `quality.sonar` and `ci.usage` (duplicate checks; optional).
The previous scorecard is --previous, else the latest repo-standards-*.json in
output_dir (read before --save overwrites today's). A --previous that is not a file stops the run
(exit 1, naming it): it is a typo, not a first run. It proposes fixes; it changes nothing.

Checks (id: what passes):
  gate-required       every protected branch requires the sonar/quality-gate check
  release-scanned     every protected release/* branch is on a sonar workflow's branches, as the same
                      string or matched by a glob filter (`release/**`) (n.a.: no release branch)
  gate-can-fail       every gate condition can fail (n.a.: no Sonar project)
  scanner-current     the scanner is the newest version in use (n.a.: no project or version not reported)
  dependabot          Dependabot alerts are on
  codeowners          a CODEOWNERS file exists
  pr-template         a PR template exists
  branch-count        50 branches or fewer
  cancel-in-progress  every workflow cancels superseded runs
  shallow-checkout    no workflow clones the full history (fetch_depth 0)
  linux-runners       no workflow runs on Windows (macOS for iOS builds is expected)
  no-duplicate-checks no workflow repeats another's checks on the same commit (n.a.: no ci.usage)
A key with no data (`none`, missing, or not readable as JSON) is never a pass or a fail:
with `repos.settings` missing every fact reads "no data for repos.settings" and --save saves
nothing; with `quality.sonar` missing gate-can-fail and scanner-current are n.a. "no data for
quality.sonar" and their facts say so; the same for `ci.usage` and no-duplicate-checks.
Read-only on every source; --save writes one file into output_dir.
Standard library only.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repo_rules as rules  # noqa: E402
import script_kit as kit  # noqa: E402

MAX_BRANCHES = 50
CHECKS = [
    ("gate-required", "Quality gate required on every protected branch"),
    ("release-scanned", "Release branches scanned"),
    ("gate-can-fail", "Every gate condition can fail"),
    ("scanner-current", "Scanner on the newest version in use"),
    ("dependabot", "Dependabot alerts on"),
    ("codeowners", "CODEOWNERS present"),
    ("pr-template", "PR template present"),
    ("branch-count", f"{MAX_BRANCHES} branches or fewer"),
    ("cancel-in-progress", "Superseded CI runs cancelled"),
    ("shallow-checkout", "No full-history checkout"),
    ("linux-runners", "No Windows runners"),
    ("no-duplicate-checks", "No duplicate CI checks"),
]
PROPOSALS = {
    "gate-required": "Add `sonar/quality-gate` to the required checks on {where}",
    "release-scanned": "Add {where} to the sonar workflow's branches so release lines are scanned",
    "gate-can-fail": "Fix the gate condition that can't fail ({where}) so the gate can block a merge",
    "scanner-current": "Upgrade the scanner ({where})",
    "dependabot": "Turn on Dependabot alerts",
    "codeowners": "Add a CODEOWNERS file naming the owning team",
    "pr-template": "Add a PR template",
    "branch-count": "Delete merged and stale branches ({where})",
    "cancel-in-progress": "Set `cancel-in-progress: true` on {where}",
    "shallow-checkout": "Use a shallow checkout on {where}, or fetch only the tags the release step needs",
    "linux-runners": "Move {where} to a Linux runner if nothing in it needs Windows",
    "no-duplicate-checks": "Drop or merge {where}; another workflow already runs the same checks",
}


def glob_regex(flt):
    """A GitHub branch filter as a regex: `**` matches anything, `*` anything but `/`."""
    out, i = [], 0
    while i < len(flt):
        if flt.startswith("**", i):
            out.append(".*")
            i += 2
        elif flt[i] == "*":
            out.append("[^/]*")
            i += 1
        else:
            out.append(re.escape(flt[i]))
            i += 1
    return "".join(out)


def branch_on(pattern, branches):
    """True when a workflow branch filter covers the protected branch pattern: the same
    string, or a glob that matches it (`release/**` and `**` cover `release/*`)."""
    pattern = str(pattern)
    # the pattern itself, and a branch each of its wildcards could stand for, must all match the filter
    samples = [pattern, pattern.replace("**", "a/b").replace("*", "a")]
    return any(f == pattern or all(re.fullmatch(glob_regex(str(f)), x) for x in samples) for f in branches or [])


def score(cfg):
    nodata = []  # keys with no data: never a pass, a fail or "no Sonar project"
    settings = kit.load("repos.settings", cfg, nodata)
    sonar = kit.load("quality.sonar", cfg, nodata)
    ci = kit.load("ci.usage", cfg, nodata)
    no_sonar = "quality.sonar" in nodata
    repos = settings.get("repos") or []
    projects = {p["repo"]: p for p in sonar.get("projects") or []}
    versions = [p["scanner_version"] for p in projects.values() if p.get("scanner_version")]
    newest = max(versions, key=rules.version_tuple) if versions else None
    dupes = rules.duplicate_workflows(ci.get("runs") or [])
    pats = rules.workflow_patterns(repos)

    card = {}
    for r in repos:
        name = r["repo"]
        res = {}

        def put(check, status, detail=""):
            res[check] = {"status": status, "detail": detail}

        prot = r.get("protected") or []
        missing = [p["branch"] for p in prot if rules.GATE_CHECK not in (p.get("required_checks") or [])]
        put("gate-required", "fail" if missing else ("pass" if prot else "n.a."),
            ", ".join(f"`{b}`" for b in missing))
        release = [p["branch"] for p in prot if str(p["branch"]).startswith("release/")]
        scan_branches = [b for w in r.get("workflows") or [] if "sonar" in rules.workflow_name(w.get("file", ""))
                         for b in (w.get("branches") or [])]
        unscanned = [b for b in release if not branch_on(b, scan_branches)]
        put("release-scanned", "n.a." if not release else ("fail" if unscanned else "pass"),
            ", ".join(f"`{b}`" for b in unscanned))
        p = projects.get(name)
        if no_sonar:
            put("gate-can-fail", "n.a.", kit.no_data_text(["quality.sonar"]))
            put("scanner-current", "n.a.", kit.no_data_text(["quality.sonar"]))
        elif p is None:
            put("gate-can-fail", "n.a.", "no Sonar project")
            put("scanner-current", "n.a.", "no Sonar project")
        else:
            dead = [f"{c['metric']} {c['op']} {c['threshold']}" for c in p.get("conditions") or []
                    if not rules.condition_can_fail(c)]
            put("gate-can-fail", "fail" if dead else "pass",
                f"gate \"{p.get('gate')}\": " + "; ".join(dead) if dead else "")
            v = p.get("scanner_version")
            if not v:
                put("scanner-current", "n.a.", "scanner version not reported")
            else:
                put("scanner-current", "pass" if v == newest else "fail", f"{v} vs {newest}" if v != newest else v)
        put("dependabot", "pass" if r.get("dependabot_alerts") else "fail",
            f"{r['open_alerts']} open alerts" if r.get("open_alerts") is not None else "")
        put("codeowners", "pass" if r.get("codeowners") else "fail")
        put("pr-template", "pass" if r.get("pr_template") else "fail")
        n = r.get("branch_count")
        put("branch-count", "n.a." if n is None else ("pass" if n <= MAX_BRANCHES else "fail"),
            f"{n} branches" if n is not None else "not reported")
        for check, pattern in (("cancel-in-progress", "no-cancel-in-progress"),
                               ("shallow-checkout", "full-history-checkout"),
                               ("linux-runners", "windows-runner")):
            hits = [x["workflow"] for x in pats if x["repo"] == name and x["pattern"] == pattern]
            put(check, "fail" if hits else "pass", ", ".join(f"`{h}`" for h in hits))
        if "ci.usage" in nodata:
            put("no-duplicate-checks", "n.a.", kit.no_data_text(["ci.usage"]))
        else:
            hits = sorted(wf for (repo, wf) in dupes if repo == name)
            put("no-duplicate-checks", "fail" if hits else "pass",
                ", ".join(f"`{h}` ({dupes[(name, h)]} min)" for h in hits))
        card[name] = {"teams": r.get("teams") or [], "checks": res}
    return {"as_of": kit.today(cfg).isoformat(), "checks": [c for c, _ in CHECKS], "repos": card,
            "newest_scanner": newest,
            "no_data": nodata + ["merged / stale branch counts (repos.settings has branch_count only)"]}


def latest_previous(out_dir):
    d = Path(out_dir)
    files = sorted(d.glob("repo-standards-*.json")) if d.is_dir() else []
    return files[-1] if files else None


def diff(prev, card):
    """[{repo, check, before, after}] for every status that changed, plus repos added or removed."""
    if not prev:
        return None
    out = []
    old = prev.get("repos") or {}
    for repo, cur in card["repos"].items():
        if repo not in old:
            out.append({"repo": repo, "check": "(repo)", "before": "absent", "after": "added"})
            continue
        for check, v in cur["checks"].items():
            before = ((old[repo].get("checks") or {}).get(check) or {}).get("status", "absent")
            if before != v["status"]:
                out.append({"repo": repo, "check": check, "before": before, "after": v["status"]})
    for repo in old:
        if repo not in card["repos"]:
            out.append({"repo": repo, "check": "(repo)", "before": "present", "after": "removed"})
    return out


def gaps(card):
    rows = []
    for repo, v in card["repos"].items():
        for check, r in v["checks"].items():
            if r["status"] == "fail":
                where = f"{repo} {r['detail']}".strip() if r["detail"] else repo
                rows.append({"team": ", ".join(v["teams"]) or "unowned", "repo": repo, "check": check,
                             "detail": r["detail"], "proposal": PROPOSALS[check].format(where=where)})
    return sorted(rows, key=lambda x: (x["team"], x["repo"], x["check"]))


def facts(card, changes):
    g = gaps(card)
    f = {"repo-standards.repos": len(card["repos"]), "repo-standards.fails": len(g),
         "repo-standards.changes": "n/a" if changes is None else len(changes),
         "repo-standards.newest-scanner": card["newest_scanner"] or "none"}
    for check, _ in CHECKS:
        failing = sorted(x["repo"] for x in g if x["check"] == check)
        f[f"repo-standards.{check}.fails"] = len(failing)
        f[f"repo-standards.{check}.failing"] = failing
    teams = sorted({x["team"] for x in g})
    for t in teams:
        f[f"repo-standards.team.{t}.fails"] = sum(1 for x in g if x["team"] == t)
    if "repos.settings" in card["no_data"]:  # no repo list: no scorecard, not a clean one
        return {k: kit.no_data_text(["repos.settings"]) for k in f}
    if "quality.sonar" in card["no_data"]:
        for k in ("repo-standards.newest-scanner", "repo-standards.gate-can-fail.fails",
                  "repo-standards.gate-can-fail.failing", "repo-standards.scanner-current.fails",
                  "repo-standards.scanner-current.failing"):
            f[k] = kit.no_data_text(["quality.sonar"])
    if "ci.usage" in card["no_data"]:
        for k in ("repo-standards.no-duplicate-checks.fails", "repo-standards.no-duplicate-checks.failing"):
            f[k] = kit.no_data_text(["ci.usage"])
    return f


def symbol(status):
    return {"pass": "pass", "fail": "FAIL", "n.a.": "n.a."}.get(status, status)


def human(card, changes, prev_path):
    ids = card["checks"]
    if "repos.settings" in card["no_data"]:
        return (f"repo-standards scorecard as of {card['as_of']}: {kit.no_data_text(['repos.settings'])}; "
                "nothing scored, nothing saved")
    out = [f"repo-standards scorecard as of {card['as_of']}: {len(card['repos'])} repos", ""]
    out.append(kit.table([[repo] + [symbol(v["checks"][c]["status"]) for c in ids] for repo, v in card["repos"].items()],
                         ["repo"] + ids))
    out += ["", f"Changes since last run ({kit.ls.cc.shown(prev_path) if prev_path else 'no previous scorecard'})"]
    if changes is None:
        out.append("first run: nothing to compare")
    else:
        out.append(kit.table([[c["repo"], c["check"], c["before"], c["after"]] for c in changes],
                             ["repo", "check", "before", "after"]) if changes else "no changes")
    out += ["", "Gaps by owning team, with the proposed fix"]
    out.append(kit.table([[x["team"], x["repo"], x["check"], x["proposal"]] for x in gaps(card)],
                         ["team", "repo", "check", "proposal"]))
    out += ["", "No data: " + "; ".join(card["no_data"])]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--save", action="store_true", help="save the scorecard to <output_dir>/repo-standards-<today>.json")
    ap.add_argument("--previous", help="the earlier scorecard JSON to compare with")
    ap.add_argument("--fact", help="print one fact's value")
    args = ap.parse_args(argv)
    kit.setup_streams()
    try:
        cfg = kit.config(args.config)
        card = score(cfg)
    except kit.ls.SourceError as e:
        print(f"repo-standards: {e}", file=sys.stderr)
        return 1
    out_dir = kit.output_dir(cfg)
    if args.previous and not Path(args.previous).is_file():  # a named file that's missing is a typo, not a first run
        print(f"repo-standards: no such file for --previous: {args.previous}", file=sys.stderr)
        return 1
    prev_path = Path(args.previous) if args.previous else latest_previous(out_dir)
    prev = None
    if prev_path and prev_path.is_file():
        try:
            prev = json.loads(prev_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            print(f"repo-standards: can't read the previous scorecard {prev_path}: {e}", file=sys.stderr)
            return 1
    else:
        prev_path = None
    changes = diff(prev, card)
    if args.fact:
        return kit.print_fact(facts(card, changes), args.fact)
    result = {**card, "previous": kit.ls.cc.shown(prev_path) if prev_path else None, "changes": changes,
              "gaps": gaps(card)}
    target = out_dir / f"repo-standards-{card['as_of']}.json"
    if args.save and "repos.settings" in card["no_data"]:  # an empty card would read as "every repo added" next run
        args.save = False
        print("repo-standards: no data for repos.settings, so no scorecard was saved", file=sys.stderr)
    if args.save:
        out_dir.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.json:
        kit.print_json(result)
    else:
        print(human(card, changes, prev_path))
        if args.save:
            print(f"\nsaved {kit.ls.cc.shown(target)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
