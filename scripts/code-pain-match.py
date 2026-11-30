#!/usr/bin/env python3
"""Code health vs customer pain: do support clusters land on the code hot spots?

    python scripts/code-pain-match.py --map MODULE=CLUSTER[,MODULE=CLUSTER...]
                                      [--config PATH] [--json | --fact ID]

The match test is fixed here, before any data is read (the skill states the same
test in its report before it runs this):

  hot spot    a `code.activity` module with churn_90d >= 40 AND defects_90d >= 5
  pain        a module whose mapped `support.tickets` clusters hold >= 20 tickets
              in all (the clusters' `count`)
  match       a module that is both hot and in pain
  overlap     matches / modules that are hot or in pain (or both)
  verdict     "shapes match"     overlap >= 60%
              "partial match"    overlap 30-59%
              "shapes differ"    overlap < 30%
              "no data"          either key is none, or no module is hot or in pain

--map says which support cluster lands on which module (`<repo>/<path>` as
code.activity writes it, = a cluster id). It is the one judgment input: the skill
builds it from each cluster's title and suspected cause and prints it in the report,
so the Check commands can repeat it. A cluster may map to several modules; a
module may carry several clusters. Unmapped clusters are listed, not guessed.

Read-only. Standard library only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fact_tool as ft  # noqa: E402

HOT_CHURN = 40
HOT_DEFECTS = 5
PAIN_TICKETS = 20
MATCH_AT = 60
PARTIAL_AT = 30
FACTS = ("codehealth.hot", "codehealth.pain", "codehealth.match", "codehealth.hot-or-pain", "codehealth.overlap-pct",
         "codehealth.verdict", "codehealth.match-modules", "codehealth.hot-no-pain",
         "codehealth.pain-no-hot", "codehealth.unmapped-clusters")


def parse_map(text):
    pairs = []
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ValueError(f"--map entry '{part}' is not MODULE=CLUSTER")
        mod, cl = part.rsplit("=", 1)
        pairs.append((mod.strip(), cl.strip()))
    return pairs


def compute(cfg, args):
    code = ft.load("code.activity", cfg)
    support = ft.load("support.tickets", cfg)
    missing = [k for k, d in (("code.activity", code), ("support.tickets", support)) if ft.no_data(d)]
    if missing:
        msg = "no data for " + " and ".join(missing)
        facts = {k: msg for k in FACTS}
        facts["codehealth.verdict"] = "no data"
        return {"no_data": missing, "facts": facts}
    pairs = parse_map(args.map)
    if not pairs:
        raise ValueError("give --map MODULE=CLUSTER[,...] (the skill builds it before running this)")
    modules = {f"{m['repo']}/{m['path']}": m for m in code.get("modules", [])}
    clusters = {c["id"]: c for c in support.get("clusters", [])}
    for mod, cl in pairs:
        if mod not in modules:
            raise ValueError(f"--map: {mod} is not a code.activity module")
        if cl not in clusters:
            raise ValueError(f"--map: {cl} is not a support.tickets cluster")
    pain_of = {}
    for mod, cl in pairs:
        pain_of.setdefault(mod, []).append(cl)
    rows = []
    for label, m in modules.items():
        cls = pain_of.get(label, [])
        tickets = sum(clusters[c]["count"] for c in cls)
        hot = m["churn_90d"] >= HOT_CHURN and m["defects_90d"] >= HOT_DEFECTS
        pain = tickets >= PAIN_TICKETS
        rows.append({"module": label, "owner_team": m.get("owner_team"), "churn_90d": m["churn_90d"],
                     "defects_90d": m["defects_90d"], "clusters": cls, "tickets": tickets,
                     "hot": hot, "pain": pain,
                     "cell": "match" if hot and pain else "hot, no pain" if hot else
                             "pain, not hot" if pain else "neither",
                     "source": m.get("source")})
    hot = [r for r in rows if r["hot"]]
    pain = [r for r in rows if r["pain"]]
    match = [r for r in rows if r["hot"] and r["pain"]]
    either = [r for r in rows if r["hot"] or r["pain"]]
    overlap = ft.pct(len(match), len(either))
    if overlap is None:
        verdict = "no data"
    elif overlap >= MATCH_AT:
        verdict = "shapes match"
    elif overlap >= PARTIAL_AT:
        verdict = "partial match"
    else:
        verdict = "shapes differ"
    mapped = {cl for _, cl in pairs}
    unmapped = [c for c in clusters if c not in mapped]
    facts = {
        "codehealth.hot": len(hot),
        "codehealth.pain": len(pain),
        "codehealth.match": len(match),
        "codehealth.hot-or-pain": len(either),
        "codehealth.overlap-pct": overlap if overlap is not None else "no data",
        "codehealth.verdict": verdict,
        "codehealth.match-modules": ft.keys_list(r["module"] for r in match),
        "codehealth.hot-no-pain": ft.keys_list(r["module"] for r in hot if not r["pain"]),
        "codehealth.pain-no-hot": ft.keys_list(r["module"] for r in pain if not r["hot"]),
        "codehealth.unmapped-clusters": ft.keys_list(unmapped),
    }
    return {"no_data": [], "test": {"hot_churn": HOT_CHURN, "hot_defects": HOT_DEFECTS,
                                    "pain_tickets": PAIN_TICKETS, "match_at": MATCH_AT, "partial_at": PARTIAL_AT},
            "map": [{"module": m, "cluster": c} for m, c in pairs], "modules": rows, "facts": facts}


def render(res):
    if res["no_data"]:
        print("no data for " + " and ".join(res["no_data"]) + " - the match can't be run")
        return
    t = res["test"]
    print(f"Match test: hot = churn >= {t['hot_churn']} and defects >= {t['hot_defects']}; "
          f"pain = mapped tickets >= {t['pain_tickets']}; shapes match at overlap >= {t['match_at']}%, "
          f"partial at >= {t['partial_at']}%")
    print()
    print(f"{'module':<34} {'team':<9} {'churn':>5} {'defects':>7} {'tickets':>7}  cell (clusters)")
    for r in res["modules"]:
        print(f"{r['module']:<34} {r['owner_team']:<9} {r['churn_90d']:>5} {r['defects_90d']:>7} "
              f"{r['tickets']:>7}  {r['cell']} ({', '.join(r['clusters']) or '-'})")


def add_args(ap):
    ap.add_argument("--map", help="MODULE=CLUSTER pairs, comma-separated (MODULE as <repo>/<path>)")


if __name__ == "__main__":
    sys.exit(ft.run(__doc__.split("\n\n")[0], compute, render, add_args=add_args))
