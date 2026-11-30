#!/usr/bin/env python3
"""Reconcile the decision log against ticket activity.

    python scripts/decision-status.py [--config PATH] [--stale-days N] [--json | --fact ID]

Reads `decisions` (decision records and notices of intent) and `work.tickets`
through the config. For every record it finds the linked tickets (`links[]`
entries that are `work.tickets` keys) and the last activity on them (the latest
`updated` date), and counts days from then to today (the config's `today`, else
the real date). Pull-request links (`pr:<repo>#<n>`) are listed but not dated:
no source key carries pull-request activity yet, so they are "no data".

A record is **in flight** when its status is `proposed`. An in-flight record is
**stale** when its last linked activity is N days ago or more (default 90), or
when it links no ticket at all. A record **breaks a principle** when one of its
`principles[]` has `stance: breaks`.

Facts (`--fact`, for a report's Figures table):
    decisions.in-flight              in-flight records
    decisions.in-flight-ids          their ids, comma-separated
    decisions.stale                  in-flight records that are stale
    decisions.stale-ids              their ids
    decisions.no-owner               in-flight records with no owner_id
    decisions.breaks-principle       records that break a principle
    decisions.breaks-principle-ids   their ids
    decisions.idle-days.<ID>         days since the last linked ticket activity
    decisions.last-activity.<ID>     that date (YYYY-MM-DD), or "none"
    decisions.breaks.<ID>            the principle ids that record breaks, or "none"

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

STALE_DAYS = 90


def today_of(cfg):
    t = cfg.get("today")
    return date.fromisoformat(str(t)) if t else date.today()


def need(data, key):
    if not isinstance(data, dict) or data.get("none"):
        raise ls.SourceError(f"no data for {key}")
    return data


def reconcile(decisions, tickets, today, stale_days=STALE_DAYS):
    """One row per decision record: links, last activity, idle days, in-flight, stale, breaks."""
    by_key = {t["key"]: t for t in tickets}
    rows = []
    for d in decisions:
        links = d.get("links") or []
        ticket_links = [k for k in links if k in by_key]
        pr_links = [k for k in links if str(k).startswith("pr:")]
        unknown = [k for k in links if k not in by_key and not str(k).startswith("pr:")]
        dates = [by_key[k]["updated"] for k in ticket_links if by_key[k].get("updated")]
        last = max(dates) if dates else None
        idle = (today - date.fromisoformat(last)).days if last else None
        in_flight = d.get("status") == "proposed"
        stale = in_flight and (idle is None or idle >= stale_days)
        breaks = [p["id"] for p in d.get("principles") or [] if p.get("stance") == "breaks"]
        rows.append({
            "id": d["id"], "kind": d.get("kind"), "title": d.get("title"), "status": d.get("status"),
            "date": d.get("date"), "owner": bool(d.get("owner_id")),
            "ticket_links": ticket_links,
            "ticket_status": {k: by_key[k].get("status") for k in ticket_links},
            "pr_links": pr_links, "unknown_links": unknown,
            "last_activity": last, "idle_days": idle,
            "in_flight": in_flight, "stale": stale, "breaks": breaks,
            "open": d.get("open") or [], "source": d.get("source"),
        })
    return rows


def facts(rows):
    inflight = [r for r in rows if r["in_flight"]]
    stale = [r for r in rows if r["stale"]]
    breaking = [r for r in rows if r["breaks"]]
    out = {
        "decisions.in-flight": len(inflight),
        "decisions.in-flight-ids": ", ".join(r["id"] for r in inflight) or "none",
        "decisions.stale": len(stale),
        "decisions.stale-ids": ", ".join(r["id"] for r in stale) or "none",
        "decisions.no-owner": sum(1 for r in inflight if not r["owner"]),
        "decisions.breaks-principle": len(breaking),
        "decisions.breaks-principle-ids": ", ".join(r["id"] for r in breaking) or "none",
    }
    for r in rows:
        out[f"decisions.idle-days.{r['id']}"] = "none" if r["idle_days"] is None else r["idle_days"]
        out[f"decisions.last-activity.{r['id']}"] = r["last_activity"] or "none"
        out[f"decisions.breaks.{r['id']}"] = ", ".join(r["breaks"]) or "none"
    return out


def run(config=None, stale_days=STALE_DAYS):
    cfg = ls.load_config(config)
    decisions = need(ls.load("decisions", cfg), "decisions").get("decisions") or []
    tickets = need(ls.load("work.tickets", cfg), "work.tickets").get("tickets") or []
    rows = reconcile(decisions, tickets, today_of(cfg), stale_days)
    return {"today": today_of(cfg).isoformat(), "stale_days": stale_days, "records": rows, "facts": facts(rows)}


def table(result):
    lines = [f"Decision log vs ticket activity (today {result['today']}, stale at {result['stale_days']}+ days)", ""]
    lines.append(f"{'id':<9} {'kind':<9} {'status':<10} {'last activity':<14} {'idle':>5}  flags")
    for r in result["records"]:
        flags = []
        if r["stale"]:
            flags.append("STALE")
        if r["in_flight"] and not r["owner"]:
            flags.append("NO OWNER")
        if r["breaks"]:
            flags.append("breaks " + ", ".join(r["breaks"]))
        if r["pr_links"]:
            flags.append(f"{len(r['pr_links'])} PR link(s): no data")
        idle = "-" if r["idle_days"] is None else str(r["idle_days"])
        lines.append(f"{r['id']:<9} {r['kind'] or '':<9} {r['status'] or '':<10} {r['last_activity'] or 'none':<14} "
                     f"{idle:>5}  {'; '.join(flags)}")
    f = result["facts"]
    lines += ["", f"in flight: {f['decisions.in-flight']} ({f['decisions.in-flight-ids']}); "
                  f"stale: {f['decisions.stale']} ({f['decisions.stale-ids']}); "
                  f"breaks a principle: {f['decisions.breaks-principle']} ({f['decisions.breaks-principle-ids']})"]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--stale-days", type=int, default=STALE_DAYS)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="print every result as JSON")
    g.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        result = run(args.config, args.stale_days)
    except ls.SourceError as e:
        print(f"decision-status: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in result["facts"]:
            print(f"decision-status: no fact {args.fact}", file=sys.stderr)
            return 1
        print(result["facts"][args.fact])
    elif args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(table(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
