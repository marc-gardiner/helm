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

A key with no data (`none`, missing, or not readable as JSON: a `docs` source, a
Markdown file, an `mcp` source) is not an error and never 0: with `decisions`
missing every `decisions.*` fact reads "no data for decisions"; with `work.tickets`
missing the facts that need ticket activity (stale, stale-ids, idle-days.*,
last-activity.*) read "no data for work.tickets" and the others still print. Exit 0.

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

STALE_DAYS = 90


def today_of(cfg):
    t = cfg.get("today")
    return date.fromisoformat(str(t)) if t else date.today()


def reconcile(decisions, tickets, today, stale_days=STALE_DAYS):
    """One row per decision record: links, last activity, idle days, in-flight, stale, breaks.

    `tickets` None means `work.tickets` has no data: activity is unknown, so last activity,
    idle days and stale stay None (not "no ticket, so stale")."""
    by_key = {t["key"]: t for t in tickets or []}
    rows = []
    for d in decisions:
        links = d.get("links") or []
        pr_links = [k for k in links if str(k).startswith("pr:")]
        if tickets is None:
            ticket_links = [k for k in links if not str(k).startswith("pr:")]
            unknown = []
        else:
            ticket_links = [k for k in links if k in by_key]
            unknown = [k for k in links if k not in by_key and not str(k).startswith("pr:")]
        dates = [by_key[k]["updated"] for k in ticket_links if k in by_key and by_key[k].get("updated")]
        last = max(dates) if dates else None
        idle = (today - date.fromisoformat(last)).days if last else None
        in_flight = d.get("status") == "proposed"
        if tickets is None:
            stale = None
        else:
            stale = in_flight and (idle is None or idle >= stale_days)
        breaks = [p["id"] for p in d.get("principles") or [] if p.get("stance") == "breaks"]
        rows.append({
            "id": d["id"], "kind": d.get("kind"), "title": d.get("title"), "status": d.get("status"),
            "date": d.get("date"), "owner": bool(d.get("owner_id")),
            "ticket_links": ticket_links,
            "ticket_status": {k: by_key[k].get("status") for k in ticket_links if k in by_key},
            "pr_links": pr_links, "unknown_links": unknown,
            "last_activity": last, "idle_days": idle,
            "in_flight": in_flight, "stale": stale, "breaks": breaks,
            "open": d.get("open") or [], "source": d.get("source"),
        })
    return rows


def facts(rows, missing=()):
    """The facts; `missing` lists the keys with no data (see the docstring)."""
    if "decisions" in missing:
        return {k: ft.no_data_text("decisions") for k in FIXED_FACTS}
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
    if "work.tickets" in missing:
        for k in out:
            if k in ("decisions.stale", "decisions.stale-ids") or k.startswith(TICKET_FACTS):
                out[k] = ft.no_data_text("work.tickets")
    return out


FIXED_FACTS = ("decisions.in-flight", "decisions.in-flight-ids", "decisions.stale", "decisions.stale-ids",
               "decisions.no-owner", "decisions.breaks-principle", "decisions.breaks-principle-ids")
TICKET_FACTS = ("decisions.idle-days.", "decisions.last-activity.")


def no_data_fact(result, fact_id):
    """The no-data text for a per-record fact id the facts dict can't list, or None."""
    if "decisions" in result["no_data"] and fact_id.startswith("decisions."):
        return ft.no_data_text("decisions")
    return None


def run(config=None, stale_days=STALE_DAYS):
    cfg = ls.load_config(config)
    dec, tix = ls.load("decisions", cfg), ls.load("work.tickets", cfg)
    missing = [k for k, data in (("decisions", dec), ("work.tickets", tix)) if ft.no_data(data)]
    decisions = [] if "decisions" in missing else dec.get("decisions") or []
    tickets = None if "work.tickets" in missing else tix.get("tickets") or []
    rows = reconcile(decisions, tickets, today_of(cfg), stale_days)
    return {"today": today_of(cfg).isoformat(), "stale_days": stale_days, "no_data": missing, "records": rows,
            "facts": facts(rows, missing)}


def table(result):
    lines = [f"Decision log vs ticket activity (today {result['today']}, stale at {result['stale_days']}+ days)", ""]
    for k in result["no_data"]:
        lines.append(ft.no_data_text(k) + (": last activity and stale are unknown" if k == "work.tickets" else ""))
    if "decisions" in result["no_data"]:
        return "\n".join(lines)
    if result["no_data"]:
        lines.append("")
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
        if args.fact not in result["facts"] and no_data_fact(result, args.fact):
            print(no_data_fact(result, args.fact))
        elif args.fact not in result["facts"]:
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
