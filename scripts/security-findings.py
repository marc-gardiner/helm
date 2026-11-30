#!/usr/bin/env python3
"""Triage the security findings list: owner team, tracked in a ticket or not, priority.

    python scripts/security-findings.py [--config PATH] [--json | --fact ID]

Reads `security.findings` (private tier: the detail stays local) and
`work.tickets` through the config. For every finding: its owner team or
UNOWNED, its ticket and that ticket's status or UNTRACKED (a ticket key that is
not in `work.tickets` is "ticket not found"), and a priority:

    P1  critical
    P2  high, or medium that is unowned or untracked
    P3  medium
    P4  low

and one step up (never above P1) when the finding is both unowned and untracked.

Facts (`--fact`):
    security.findings.total, security.findings.critical, security.findings.high
    security.findings.unowned, security.findings.unowned-ids
    security.findings.untracked, security.findings.untracked-ids
    security.findings.p1, security.findings.p1-ids
    security.findings.open-tickets       findings whose ticket is not done
    security.findings.priority.<ID>      that finding's priority

A source that is `none` or can't be read as JSON gives "no data for <key>" (exit 0): every
fact when `security.findings` has none; the ticket facts (untracked, untracked-ids,
open-tickets, p1, p1-ids, priority.<ID>) when `work.tickets` has none.

Read-only. Standard library only. Anything this prints is private-tier detail:
a report that uses it carries `Tier: private` and is never shared.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

BASE = {"critical": 1, "high": 2, "medium": 3, "low": 4}


FIXED_FACTS = ("total", "critical", "high", "unowned", "unowned-ids", "untracked", "untracked-ids",
               "p1", "p1-ids", "open-tickets")
TICKET_FACTS = ("untracked", "untracked-ids", "open-tickets", "p1", "p1-ids")


def priority(f, owned, tracked):
    p = BASE.get(f.get("severity"), 4)
    if p == 3 and not (owned and tracked):
        p = 2
    if not owned and not tracked:
        p = max(1, p - 1)
    return f"P{p}"


def triage(findings, tickets):
    """`tickets` None means work.tickets has no data: "tracked" can't be judged, so the ticket
    status and the priority (which depends on it) read "no data for work.tickets"."""
    by_key = {t["key"]: t for t in tickets or []}
    rows = []
    for f in findings:
        owned = bool(f.get("owner_team"))
        key = f.get("ticket")
        t = by_key.get(key) if key else None
        tracked = t is not None
        if tickets is None:
            rows.append({
                "id": f["id"], "repo": f.get("repo"), "summary": f.get("summary"), "severity": f.get("severity"),
                "owner_team": f.get("owner_team") or "UNOWNED", "ticket": key or "UNTRACKED",
                "ticket_status": ft.no_data_text("work.tickets"), "ticket_done": False,
                "priority": ft.no_data_text("work.tickets"), "source": f.get("source"),
            })
            continue
        rows.append({
            "id": f["id"], "repo": f.get("repo"), "summary": f.get("summary"), "severity": f.get("severity"),
            "owner_team": f.get("owner_team") or "UNOWNED",
            "ticket": key or "UNTRACKED",
            "ticket_status": (t or {}).get("status") if tracked else ("ticket not found" if key else None),
            "ticket_done": bool(t and t.get("status_category") == "done"),
            "priority": priority(f, owned, tracked), "source": f.get("source"),
        })
    rows.sort(key=lambda r: (r["priority"], BASE.get(r["severity"], 4), r["id"]))
    return rows


def facts(rows, tickets_missing=False):
    ids = lambda rs: ", ".join(r["id"] for r in rs) or "none"  # noqa: E731
    unowned = [r for r in rows if r["owner_team"] == "UNOWNED"]
    untracked = [r for r in rows if r["ticket"] == "UNTRACKED" or r["ticket_status"] == "ticket not found"]
    p1 = [r for r in rows if r["priority"] == "P1"]
    out = {
        "security.findings.total": len(rows),
        "security.findings.critical": sum(1 for r in rows if r["severity"] == "critical"),
        "security.findings.high": sum(1 for r in rows if r["severity"] == "high"),
        "security.findings.unowned": len(unowned), "security.findings.unowned-ids": ids(unowned),
        "security.findings.untracked": len(untracked), "security.findings.untracked-ids": ids(untracked),
        "security.findings.p1": len(p1), "security.findings.p1-ids": ids(p1),
        "security.findings.open-tickets": sum(1 for r in rows if r["ticket_status"] and not r["ticket_done"]
                                              and r["ticket_status"] != "ticket not found"),
    }
    for r in rows:
        out[f"security.findings.priority.{r['id']}"] = r["priority"]
    if tickets_missing:
        for k in TICKET_FACTS:
            out[f"security.findings.{k}"] = ft.no_data_text("work.tickets")
    return out


def run(config=None):
    cfg = ls.load_config(config)
    found = ls.load("security.findings", cfg)
    if ft.no_data(found):
        msg = ft.no_data_text("security.findings")
        return {"tier": "private", "findings": [], "no_data": ["security.findings"],
                "facts": {f"security.findings.{k}": msg for k in FIXED_FACTS}}
    tix = ls.load("work.tickets", cfg)
    tickets_missing = ft.no_data(tix)
    rows = triage(found.get("findings") or [], None if tickets_missing else tix.get("tickets") or [])
    return {"tier": "private", "findings": rows, "no_data": ["work.tickets"] if tickets_missing else [],
            "facts": facts(rows, tickets_missing)}


def table(result):
    out = ["Security findings (Tier: private - keep local)", ""]
    out += [ft.no_data_text(k) for k in result.get("no_data", [])]
    out.append(f"{'pri':<4} {'id':<6} {'severity':<9} {'repo':<18} {'owner':<9} {'ticket':<10} status")
    for r in result["findings"]:
        out.append(f"{r['priority']:<4} {r['id']:<6} {r['severity']:<9} {r['repo']:<18} {r['owner_team']:<9} "
                   f"{r['ticket']:<10} {r['ticket_status'] or '-'}")
    f = result["facts"]
    out += ["", f"total {f['security.findings.total']}; unowned {f['security.findings.unowned']} "
                f"({f['security.findings.unowned-ids']}); untracked {f['security.findings.untracked']} "
                f"({f['security.findings.untracked-ids']})"]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="print every result as JSON")
    g.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        result = run(args.config)
    except ls.SourceError as e:
        print(f"security-findings: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in result["facts"]:
            print(f"security-findings: no fact {args.fact}", file=sys.stderr)
            return 1
        print(result["facts"][args.fact])
    elif args.json:
        print(json.dumps(ls.read_log.stamp(result), indent=2, ensure_ascii=False))
    else:
        print(table(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
