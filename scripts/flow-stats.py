#!/usr/bin/env python3
"""Ticket-flow figures and the dated metrics baseline for flow-audit.

    python scripts/flow-stats.py [--config PATH]                 # human tables
    python scripts/flow-stats.py --json                          # every result
    python scripts/flow-stats.py --fact flow.stuck               # one value
    python scripts/flow-stats.py --facts                         # every fact id and value
    python scripts/flow-stats.py --write-baseline                # also save <output_dir>/flow-baseline-<today>.json
    python scripts/flow-stats.py --against FILE --fact flow.change.ledger.cfr-pct

Reads, through the config (--config, else HELM_CONFIG, local, example) and
scripts/load-source.py: `work.tickets`, `work.boards`, `incidents.escalations`
(which tickets are escalation work; time to resolve), `metrics.dora`, `org`
(sprint dates, leads), `code.pull-requests` (merge, release and revert per PR)
and `career.engineers` (each assignee's team, read
through the loader so dropped fields never arrive). `career.engineers` is
private-tier: --no-private leaves it out (and the outside-team check with it)
so the figures can go in an internal report.

What it computes (rules as in mock-data/README.md "Planted for tests"):
  commit vs done   committed = story points of a team's tickets whose `sprints`
                   include the sprint; done = points of its done tickets resolved
                   inside the sprint's dates
  escalation share escalation-linked done points / done points, per team and sprint
  stuck            in-progress category and more than 10 days in the current status
  outside team     the assignee's team differs from the ticket's team (the
                   ticket and both teams are shown, never the person)
  board order      what each board orders its backlog by; anything but rank or
                   priority is flagged
  baseline         per team: PR lead time, deploys/week, change failure rate,
                   MTTR (latest sprint in metrics.dora), escalation time to
                   resolve (median hours), commit/done ratio and escalation
                   share (latest finished sprint: the last in `org` whose end
                   is before today; a sprint under way is listed in the
                   commit-vs-done table, marked, but never the baseline's),
                   stuck tickets, merge-to-release days and revert rate
  pull requests    per team, over the PRs merged in the source's `window`
                   (and on or before today): merged = every merged PR;
                   changes = merged PRs that are not themselves reverts;
                   reverted = changes with a `reverted_by`; revert rate =
                   reverted / changes;
                   merge-to-release = median days from merge to `released`
                   over every merged PR that is released (reverts too);
                   released + awaiting release (`released` null or
                   after today) = merged. A PR with no
                   team (an author outside the squads) counts in no team.
                   Reverts merged but not released are listed with the
                   days they have waited: until one ships, the change it
                   reverts may still be live.

Workload is team-level only: no figure is ever grouped by person, and no
output names an assignee.

The baseline: --write-baseline saves the metrics to
<output_dir>/flow-baseline-<today>.json (the only file this script writes; it
never writes a source). Every run compares against the latest earlier baseline
in <output_dir> (a file dated before today), or the file given with --against,
and reports each metric's change as `flow.change.<metric>` facts. An earlier
baseline that can't be read (not JSON, not UTF-8) is passed over with a note and
the next older one is used; a --against file that is missing or unreadable is an
error (exit 1).
Standard library only.
"""

import argparse
import datetime as dt
import importlib.util
import json
import re
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

STUCK_DAYS = 10
GOOD_ORDER = {"rank", "priority"}
KEYS = ("work.tickets", "work.boards", "incidents.escalations", "metrics.dora", "org", "code.pull-requests",
        "career.engineers")
PRIVATE_KEYS = {"career.engineers"}  # the only private key; --no-private leaves it out
BASELINE = re.compile(r"^flow-baseline-(\d{4}-\d{2}-\d{2})\.json$")
# metric slug -> (label, metrics.dora field or None, lower is better)
DORA = {
    "pr-lead-time-hours": ("PR lead time (h, PR open to production)", "lead_time_hours", True),
    "deploys-per-week": ("Deploys per week", "deploy_frequency_per_week", False),
    "cfr-pct": ("Change failure rate (%)", "change_failure_rate_pct", True),
    "mttr-hours": ("MTTR (h)", "mttr_hours", True),
}
LOWER_IS_BETTER = {"escalation-resolve-hours": True, "commit-done-pct": False,
                   "escalation-share-pct": True, "stuck-tickets": True,
                   "merge-to-release-days": True, "revert-rate-pct": True}
PR_METRICS = ("merge-to-release-days", "revert-rate-pct")


def no_source(data):
    """{metric slug: why} for the baseline metrics with no source this run (none when PRs are read)."""
    if data.get("code.pull-requests") is not None:
        return {}
    why = "no data for code.pull-requests"
    return {"merge-to-release-days": why, "revert-rate-pct": why}


def today_of(cfg):
    t = cfg.get("today")
    if isinstance(t, dt.datetime):  # a TOML datetime (unquoted) is a date too; keep the day
        return t.date()
    if isinstance(t, dt.date):  # an unquoted TOML date is already a date (HB-200)
        return t
    return dt.date.fromisoformat(str(t)) if t else dt.date.today()


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source. The
    script can't compute from these, so the key counts as "no data", never as empty (HB-211;
    the same test as escalation-stats and fact_tool.is_placeholder)."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def load_all(cfg, no_private=False):
    out, notes = {}, []
    for key in KEYS:
        if no_private and key in PRIVATE_KEYS:
            out[key] = None
            notes.append(f"not read: {key} is private (--no-private); the outside-team check is skipped")
            continue
        try:
            data = ls.load(key, cfg)
        except ls.SourceError as e:
            out[key], _ = None, notes.append(f"no data for {key} ({e})")
            continue
        if not isinstance(data, dict) or data.get("none") or is_placeholder(data):
            out[key] = None  # a docs / non-JSON / mcp source is no data too, never an empty list (HB-211)
            notes.append(f"no data for {key}")
        else:
            out[key] = data
    return out, notes


def pct(a, b):
    """A whole percentage, halves rounded up (5 of 8 is 63, not 62)."""
    return int(100 * a / b + 0.5) if b else None


def utc(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


# -- tickets ---------------------------------------------------------------

def escalation_tickets(escs, tickets):
    if escs is not None:
        return {k for e in escs.get("escalations") or [] for k in e.get("linked") or []}
    return {t["key"] for t in tickets if "escalation" in (t.get("labels") or [])}


def team_of_people(org, engineers):
    team = {}
    for e in (engineers or {}).get("engineers") or []:
        team[e["id"]] = e.get("squad")
    for s in (org or {}).get("squads") or []:
        if s.get("lead"):
            team[s["lead"]] = s["id"]
    return team


def commit_done(tickets, sprints, esc_keys, today=None):
    """Per team and sprint. `finished` is True when the sprint ended before `today`; a sprint
    still under way is listed (marked) but never used as the baseline's latest sprint (HB-212)."""
    teams = sorted({t["team"] for t in tickets})
    rows = []
    for team in teams:
        mine = [t for t in tickets if t["team"] == team]
        for s in sprints:
            start, end = dt.date.fromisoformat(s["start"]), dt.date.fromisoformat(s["end"])
            committed = sum(t.get("story_points") or 0 for t in mine if s["id"] in (t.get("sprints") or []))
            done = [t for t in mine if t.get("status_category") == "done" and t.get("resolved")
                    and start <= dt.date.fromisoformat(t["resolved"][:10]) <= end]
            done_pts = sum(t.get("story_points") or 0 for t in done)
            esc_pts = sum(t.get("story_points") or 0 for t in done if t["key"] in esc_keys)
            if committed == 0:
                continue  # no ticket in the export was committed to this sprint
            rows.append({"team": team, "sprint": s["id"], "end": s["end"],
                         "finished": today is None or end < today, "committed": committed, "done": done_pts,
                         "commit_done_pct": pct(done_pts, committed), "escalation_points_done": esc_pts,
                         "escalation_share_pct": pct(esc_pts, done_pts) if done_pts else 0})
    return rows


def stuck_tickets(tickets):
    out = []
    for t in tickets:
        days = (t.get("time_in_status") or {}).get(t["status"], 0)
        if t.get("status_category") == "in-progress" and days > STUCK_DAYS:
            out.append({"key": t["key"], "team": t["team"], "status": t["status"], "days_in_status": days})
    return sorted(out, key=lambda r: -r["days_in_status"])


def outside_team(tickets, people_team):
    out = []
    for t in tickets:
        pid = t.get("assignee_id")
        other = people_team.get(pid) if pid else None
        if other and other != t["team"]:
            out.append({"key": t["key"], "team": t["team"], "assignee_team": other, "status": t["status"]})
    return out


def board_rows(boards):
    rows = []
    for b in (boards or {}).get("boards") or []:
        rows.append({"board": b["id"], "team": b["team"], "order_by": b.get("order_by"),
                     "order_flag": b.get("order_by") not in GOOD_ORDER, "columns": b.get("columns", []),
                     "wip_limits": b.get("wip_limits") or {}, "source": b.get("source")})
    return rows


# -- pull requests ---------------------------------------------------------

def whole(x):
    """A median as an int when it is whole (4.0 -> 4), else rounded to 1 place."""
    return int(x) if float(x).is_integer() else round(x, 1)


def pr_stats(prs_data, teams, today):
    """Per-team merge, release and revert figures, and the reverts not yet released. Team-level only:
    no figure is grouped by author."""
    window = prs_data.get("window") or {}
    lo, hi = window.get("start"), min(window.get("end") or today.isoformat(), today.isoformat())
    merged = [p for p in prs_data.get("pull_requests") or []
              if p.get("merged") and (lo is None or lo <= p["merged"]) and p["merged"] <= hi]
    rows = []
    for team in teams:
        mine = [p for p in merged if p.get("team") == team]
        changes = [p for p in mine if not p.get("reverts")]
        reverted = [p for p in changes if p.get("reverted_by")]
        released = [p for p in mine if p.get("released") and p["released"] <= today.isoformat()]
        days = [(dt.date.fromisoformat(p["released"]) - dt.date.fromisoformat(p["merged"])).days for p in released]
        rows.append({"team": team, "merged": len(mine), "changes": len(changes), "reverted": len(reverted),
                     "revert_rate_pct": pct(len(reverted), len(changes)), "released": len(released),
                     "merge_to_release_days": whole(statistics.median(days)) if days else None,
                     "awaiting_release": len(mine) - len(released),
                     "reverted_prs": [f"{p['repo']}#{p['number']}" for p in reverted]})
    waiting = [{"pr": f"{p['repo']}#{p['number']}", "reverts": p["reverts"], "team": p.get("team"),
                "merged": p["merged"], "days_waiting": (today - dt.date.fromisoformat(p["merged"])).days,
                "release": p.get("release")}
               for p in merged if p.get("reverts") and not (p.get("released") and p["released"] <= today.isoformat())]
    waiting.sort(key=lambda w: -w["days_waiting"])
    return {"window": {"start": lo, "end": hi}, "teams": rows, "unreleased_reverts": waiting}


# -- the baseline ----------------------------------------------------------

def baseline_metrics(data, cd_rows, stuck, teams, prs=None):
    """{metric id: value or None}, team-level only. Ids are `<team>.<slug>`."""
    m = {}
    dora = (data["metrics.dora"] or {}).get("squads") or {}
    escs = (data["incidents.escalations"] or {}).get("escalations")
    for team in teams:
        rows = dora.get(team) or []
        last = rows[-1] if rows else None
        for slug, (_label, field, _low) in DORA.items():
            m[f"{team}.{slug}"] = last.get(field) if last and data["metrics.dora"] is not None else None
        if escs is not None:
            res = [(utc(e["resolved"]) - utc(e["created"])).total_seconds() / 3600
                   for e in escs if e.get("team") == team and e.get("resolved")]
            m[f"{team}.escalation-resolve-hours"] = round(statistics.median(res), 2) if res else None
        else:
            m[f"{team}.escalation-resolve-hours"] = None
        mine = [r for r in cd_rows if r["team"] == team and r.get("finished", True)]
        latest = mine[-1] if mine else None  # the latest finished sprint: one under way has no result yet
        m[f"{team}.commit-done-pct"] = latest["commit_done_pct"] if latest else None
        m[f"{team}.escalation-share-pct"] = latest["escalation_share_pct"] if latest else None
        m[f"{team}.stuck-tickets"] = sum(1 for s in stuck if s["team"] == team)
        row = next((r for r in (prs or {}).get("teams") or [] if r["team"] == team), None)
        m[f"{team}.merge-to-release-days"] = row["merge_to_release_days"] if row else None
        m[f"{team}.revert-rate-pct"] = row["revert_rate_pct"] if row else None
    return m


def lower_is_better(metric):
    slug = metric.split(".", 1)[1]
    if slug in DORA:
        return DORA[slug][2]
    return LOWER_IS_BETTER.get(slug)


def find_earlier(cfg, today):
    """Every baseline in <output_dir> dated before today, newest first."""
    out = cfg.get("output_dir")
    folder = ls.cc.resolve_path(out) if out else None
    if not folder or not folder.is_dir():
        return []
    found = []
    for p in folder.glob("flow-baseline-*.json"):
        m = BASELINE.match(p.name)
        if m and m.group(1) < today.isoformat():
            found.append((m.group(1), p))
    return [p for _, p in sorted(found, reverse=True)]


def read_baseline(path):
    """A baseline file's JSON object, or raise ValueError saying why it can't be used."""
    try:
        before = json.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as e:
        raise ValueError(f"not UTF-8 text ({e.reason})") from None
    except json.JSONDecodeError as e:
        raise ValueError(f"not valid JSON ({e})") from None
    except OSError as e:
        raise ValueError(f"can't be read ({e.strerror or e})") from None
    if not isinstance(before, dict):
        raise ValueError("not a baseline (no JSON object)")
    return before


def pick_earlier(cfg, today, against, notes):
    """The baseline to compare with and its contents, or (None, None).

    A file named with --against was asked for, so a missing or unreadable one is an error. An
    earlier baseline found in <output_dir> that can't be read is passed over with a note, and the
    next older one is tried (HB-230)."""
    if against:
        path = Path(against)
        if not path.is_file():
            raise ls.SourceError(f"--against {against}: no such file")
        try:
            return path, read_baseline(path)
        except ValueError as e:
            raise ls.SourceError(f"--against {against}: {e}") from None
    for path in find_earlier(cfg, today):
        try:
            return path, read_baseline(path)
        except ValueError as e:
            notes.append(f"earlier baseline {ls.cc.shown(path)} not used: {e}")
    return None, None


def diff(now, before):
    rows = []
    for metric, value in now.items():
        old = before.get(metric)
        if value is None or old is None:
            change, verdict = None, "no data" if value is None else "new"
        else:
            change = round(value - old, 2)
            low = lower_is_better(metric)
            if change == 0:
                verdict = "same"
            elif low is None:
                verdict = "changed"
            else:
                verdict = "better" if (change < 0) == low else "worse"
        rows.append({"metric": metric, "before": old, "now": value, "change": change, "verdict": verdict})
    return rows


# -- everything ------------------------------------------------------------

def compute(cfg, against=None, no_private=False):
    data, notes = load_all(cfg, no_private)
    today = today_of(cfg)
    res = {"as_of": today.isoformat(), "no_data": notes, "facts": {}}
    facts = res["facts"]
    tickets = (data["work.tickets"] or {}).get("tickets") if data["work.tickets"] is not None else None
    sprints = (data["org"] or {}).get("sprints") or []
    teams = sorted({s["id"] for s in (data["org"] or {}).get("squads") or []}) or \
        sorted({t["team"] for t in tickets or []})
    cd_rows, stuck = [], []
    if tickets is not None:
        esc_keys = escalation_tickets(data["incidents.escalations"], tickets)
        cd_rows = commit_done(tickets, sprints, esc_keys, today)
        stuck = stuck_tickets(tickets)
        res.update({"commit_done": cd_rows, "stuck": stuck})
        for r in cd_rows:
            base = f"flow.commit-done.{r['team']}.{r['sprint']}"
            facts[f"{base}.committed"] = r["committed"]
            facts[f"{base}.done"] = r["done"]
            facts[f"{base}.done-pct"] = r["commit_done_pct"]
            facts[f"{base}.escalation-share-pct"] = r["escalation_share_pct"]
        facts["flow.stuck"] = len(stuck)
        facts["flow.stuck-keys"] = ", ".join(s["key"] for s in stuck) or "none"
        if data["career.engineers"] is not None:
            outside = outside_team(tickets, team_of_people(data["org"], data["career.engineers"]))
            res["outside_team"] = outside
            facts["flow.outside-team"] = len(outside)
            facts["flow.outside-team-keys"] = ", ".join(o["key"] for o in outside) or "none"
        facts["flow.escalation-tickets"] = sum(1 for t in tickets if t["key"] in esc_keys)
        if data["work.boards"] is not None:
            res["boards"] = board_rows(data["work.boards"])
            for b in res["boards"]:
                facts[f"flow.board-order.{b['team']}"] = b["order_by"]
            facts["flow.board-order-flagged"] = ", ".join(b["team"] for b in res["boards"] if b["order_flag"]) or "none"
    prs = None
    if data["code.pull-requests"] is not None:
        prs = pr_stats(data["code.pull-requests"], teams, today)
        res["pull_requests"] = prs
        facts["flow.pr.window"] = f"{prs['window']['start']} to {prs['window']['end']}"
        for r in prs["teams"]:
            base = f"flow.pr.{r['team']}"
            facts[f"{base}.merged"] = r["merged"]
            facts[f"{base}.changes"] = r["changes"]
            facts[f"{base}.reverted"] = r["reverted"]
            facts[f"{base}.revert-rate-pct"] = r["revert_rate_pct"] if r["revert_rate_pct"] is not None else "none merged"
            facts[f"{base}.reverted-prs"] = ", ".join(r["reverted_prs"]) or "none"
            facts[f"{base}.released"] = r["released"]
            facts[f"{base}.merge-to-release-days"] = (r["merge_to_release_days"]
                                                      if r["merge_to_release_days"] is not None else "none released")
            facts[f"{base}.awaiting-release"] = r["awaiting_release"]
        facts["flow.pr.unreleased-reverts"] = ", ".join(
            f"{w['pr']} ({w['days_waiting']} days)" for w in prs["unreleased_reverts"]) or "none"
    metrics = baseline_metrics(data, cd_rows, stuck, teams, prs)
    res["baseline"] = {"as_of": today.isoformat(), "metrics": metrics, "no_source": no_source(data),
                       "note": "team-level only; no figure is grouped by person"}
    for k, v in metrics.items():
        if v is not None:
            facts[f"flow.baseline.{k}"] = v
    res["notes"] = []
    earlier, before = pick_earlier(cfg, today, against, res["notes"])
    if earlier is not None:
        res["compared_with"] = {"path": ls.cc.shown(earlier), "as_of": before.get("as_of")}
        res["changes"] = diff(metrics, before.get("metrics") or {})
        facts["flow.compared-with"] = before.get("as_of")
        for r in res["changes"]:
            if r["before"] is not None:
                facts[f"flow.before.{r['metric']}"] = r["before"]
            if r["change"] is not None:
                facts[f"flow.change.{r['metric']}"] = r["change"]
        facts["flow.changes-worse"] = sum(1 for r in res["changes"] if r["verdict"] == "worse")
        facts["flow.changes-better"] = sum(1 for r in res["changes"] if r["verdict"] == "better")
    else:
        res["compared_with"] = None
    return res


def write_baseline(cfg, res):
    out = cfg.get("output_dir") or ".untracked/"
    folder = ls.cc.resolve_path(out)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"flow-baseline-{res['as_of']}.json"
    path.write_text(json.dumps(res["baseline"], indent=2) + "\n", encoding="utf-8")
    return path


# -- output ----------------------------------------------------------------

def table(headers, rows):
    cells = [[("-" if c is None else str(c)) for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in cells)) if cells else len(h) for i, h in enumerate(headers)]
    line = lambda r: "  ".join(c.ljust(w) for c, w in zip(r, widths))  # noqa: E731
    return "\n".join([line(headers), line(["-" * w for w in widths]), *(line(r) for r in cells)])


def human(res):
    out = [f"flow-stats - as of {res['as_of']} (team-level only)"]
    out += [f"  {n}" for n in res["no_data"]]
    out += [f"  Note: {n}" for n in res.get("notes") or []]
    if "commit_done" in res:
        out += ["", "Commit vs done (story points)", table(
            ["team", "sprint", "committed", "done", "done %", "escalation pts", "escalation share %"],
            [[r["team"], r["sprint"] + ("" if r["finished"] else " (under way)"), r["committed"], r["done"], r["commit_done_pct"], r["escalation_points_done"],
              r["escalation_share_pct"]] for r in res["commit_done"]])]
        out += ["", f"Stuck tickets (in progress, > {STUCK_DAYS} days in the current status)", table(
            ["ticket", "team", "status", "days"], [[s["key"], s["team"], s["status"], s["days_in_status"]]
                                                    for s in res["stuck"]])]
        if "outside_team" in res:
            out += ["", "Assignee outside the ticket's team", table(
                ["ticket", "ticket team", "assignee's team", "status"],
                [[o["key"], o["team"], o["assignee_team"], o["status"]] for o in res["outside_team"]])]
    if "boards" in res:
        out += ["", "Boards (read only)", table(
            ["board", "team", "orders by", "flag", "WIP limits", "columns"],
            [[b["board"], b["team"], b["order_by"], "not rank/priority" if b["order_flag"] else "",
              ", ".join(f"{c} {n}" for c, n in b["wip_limits"].items()), " > ".join(b["columns"])]
             for b in res["boards"]])]
    if "pull_requests" in res:
        pr = res["pull_requests"]
        out += ["", f"Pull requests merged {pr['window']['start']} to {pr['window']['end']} (team-level)", table(
            ["team", "merged", "released", "awaiting release", "merge-to-release days (median)", "changes",
             "reverted", "revert %"],
            [[r["team"], r["merged"], r["released"], r["awaiting_release"], r["merge_to_release_days"], r["changes"],
              r["reverted"], r["revert_rate_pct"]] for r in pr["teams"]])]
        out += ["  changes = merged PRs that are not reverts; revert % = reverted changes / changes"]
        if pr["unreleased_reverts"]:
            out += ["", "Reverts merged but not released (until one ships, the change it reverts may still be live)", table(
                ["revert", "reverts", "team", "merged", "days waiting", "waits for"],
                [[w["pr"], w["reverts"], w["team"], w["merged"], w["days_waiting"], w["release"] or "no release planned"]
                 for w in pr["unreleased_reverts"]])]
    m = res["baseline"]["metrics"]
    out += ["", "Baseline metrics", table(["metric", "value"], [[k, v] for k, v in m.items()])]
    out += [f"  {k}: {v}" for k, v in res["baseline"]["no_source"].items()]
    if res.get("compared_with"):
        cw = res["compared_with"]
        out += ["", f"Change since the baseline of {cw['as_of']} ({cw['path']})", table(
            ["metric", "before", "now", "change", "verdict"],
            [[r["metric"], r["before"], r["now"], r["change"], r["verdict"]] for r in res["changes"]
             if r["verdict"] not in ("no data",)])]
    else:
        out += ["", "No earlier baseline to compare with."]
    out += ["", "Facts (use with --fact)"] + [f"  {k} = {v}" for k, v in res["facts"].items()]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--against", metavar="FILE", help="compare with this baseline file instead of the latest earlier one")
    ap.add_argument("--write-baseline", action="store_true", help="save <output_dir>/flow-baseline-<today>.json")
    ap.add_argument("--no-private", action="store_true",
                    help="don't read career.engineers (private), so the result can go in an internal report")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="print every result as JSON")
    g.add_argument("--fact", metavar="ID", help="print one fact's value only")
    g.add_argument("--facts", action="store_true", help="print every fact id and value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        cfg = ls.load_config(args.config)
        res = compute(cfg, args.against, args.no_private)
    except (ls.SourceError, OSError, json.JSONDecodeError) as e:
        print(f"flow-stats: {e}", file=sys.stderr)
        return 1
    if args.write_baseline:
        res["baseline_written"] = ls.cc.shown(write_baseline(cfg, res))
    if args.fact:
        if args.fact not in res["facts"]:
            why = "; ".join(res["no_data"]) or "unknown fact id, or no earlier baseline"
            print(f"flow-stats: no fact {args.fact} ({why})", file=sys.stderr)
            return 1
        print(ls.bare(res["facts"][args.fact]))
    elif args.facts:
        for k, v in res["facts"].items():
            print(f"{k}\t{ls.bare(v)}")
    elif args.json:
        print(json.dumps(ls.read_log.stamp(res), indent=2, ensure_ascii=False))
    else:
        print(human(res))
        if res.get("baseline_written"):
            print(f"\nBaseline written: {res['baseline_written']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
