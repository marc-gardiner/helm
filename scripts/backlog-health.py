#!/usr/bin/env python3
"""Backlog health: hygiene rules, bug-bankruptcy buckets and a scored backlog.

    python scripts/backlog-health.py [--config PATH] [--team ID] [--json | --fact ID]

Reads `work.tickets` (and `decisions`, for tickets a decision or notice links).
Today is the config's `today`. "Open" = status_category is not done; "backlog" =
status_category to-do. Idle days = today - updated. `--team all` is every team (the
default); a team id that no ticket has stops the run (exit 1, naming it).

Hygiene rules (open tickets):
  stale                 idle >= 90 days
  duplicate             two open tickets share a component and their summaries are
                        > 0.70 alike (difflib ratio, lower-cased, punctuation dropped)
  no-owner              no assignee
  owner-off-team        the assignee's home team (the team on most of their tickets in
                        this export; a tie means no call) is not the ticket's team
  missing-ac            has_acceptance_criteria is false
  planned-no-activity   status "Planned" and updated == created

Bug-bankruptcy rules (every backlog ticket lands in exactly one bucket):
  auto-close   idle >= 90, priority Low/Lowest/Medium, no protected label
               (escalation, security, pir-action) and no link from `decisions`
  revalidate   idle >= 90 but protected (High/Highest, a protected label, or linked
               from a decision), or idle 30-89 days
  keep         idle < 30 days

Proposals: close = auto-close; merge = duplicates grouped into clusters (pairs that
share a ticket join one cluster): each cluster keeps one ticket (one with acceptance
criteria, else the oldest) and every other ticket in it is merged into that one, once;
split = backlog tickets of 13+ points. The duplicate rule counts tickets (each once);
`backlog.duplicate-pairs` counts the alike pairs.

Score for Product (backlog tickets, minus auto-close and merged-away duplicates):
  score = (priority value + risk boost) / size
  priority value Highest 8, High 5, Medium 3, Low 1, Lowest 1; risk boost +3 for a
  protected label; size = story_points (3 when missing, shown as guessed).
  Ties break on priority value, then the older ticket first.

No data (a key `none`, missing, or not readable as JSON): with `work.tickets` missing
every `backlog.*` fact reads "no data for work.tickets", exit 0. With `decisions`
missing the buckets are computed as if no ticket were linked, and the output says
"no data for decisions" (`--json`: `no_data`), since the auto-close list was not
checked for decision links.

Proposes only; changes nothing. Standard library only.
"""

import difflib
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

STALE_DAYS = 90
REVALIDATE_DAYS = 30
SIMILARITY = 0.70
SPLIT_POINTS = 13
PROTECTED = ("escalation", "security", "pir-action")
LOW_PRIORITY = ("Low", "Lowest", "Medium")
VALUE = {"Highest": 8, "High": 5, "Medium": 3, "Low": 1, "Lowest": 1}
BOOST = 3
DEFAULT_SIZE = 3

RULES = [
    ("stale", f"open, no update for {STALE_DAYS}+ days"),
    ("duplicate", f"open, same component, summaries more than {SIMILARITY:.2f} alike"),
    ("no-owner", "open, no assignee"),
    ("owner-off-team", "open, assignee's home team (most of their tickets) is not the ticket's team"),
    ("missing-ac", "open, no acceptance criteria"),
    ("planned-no-activity", "status Planned and never updated since it was created"),
]
BUCKETS = [
    ("auto-close", f"backlog, idle {STALE_DAYS}+ days, Medium or lower, no protected label, no decision link"),
    ("revalidate", f"backlog, idle {STALE_DAYS}+ days but protected, or idle {REVALIDATE_DAYS}-{STALE_DAYS - 1} days"),
    ("keep", f"backlog, updated in the last {REVALIDATE_DAYS} days"),
]


def norm(text):
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split()


def similarity(a, b):
    return difflib.SequenceMatcher(None, " ".join(norm(a)), " ".join(norm(b))).ratio()


def home_teams(tickets):
    """person id -> the team on most of their tickets (no entry on a tie)."""
    seen = {}
    for t in tickets:
        if t.get("assignee_id"):
            seen.setdefault(t["assignee_id"], Counter())[t["team"]] += 1
    out = {}
    for pid, counts in seen.items():
        top = counts.most_common(2)
        if len(top) == 1 or top[0][1] > top[1][1]:
            out[pid] = top[0][0]
    return out


def clusters(pairs):
    """Alike pairs joined into groups: two pairs that share a ticket are one group. Each group is
    a list of tickets in first-seen order; groups in the order their first ticket was seen."""
    parent, order = {}, []

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    by_key = {}
    for a, b, _ in pairs:
        for t in (a, b):
            if t["key"] not in parent:
                parent[t["key"]] = t["key"]
                order.append(t["key"])
                by_key[t["key"]] = t
        ra, rb = find(a["key"]), find(b["key"])
        if ra != rb:
            parent[rb] = ra
    groups = {}
    for k in order:
        groups.setdefault(find(k), []).append(by_key[k])
    return list(groups.values())


def decision_links(decisions):
    if ft.no_data(decisions):
        return set()
    return {l for d in decisions.get("decisions", []) for l in d.get("links", []) or []}


def compute(cfg, args):
    tickets_src = ft.load("work.tickets", cfg)
    decisions = ft.load("decisions", cfg)
    no_data = [k for k, d in (("work.tickets", tickets_src), ("decisions", decisions)) if ft.no_data(d)]
    if "work.tickets" in no_data:
        tickets_src = {}  # computed on nothing only to list every fact id; each one then reads "no data"
    today = ft.today(cfg)
    linked = decision_links(decisions)
    tickets = tickets_src.get("tickets", [])
    if args.team == "all":  # the skill's word for the default: every team
        args.team = None
    if args.team:
        tickets_all = tickets
        if "work.tickets" not in no_data and not any(t["team"] == args.team for t in tickets):
            raise ValueError(f"no team {args.team!r} in work.tickets (teams: "
                             f"{', '.join(sorted({t['team'] for t in tickets})) or 'none'})")
        tickets = [t for t in tickets if t["team"] == args.team]
    else:
        tickets_all = tickets
    homes = home_teams(tickets_all)
    open_t = [t for t in tickets if t["status_category"] != "done"]
    backlog = [t for t in open_t if t["status_category"] == "to-do"]

    def idle(t):
        return (today - ft.as_date(t["updated"])).days

    def protected(t):
        return t["priority"] not in LOW_PRIORITY or any(l in PROTECTED for l in t.get("labels", [])) \
            or t["key"] in linked

    hits = {name: [] for name, _ in RULES}
    for t in open_t:
        if idle(t) >= STALE_DAYS:
            hits["stale"].append(t["key"])
        if not t.get("assignee_id"):
            hits["no-owner"].append(t["key"])
        elif homes.get(t["assignee_id"]) not in (None, t["team"]):
            hits["owner-off-team"].append(t["key"])
        if t.get("has_acceptance_criteria") is False:
            hits["missing-ac"].append(t["key"])
        if t["status"] == "Planned" and t["updated"] == t["created"]:
            hits["planned-no-activity"].append(t["key"])
    pairs = []
    for i, a in enumerate(open_t):
        for b in open_t[i + 1:]:
            if set(a.get("components", [])) & set(b.get("components", [])):
                r = similarity(a["summary"], b["summary"])
                if r > SIMILARITY:
                    pairs.append((a, b, round(r, 2)))
    for a, b, _ in pairs:
        for k in (a["key"], b["key"]):
            if k not in hits["duplicate"]:
                hits["duplicate"].append(k)

    bucket = {}
    for t in backlog:
        d = idle(t)
        if d >= STALE_DAYS and not protected(t):
            bucket[t["key"]] = "auto-close"
        elif d >= REVALIDATE_DAYS:
            bucket[t["key"]] = "revalidate"
        else:
            bucket[t["key"]] = "keep"
    buckets = {name: [k for k, b in bucket.items() if b == name] for name, _ in BUCKETS}

    merges = []
    for group in clusters(pairs):
        # Keeper: has acceptance criteria, then the oldest, then the first seen.
        keep = min(group, key=lambda t: (not t.get("has_acceptance_criteria"), t["created"]))
        for t in group:
            if t is keep:
                continue
            merges.append({"merge": t["key"], "into": keep["key"],
                           "similarity": round(similarity(t["summary"], keep["summary"]), 2),
                           "component": sorted(set(t.get("components", [])) & set(keep.get("components", [])))})
    splits = [t["key"] for t in backlog if (t.get("story_points") or 0) >= SPLIT_POINTS]
    merged_away = {m["merge"] for m in merges}

    ranked = []
    for t in backlog:
        if bucket[t["key"]] == "auto-close" or t["key"] in merged_away:
            continue
        value = VALUE.get(t["priority"], 1)
        boost = BOOST if any(l in PROTECTED for l in t.get("labels", [])) else 0
        size = t.get("story_points") or DEFAULT_SIZE
        ranked.append({"key": t["key"], "team": t["team"], "type": t["type"], "priority": t["priority"],
                       "value": value, "boost": boost, "size": size,
                       "size_guessed": not t.get("story_points"),
                       "score": round((value + boost) / size, 2),
                       "ready": t.get("has_acceptance_criteria") is not False,
                       "bucket": bucket[t["key"]], "created": t["created"], "summary": t["summary"]})
    ranked.sort(key=lambda r: (-r["score"], -r["value"], r["created"]))
    for i, r in enumerate(ranked, 1):
        r["rank"] = i

    facts = {
        "backlog.open": len(open_t),
        "backlog.todo": len(backlog),
        "backlog.stale": len(hits["stale"]),
        "backlog.stale-keys": ft.keys_list(hits["stale"]),
        "backlog.duplicate-pairs": len(pairs),
        "backlog.duplicate-keys": ft.keys_list(f"{a['key']}/{b['key']}" for a, b, _ in pairs),
        "backlog.no-owner": len(hits["no-owner"]),
        "backlog.owner-off-team": len(hits["owner-off-team"]),
        "backlog.owner-off-team-keys": ft.keys_list(hits["owner-off-team"]),
        "backlog.missing-ac": len(hits["missing-ac"]),
        "backlog.planned-no-activity": len(hits["planned-no-activity"]),
        "backlog.planned-no-activity-keys": ft.keys_list(hits["planned-no-activity"]),
        "backlog.bankruptcy.auto-close": len(buckets["auto-close"]),
        "backlog.bankruptcy.auto-close-keys": ft.keys_list(buckets["auto-close"]),
        "backlog.bankruptcy.revalidate": len(buckets["revalidate"]),
        "backlog.bankruptcy.revalidate-keys": ft.keys_list(buckets["revalidate"]),
        "backlog.bankruptcy.keep": len(buckets["keep"]),
        "backlog.propose.close": len(buckets["auto-close"]),
        "backlog.propose.merge": len(merges),
        "backlog.propose.split": len(splits),
        "backlog.propose.split-keys": ft.keys_list(splits),
        "backlog.ranked": len(ranked),
        "backlog.top-ranked": ranked[0]["key"] if ranked else "none",
    }
    if "work.tickets" in no_data:
        msg = ft.no_data_text("work.tickets")
        return {"no_data": no_data, "no_data_prefix": {"backlog.": msg}, "facts": {k: msg for k in facts}}
    return {
        "as_of": str(today), "team": args.team or "all", "no_data": no_data,
        "rules": [{"rule": n, "definition": d, "count": len(hits[n]), "keys": hits[n]} for n, d in RULES],
        "bankruptcy": [{"bucket": n, "definition": d, "count": len(buckets[n]), "keys": buckets[n]}
                       for n, d in BUCKETS],
        "duplicates": [{"a": a["key"], "b": b["key"], "similarity": r} for a, b, r in pairs],
        "proposals": {"close": buckets["auto-close"], "revalidate": buckets["revalidate"],
                      "merge": merges, "split": splits},
        "ranked": ranked,
        "facts": facts,
    }


def render(res):
    if "work.tickets" in res["no_data"]:
        print(ft.no_data_text("work.tickets"))
        return
    print(f"Backlog health — team {res['team']} — as of {res['as_of']}")
    print()
    if "decisions" in res["no_data"]:
        print(f"{ft.no_data_text('decisions')}: decision links were not checked; the auto-close list may hold "
              "tickets a decision still needs")
        print()
    print(f"{'rule':<22} {'count':>5}  keys")
    for r in res["rules"]:
        print(f"{r['rule']:<22} {r['count']:>5}  {', '.join(r['keys'])}")
    print()
    print(f"{'bankruptcy bucket':<22} {'count':>5}  keys")
    for b in res["bankruptcy"]:
        print(f"{b['bucket']:<22} {b['count']:>5}  {', '.join(b['keys'])}")
    print()
    for m in res["proposals"]["merge"]:
        print(f"merge {m['merge']} into {m['into']} (similarity {m['similarity']}, {', '.join(m['component'])})")
    print(f"split: {', '.join(res['proposals']['split']) or 'none'}")
    print()
    print(f"{'rank':>4} {'key':<9} {'team':<9} {'priority':<8} {'value':>5} {'boost':>5} {'size':>5} {'score':>6}  ready")
    for r in res["ranked"]:
        size = f"{r['size']}{'?' if r['size_guessed'] else ''}"
        print(f"{r['rank']:>4} {r['key']:<9} {r['team']:<9} {r['priority']:<8} {r['value']:>5} {r['boost']:>5} "
              f"{size:>5} {r['score']:>6}  {'yes' if r['ready'] else 'no AC'}")


def add_args(ap):
    ap.add_argument("--team", help="one team id (default: all teams)")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render, add_args=add_args))
