#!/usr/bin/env python3
"""AI tool adoption: seats against evidence of use, and the SDLC-stage map.

    python scripts/ai-adoption.py [--config PATH] [--json | --fact ID]

Reads `tools.ai-adoption`. Per tool: seats, 30-day active users (when a usage
export exists), use % = active / seats, idle seats = seats - active. A tool with no
`usage` block has NO DATA: its use is unknown, not zero, so it is left out of every
total and listed by name instead. Classes:
  well used      use >= 70%
  under-used     use < 70%
  no usage data  no usage block
Right-size (under-used tools only): seats_to = ceil(active / 0.85), the seat count at
which the tool would be ~85% used; seat cut = seats - seats_to.

SDLC-stage map: the stages planning, requirements, design, coding, review,
testing, release, operations (plus any other stage a tool names). Per stage: the
tools meant for it, and a coverage call: "evidence of use" (a tool with usage data
and at least one active user), "seats, no usage data" (only tools without data),
or "no tool".

When `tools.ai-adoption` has no data (none, missing, or not readable as JSON), every
fact id, including the per-tool ones (ai.<tool>.use-pct), is "no data for
tools.ai-adoption", exit 0.
Read-only. Standard library only.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

STAGES = ["planning", "requirements", "design", "coding", "review", "testing", "release", "operations"]
WELL_USED = 70
TARGET_USE = 0.85
KEY = "tools.ai-adoption"


def slug(name):
    return "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-")


def compute(cfg, args):
    data = ft.load(KEY, cfg)
    missing = ft.no_data(data)
    if missing:
        data = {}  # computed on nothing only to list every fact id; each one then reads "no data"
    tools = []
    for t in data.get("tools", []):
        u = t.get("usage")
        if u is None:
            tools.append({"tool": t["tool"], "seats": t["seats"], "active": None, "use_pct": None,
                          "idle": None, "class": "no usage data", "stages": t.get("sdlc_stages", []),
                          "source": t.get("source"), "usage_source": None, "seat_cut": None})
            continue
        active = u["active_users_30d"]
        use = ft.pct(active, t["seats"])
        under = use is not None and use < WELL_USED
        cut = t["seats"] - max(1, math.ceil(active / TARGET_USE)) if under else 0
        tools.append({"tool": t["tool"], "seats": t["seats"], "active": active, "use_pct": use,
                      "idle": t["seats"] - active,
                      "class": "well used" if use is not None and use >= WELL_USED else "under-used",
                      "stages": t.get("sdlc_stages", []), "source": t.get("source"),
                      "usage_source": u.get("source"), "seat_cut": cut})
    stages = STAGES + sorted({s for t in tools for s in t["stages"]} - set(STAGES))
    stage_map = []
    for s in stages:
        on = [t for t in tools if s in t["stages"]]
        if any(t["active"] for t in on):
            cover = "evidence of use"
        elif on:
            cover = "seats, no usage data" if all(t["active"] is None for t in on) else "seats, no active users"
        else:
            cover = "no tool"
        stage_map.append({"stage": s, "tools": [t["tool"] for t in on], "coverage": cover})
    known = [t for t in tools if t["active"] is not None]
    nodata = [t for t in tools if t["active"] is None]
    facts = {
        "ai.tools": len(tools),
        "ai.seats": sum(t["seats"] for t in tools),
        "ai.no-usage-data": ft.keys_list(t["tool"] for t in nodata),
        "ai.seats-no-usage-data": sum(t["seats"] for t in nodata),
        "ai.seats-with-data": sum(t["seats"] for t in known),
        "ai.active-with-data": sum(t["active"] for t in known),
        "ai.idle-seats": sum(t["idle"] for t in known),
        "ai.under-used": ft.keys_list(t["tool"] for t in known if t["class"] == "under-used"),
        "ai.stages-no-tool": ft.keys_list(s["stage"] for s in stage_map if s["coverage"] == "no tool"),
        "ai.stages-no-evidence": ft.keys_list(s["stage"] for s in stage_map if s["coverage"].startswith("seats")),
    }
    for t in tools:
        k = slug(t["tool"])
        facts[f"ai.{k}.use-pct"] = t["use_pct"] if t["use_pct"] is not None else "no usage data"
        facts[f"ai.{k}.idle-seats"] = t["idle"] if t["idle"] is not None else "no usage data"
        facts[f"ai.{k}.seat-cut"] = t["seat_cut"] if t["seat_cut"] is not None else "no usage data"
    if missing:
        msg = ft.no_data_text(KEY)
        return {"no_data": [KEY], "no_data_prefix": {"ai.": msg}, "facts": {k: msg for k in facts}}
    return {"as_of": data.get("as_of"), "no_data": [], "tools": tools, "stages": stage_map, "facts": facts}


def render(res):
    if res["no_data"]:
        print(ft.no_data_text(KEY))
        return
    print(f"AI tool adoption — as of {res['as_of']}")
    print()
    print(f"{'tool':<12} {'seats':>5} {'active':>6} {'use %':>6} {'idle':>5} {'cut':>4}  class")
    for t in res["tools"]:
        dash = "-"
        print(f"{t['tool']:<12} {t['seats']:>5} {t['active'] if t['active'] is not None else dash:>6} "
              f"{t['use_pct'] if t['use_pct'] is not None else dash:>6} "
              f"{t['idle'] if t['idle'] is not None else dash:>5} "
              f"{t['seat_cut'] if t['seat_cut'] is not None else dash:>4}  {t['class']}")
    print()
    print(f"{'stage':<13} {'coverage':<22} tools")
    for s in res["stages"]:
        print(f"{s['stage']:<13} {s['coverage']:<22} {', '.join(s['tools']) or '-'}")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render))
