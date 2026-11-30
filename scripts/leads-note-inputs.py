#!/usr/bin/env python3
"""The sourced inputs for the weekly note to the leads, from internal sources only.

    python scripts/leads-note-inputs.py [--config PATH] [--since 2026-08-18] [--days 14]
    python scripts/leads-note-inputs.py --json
    python scripts/leads-note-inputs.py --fact leads.asks.14d

Reads, through the config (--config, else HELM_CONFIG, local, example), only keys
that are not private, so a note built from this output can pass
`scripts/share-check.py --share leads`:
  org                    squad names and leads (people become roles: "Ledger lead")
  decisions              records decided since --since (default: today - 14 days)
  release.checklists     upcoming releases with no go/no-go owner or no rollback step
  credentials.expiry     credentials expiring within 60 days, by owner team
  quality.adr-log        proposed ADRs whose decision is needed within --days
  initiatives            blocked milestones due within --days
  incidents.oncall-rota  on-call weeks with no squad within --days
and, for "Coming up", the same items as `ops-dates.py --max-tier internal
--horizon <days>`.

People never appear: an owner id that is a squad lead becomes "<Squad> lead";
any other owner becomes "the owner". Names in free text are not rewritten, so the
note must still pass the share check (which runs the leak check).

A key that is `none` or not JSON (a `docs` source, an `mcp` source) is listed as
"no data for <key>": leads.decisions-since needs `decisions`, and the leads.asks
figures need all five ask keys, so they are left out (--fact exits 1), never 0.

Fact ids: leads.decisions-since.<since>, leads.asks.<days>d,
leads.asks.<team>.<days>d, and ops.items-in-window.<days>d-internal (the
Coming-up count, from ops-dates.py).

Read-only. Standard library only.
"""

import argparse
import datetime as dt
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ls = _load("load-source")
od = _load("ops-dates")

KEYS = ("org", "decisions", "release.checklists", "credentials.expiry", "quality.adr-log", "initiatives",
        "incidents.oncall-rota")
ASK_KEYS = ("release.checklists", "credentials.expiry", "quality.adr-log", "initiatives", "incidents.oncall-rota")
CRED_DAYS = 60


def compute(config=None, since=None, days=14):
    today = od.today_of(config)
    since = dt.date.fromisoformat(since) if since else today - dt.timedelta(days=14)
    end = today + dt.timedelta(days=days)
    read, missing = [], []
    data = {k: od.load(k, config, read, missing) for k in KEYS}
    squads = (data["org"] or {}).get("squads") or []
    name = {s.get("id"): s.get("name") or s.get("id") for s in squads}
    lead_of = {s.get("lead"): s.get("id") for s in squads if s.get("lead")}

    def role(team):
        if team in (None, "", "all"):
            return "all leads"
        return f"{name.get(team, team)} lead"

    def owner(pid):
        return role(lead_of[pid]) if pid in lead_of else "the owner"

    decided = []
    for d in (data["decisions"] or {}).get("decisions") or []:
        when = od.day(d.get("date"))
        if d.get("status") == "decided" and when and since <= when <= today:
            decided.append({"id": d.get("id"), "date": d.get("date"), "title": d.get("title"),
                            "decision": d.get("decision"), "owner": owner(d.get("owner_id")),
                            "source": d.get("source")})

    asks = []

    def ask(team, what, by, source):
        asks.append({"team": team or "all", "who": role(team), "what": what, "by": by, "source": source})

    for r in (data["incidents.oncall-rota"] or {}).get("rota") or []:
        w = od.day(r.get("week_of"))
        if w and today <= w <= end and not r.get("squad"):
            ask("all", f"One squad takes the on-call week of {w.isoformat()} (no squad scheduled)",
                (w - dt.timedelta(days=3)).isoformat(), f"oncall-rota:{w.isoformat()}")
    rel = data["release.checklists"] or {}
    lists = {(c.get("team"), c.get("kind")): c for c in rel.get("checklists") or []}
    for r in rel.get("releases") or []:
        when = od.day(r.get("date"))
        if not when or not today <= when <= end:
            continue
        cl = lists.get((r.get("checklist_team"), "release")) or {}
        teams = r.get("teams") or []
        if not cl.get("go_no_go_owner"):
            for t in teams:
                ask(t, f"Name the go/no-go owner for {r.get('version')} (spans {', '.join(name.get(x, x) for x in teams)})",
                    (when - dt.timedelta(days=2)).isoformat(), r.get("source", ""))
        if cl and cl.get("has_rollback") is False:
            ask(r.get("checklist_team"), f"Add a tested rollback step before {r.get('version')} ships",
                (when - dt.timedelta(days=2)).isoformat(), cl.get("source", ""))
    for c in (data["credentials.expiry"] or {}).get("credentials") or []:
        exp = od.day(c.get("expires"))
        if exp and today <= exp <= today + dt.timedelta(days=CRED_DAYS):
            ask(c.get("owner_team"), f"Plan the rotation of {c.get('id')} ({c.get('system')} {c.get('kind')}), "
                f"expires {exp.isoformat()}", (exp - dt.timedelta(days=14)).isoformat(), c.get("source", ""))
    for a in (data["quality.adr-log"] or {}).get("adrs") or []:
        need = od.day(a.get("decision_needed_by"))
        if a.get("status") == "proposed" and need and today <= need <= end:
            teams = [t for t in a.get("teams") or [] if t != "all"] or ["all"]
            for t in teams:
                ask(t, f"Come to the {a.get('id')} decision with a position: {a.get('title')}",
                    need.isoformat(), a.get("id", ""))
    for i in od.files_of(data["initiatives"]):
        for m in i.get("milestones") or []:
            due = od.day(m.get("current_due"))
            if due and today <= due <= end and m.get("status") == "blocked":
                ask(m.get("squad"), f"Say by when {m.get('id')} can land once unblocked (due {due.isoformat()}, "
                    f"blocked)", due.isoformat(), f"initiative:{i.get('id')}:{m.get('id')}")
    asks.sort(key=lambda a: (a["by"], a["who"], a["what"]))

    coming = od.compute(config, days, "internal")
    w = f"{days}d"
    facts = {f"ops.items-in-window.{w}-internal": coming["facts"][f"ops.items-in-window.{w}-internal"]}
    # A figure built from a key with no data is left out, not 0 (HB-203).
    if "decisions" not in missing:
        facts[f"leads.decisions-since.{since.isoformat()}"] = len(decided)
    if not set(ASK_KEYS) & set(missing):
        facts[f"leads.asks.{w}"] = len(asks)
        for t, n in Counter(a["team"] for a in asks).items():
            facts[f"leads.asks.{t}.{w}"] = n
    keys = list(dict.fromkeys(read + coming["sources_read"]))
    meta = ls.cc.load_source_meta()
    tier = ls.cc.strictest_tier([(meta.get(k) or {}).get("tier") for k in keys if (meta.get(k) or {}).get("tier")])
    return {"today": today.isoformat(), "since": since.isoformat(), "days": days, "sources_read": keys,
            "tier": tier, "no_data": list(dict.fromkeys(missing + coming["no_data"])), "decisions": decided,
            "asks": asks, "coming_up": coming["items"], "facts": facts}


def show(res):
    print(f"Leads-note inputs, today {res['today']}; decisions since {res['since']}; next {res['days']} days; "
          f"tier {res['tier']}")
    print(f"Sources read: {', '.join(res['sources_read'])}")
    for k in res["no_data"]:
        print(f"no data for {k}")
    print("\nDecisions made:")
    if "decisions" in res["no_data"]:
        print("  can't check: no data for decisions")
    for d in [] if "decisions" in res["no_data"] else res["decisions"] or [{"id": "-", "title": "none", "date": "", "decision": "", "owner": "", "source": ""}]:
        print(f"  {d['id']} {d['date']} {d['title']}: {d['decision']} ({d['owner']}; {d['source']})")
    print("\nWhat I need from you:")
    for a in res["asks"]:
        print(f"  {a['who']:<16} by {a['by']}  {a['what']}  ({a['source']})")
    print(f"\nComing up: {len(res['coming_up'])} items (ops-dates.py --max-tier internal --horizon {res['days']})")
    for k, v in sorted(res["facts"].items()):
        print(f"  {k} = {v}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--since", help="decisions made on or after this date (default: today - 14 days)")
    ap.add_argument("--days", type=int, default=14, help="how far ahead asks and Coming up reach (default 14)")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        res = compute(args.config, args.since, args.days)
    except (ls.SourceError, ValueError) as e:
        print(f"leads-note-inputs: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in res["facts"]:
            print(f"leads-note-inputs: no fact {args.fact}", file=sys.stderr)
            return 1
        print(ls.bare(res["facts"][args.fact]))
    elif args.json:
        print(json.dumps(ls.read_log.stamp(res), indent=2, ensure_ascii=False))
    else:
        show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
