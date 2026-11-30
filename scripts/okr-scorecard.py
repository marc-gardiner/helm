#!/usr/bin/env python3
"""OKR scorecard: each key result scored, with the source line it rests on.

    python scripts/okr-scorecard.py [--config PATH] [--json | --fact ID]

Reads `okrs`. Per key result (KR):
  kind      hold      the baseline already meets the target (higher-is-better:
                      baseline >= target; lower-is-better: baseline <= target)
            progress  otherwise
  score     progress: % to target, whole number
                higher-is-better  (current - baseline) / (target - baseline)
                lower-is-better   (baseline - current) / (baseline - target)
                (negative = moved the wrong way)
            hold: "holding" when current meets the target, else "breached"
  gap       hold KRs: current - target (signed, in the KR's unit)
  source    the KR record's `source` when it has one; else, for a JSON file
            source, `<file>:<line>` of the KR's "current" value (the number that
            moves), or of its "id" line when "current" is on another record's line
Owner status and confidence are reported as given, never changed.

When `okrs` has no data (none, missing, or not readable as JSON), every fact id,
including the per-KR ones (okr.<KR>.score), reads "no data for okrs", exit 0.

Read-only. Standard library only.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

KEY = "okrs"


def id_lines(cfg):
    """KR id -> 'file:line' of its "current" value (or its "id" line) for a file source; {} otherwise."""
    src = ft.ls.resolve(KEY, cfg)
    if src.get("kind") != "file":
        return {}
    files = ft.ls.cc.resolve_files(src)
    if not files:
        return {}
    path = files[0]
    out, last_id = {}, None
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        for m in re.finditer(r'"id"\s*:\s*"([^"]+)"', line):
            last_id = m.group(1)
            out.setdefault(last_id, f"{ft.ls.cc.shown(path)}:{n}")
        if last_id and re.search(r'"current"\s*:', line) and not out.get(("current", last_id)):
            out[("current", last_id)] = f"{ft.ls.cc.shown(path)}:{n}"
    return {k: out.get(("current", k), v) for k, v in out.items() if isinstance(k, str)}


def num(x):
    """A score as a plain number: 60 not 60.0."""
    return int(x) if float(x).is_integer() else round(x, 4)


def score(kr):
    b, c, t = kr["baseline"], kr["current"], kr["target"]
    lower = kr.get("direction") == "lower-is-better"
    hold = (b <= t) if lower else (b >= t)
    if hold:
        meets = (c <= t) if lower else (c >= t)
        return "hold", "holding" if meets else "breached", num(round(c - t, 4))
    span = (b - t) if lower else (t - b)
    moved = (b - c) if lower else (c - b)
    return "progress", round(100 * moved / span), None


def compute(cfg, args):
    data = ft.load(KEY, cfg)
    missing = ft.no_data(data)
    if missing:
        data = {}  # computed on nothing only to list every fact id; each one then reads "no data"
    lines = {} if missing else id_lines(cfg)
    krs = []
    for o in data.get("objectives", []):
        for kr in o.get("key_results", []):
            kind, sc, gap = score(kr)
            krs.append({"objective": o["id"], "id": kr["id"], "statement": kr["statement"],
                        "baseline": kr["baseline"], "current": kr["current"], "target": kr["target"],
                        "unit": kr.get("unit"), "direction": kr.get("direction", "higher-is-better"),
                        "kind": kind, "score": sc, "gap": gap, "owner_status": kr.get("status"),
                        "owner_confidence": kr.get("owner_confidence"),
                        "linked_initiative": kr.get("linked_initiative"),
                        "source": kr.get("source") or lines.get(kr["id"]) or f"{KEY}:{kr['id']}"})
    facts = {
        "okr.krs": len(krs),
        "okr.hold-krs": ft.keys_list(k["id"] for k in krs if k["kind"] == "hold"),
        "okr.breached": sum(1 for k in krs if k["score"] == "breached"),
        "okr.owner-on-track": sum(1 for k in krs if k["owner_status"] == "on-track"),
        "okr.owner-at-risk-or-behind": sum(1 for k in krs if k["owner_status"] in ("at-risk", "behind", "off-track")),
    }
    for k in krs:
        facts[f"okr.{k['id']}.score"] = k["score"]
        if k["gap"] is not None:
            facts[f"okr.{k['id']}.gap"] = k["gap"]
        facts[f"okr.{k['id']}.source"] = k["source"]
    if missing:
        msg = ft.no_data_text(KEY)
        return {"no_data": [KEY], "no_data_prefix": {"okr.": msg}, "facts": {k: msg for k in facts}}
    return {"quarter": data.get("quarter"), "quarter_end": data.get("quarter_end"), "as_of": data.get("as_of"),
            "no_data": [], "krs": krs, "facts": facts}


def render(res):
    if res["no_data"]:
        print(ft.no_data_text(KEY))
        return
    print(f"OKR scorecard — {res['quarter']} — as of {res['as_of']}")
    print()
    print(f"{'KR':<7} {'b -> c -> t':<20} {'kind':<8} {'score':>8} {'gap':>6} {'owner':<11} {'conf':>4}  source")
    for k in res["krs"]:
        bct = f"{k['baseline']} -> {k['current']} -> {k['target']}"
        sc = f"{k['score']}%" if k["kind"] == "progress" else k["score"]
        gap = "" if k["gap"] is None else k["gap"]
        print(f"{k['id']:<7} {bct:<20} {k['kind']:<8} {sc:>8} {gap:>6} {k['owner_status']:<11} "
              f"{k['owner_confidence']:>4}  {k['source']}")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render))
