#!/usr/bin/env python3
"""Team-level risk signals for risk-scan: escalation hot spots and bus factor. No names.

    python scripts/risk-signals.py [--config PATH] [--days N] [--json | --fact ID]

Reads `incidents.escalations` and `knowledge.ownership` through the config.
Every figure is per team, per product or per system; the script never prints a
person id or name, or a customer field, so the leads version of risk-scan can
cite it. Freeze readiness comes from `scripts/release-readiness.py --freeze`.

  - escalations created in the last N days (default 90) up to today (the
    config's `today`, else the real date): per team, per product, P1 count,
    still open, and the top team and product (ties broken by name);
  - systems nobody owns (`bus_factor` 0 or no named `primary`), listed first:
    nobody can change them, which is worse than bus factor 1 (the same "none"
    tier as scripts/bus-factor.py);
  - systems at raw bus factor 1 (`bus_factor` 1, with a named primary), with
    their squad and criticality, and how many of those are critical or high.

Facts (`--fact`):
    risk.escalations.total, risk.escalations.p1, risk.escalations.open
    risk.escalations.team.<team>, risk.escalations.top-team, risk.escalations.top-team-count
    risk.escalations.top-product, risk.escalations.top-product-count
    risk.no-owner, risk.no-owner-ids, risk.no-owner-critical-or-high
    risk.bus-factor-1, risk.bus-factor-1-ids, risk.bus-factor-1-critical-or-high

Read-only. Standard library only.
"""

import argparse
import importlib.util
import json
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

DAYS = 90


def today_of(cfg):
    return ft.today(cfg)


def top(counter):
    if not counter:
        return "none", 0
    name, n = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    return name, n


def signals(escalations, systems, today, days=DAYS):
    """`escalations` or `systems` as None means that key has no data: its facts read
    "no data for <key>" instead of zero."""
    since = today - timedelta(days=days)
    recent = [e for e in escalations or [] if since <= date.fromisoformat(e["created"][:10]) <= today]
    by_team = Counter(e["team"] for e in recent)
    by_product = Counter(e.get("product") or "unknown" for e in recent)
    def row(s):
        return {"id": s["id"], "squad": s.get("squad"), "criticality": s.get("criticality")}

    # Nobody owns it: bus factor 0 or no named primary (HB-333; the same rule as bus-factor.py's
    # "none" tier). It is its own fact so risk.bus-factor-1 keeps meaning exactly one owner.
    orphan = [row(s) for s in systems or [] if s.get("bus_factor") == 0 or not s.get("primary")]
    orphan_ids = {s["id"] for s in orphan}
    bf1 = [row(s) for s in systems or [] if s.get("bus_factor") == 1 and s["id"] not in orphan_ids]
    t_name, t_n = top(by_team)
    p_name, p_n = top(by_product)
    facts = {
        "risk.escalations.total": len(recent),
        "risk.escalations.p1": sum(1 for e in recent if e.get("priority") == "P1"),
        "risk.escalations.open": sum(1 for e in recent if not e.get("resolved")),
        "risk.escalations.top-team": t_name, "risk.escalations.top-team-count": t_n,
        "risk.escalations.top-product": p_name, "risk.escalations.top-product-count": p_n,
        "risk.no-owner": len(orphan),
        "risk.no-owner-ids": ", ".join(s["id"] for s in orphan) or "none",
        "risk.no-owner-critical-or-high": sum(1 for s in orphan if s["criticality"] in ("critical", "high")),
        "risk.bus-factor-1": len(bf1),
        "risk.bus-factor-1-ids": ", ".join(s["id"] for s in bf1) or "none",
        "risk.bus-factor-1-critical-or-high": sum(1 for s in bf1 if s["criticality"] in ("critical", "high")),
    }
    for team, n in sorted(by_team.items()):
        facts[f"risk.escalations.team.{team}"] = n
    if escalations is None:
        for k in [k for k in facts if k.startswith("risk.escalations.")]:
            del facts[k]
        for k in ("total", "p1", "open", "top-team", "top-team-count", "top-product", "top-product-count"):
            facts[f"risk.escalations.{k}"] = ft.no_data_text("incidents.escalations")
    if systems is None:
        for k in ("risk.no-owner", "risk.no-owner-ids", "risk.no-owner-critical-or-high",
                  "risk.bus-factor-1", "risk.bus-factor-1-ids", "risk.bus-factor-1-critical-or-high"):
            facts[k] = ft.no_data_text("knowledge.ownership")
    return {"window": [since.isoformat(), today.isoformat()], "by_team": dict(sorted(by_team.items())),
            "by_product": dict(sorted(by_product.items())), "no_owner": orphan, "bus_factor_1": bf1,
            "facts": facts}


def run(config=None, days=DAYS):
    cfg = ls.load_config(config)
    esc = ls.load("incidents.escalations", cfg)
    own = ls.load("knowledge.ownership", cfg)
    escalations = None if ft.no_data(esc) else esc.get("escalations") or []
    systems = None if ft.no_data(own) else own.get("systems") or []
    out = signals(escalations, systems, today_of(cfg), days)
    out["no_data"] = [k for k, d in (("incidents.escalations", esc), ("knowledge.ownership", own)) if ft.no_data(d)]
    return out


def table(result):
    out = [f"Risk signals, {result['window'][0]} to {result['window'][1]} (team level, no names)", ""]
    for k in result["no_data"]:
        out.append(f"no data for {k}")
    out.append("Escalations by team:    " + ", ".join(f"{t} {n}" for t, n in result["by_team"].items()))
    out.append("Escalations by product: " + ", ".join(f"{p} {n}" for p, n in result["by_product"].items()))
    out.append("Nobody owns it:         " + (", ".join(f"{s['id']} ({s['squad']}, {s['criticality']})"
                                                        for s in result["no_owner"]) or "none"))
    out.append("Bus factor 1:           " + ", ".join(f"{s['id']} ({s['squad']}, {s['criticality']})"
                                                       for s in result["bus_factor_1"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--days", type=int, default=DAYS, help="escalation window in days (default 90)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="print every result as JSON")
    g.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        result = run(args.config, args.days)
    except ls.SourceError as e:
        print(f"risk-signals: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in result["facts"]:
            print(f"risk-signals: no fact {args.fact}", file=sys.stderr)
            return 1
        print(result["facts"][args.fact])
    elif args.json:
        print(json.dumps(ls.read_log.stamp(result), indent=2, ensure_ascii=False))
    else:
        print(table(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
