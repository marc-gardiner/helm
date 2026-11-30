#!/usr/bin/env python3
"""Build the world-model ownership snapshot from every ownership claim.

    python scripts/world-model.py [--config PATH]            # conflicts, unowned, roster drift
    python scripts/world-model.py --json                      # the whole snapshot
    python scripts/world-model.py --write                     # save <output_dir>/world-model-<today>.json
    python scripts/world-model.py --fact world-model.conflicts

Reads (through the config, with load-source.py's renames and drops):
  org.ownership-claims       every claim: CODEOWNERS, repo pages, data-flow diagram, team topology
  org                        the teams, their type and lead
  career.engineers           the HR roster stand-in (with the leads in `org`)
  repos.settings             the code host's repo list; a repo with one team is a claim too
  knowledge.ownership        the squad each critical system sits with (a claim)
  architecture.service-map   the owning squad of each service (a claim; "none" names no owner)
  people.names               only to check every id has a name; no name enters the snapshot

The snapshot follows plans/todo-list-features.md Formats C and passes
scripts/check-snapshot.py: a unit's owner_team is set only when every claim agrees
(or an answer is recorded); otherwise it is null and the unit is in `conflicts`.
Extra fields: `workstream_conflicts` (workstreams whose claims name different teams, in
the conflict shape with `workstream` for `unit`; not in `conflicts`, which holds units only,
and not counted in world-model.conflicts), `unowned` (units, and `workstream:<id>`s, no
source gives an owner), `roster_drift`,
`stale_claims` (repo claims the code host doesn't list), `no_data` (keys that had no
data), and per conflict the `question` and `teams`. People appear as ids only.

A key with no data (`none`, missing, or a source the script can't read as JSON) is never a
finding: with `repos.settings` missing, no repo is called gone (`in_code_host` is null and
the stale-claims fact reads "no data for repos.settings"); with `career.engineers` or
`org.ownership-claims` missing, roster drift is unknown (`roster_drift.no_data` names the
key and the drift facts read "no data for <key>"). Every person claim is compared with the
roster; `world-model.team-mismatch` counts people, not claims.

Answers: when an earlier snapshot in <output_dir> (or --previous PATH) records
`answer: {owner_team, source, date}` on a unit, the answer is carried forward. An earlier
snapshot that can't be read, or a --previous that is not a file, stops the run (exit 1, naming the file)
so no answer is lost.
`org` with no data stops it too, and --write refuses a snapshot that fails check-snapshot.

Read-only on every source. --write writes one file, into output_dir only.
Standard library only.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import script_kit as kit  # noqa: E402

UNIT_KINDS = ("repo", "path", "system")


def family(ref):
    """The source a claim ref comes from: 'CODEOWNERS:payments-api:1' -> 'codeowners'."""
    head = str(ref).split(":", 1)[0]
    head = re.sub(r"\.(ya?ml|json|md|toml|csv)$", "", head, flags=re.IGNORECASE)
    return head.lower()


def humanize(slug):
    words = slug.replace("_", "-").split("-")
    return " ".join(words).capitalize()


def team_alias(mission):
    """A plain-language name from the mission: its first phrase."""
    first = re.split(r",| and |\.", mission or "", maxsplit=1)[0].strip()
    return first


def latest_previous(out_dir):
    files = sorted(Path(out_dir).glob("world-model-*.json")) if Path(out_dir).is_dir() else []
    return files[-1] if files else None


def read_answers(path):
    """{unit id: answer} from an earlier snapshot ({} if there is none).

    A snapshot that exists but can't be read (a stray comma in a hand edit) is an error, not
    "no answers": carrying on would drop the recorded answers and --write would overwrite it."""
    if not path or not Path(path).is_file():
        return {}
    try:
        snap = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        if not isinstance(snap, dict):
            raise ValueError("not a snapshot object")
    except (OSError, ValueError) as e:  # UnicodeDecodeError and JSONDecodeError are ValueErrors
        raise kit.ls.SourceError(f"can't read the earlier snapshot {kit.ls.cc.shown(Path(path))}: {e}; "
                                 "fix it or pass --previous") from e
    out = {}
    for u in snap.get("units") or []:
        a = u.get("answer") if isinstance(u, dict) else None
        if isinstance(a, dict) and a.get("owner_team") and a.get("source") and a.get("date"):
            out[u.get("id")] = {"owner_team": a["owner_team"], "source": a["source"], "date": a["date"]}
    return out


def dispute(kind, label, claims, lead_of):
    """The question, teams, claims and who to ask for a unit or workstream whose claims
    ({source, owner_team, as_of}) name more than one team."""
    claimed = sorted({c["owner_team"] for c in claims})
    newest = max(claims, key=lambda c: c["as_of"] or "")
    leads = [f"{lead_of[t]} ({t} lead)" if lead_of.get(t) else f"the {t} lead" for t in claimed]
    return {
        "question": f"Who owns {kind} {label}: {' or '.join(claimed)}?",
        "teams": claimed,
        "claims": [f"{c['source']} ({c['as_of']}): {c['owner_team']}" for c in claims],
        "ask": f"{' and '.join(leads)}; newest claim {newest['source']} ({newest['as_of']}) "
               f"says {newest['owner_team']}; the director decides if they don't agree",
    }


def build(cfg, previous=None):
    """The snapshot dict (Formats C plus the extra fields)."""
    asof = kit.today(cfg).isoformat()
    missing = []  # keys with no data: what depends on them reads "no data for <key>"
    claims_data = kit.load("org.ownership-claims", cfg, missing)
    org = kit.load("org", cfg, missing)
    engineers = kit.load("career.engineers", cfg, missing)
    settings = kit.load("repos.settings", cfg, missing)
    knowledge = kit.load("knowledge.ownership", cfg, missing)
    service_map = kit.load("architecture.service-map", cfg, missing)
    names = kit.load("people.names", cfg, missing)

    if not org:
        raise kit.ls.SourceError("no data for org: the snapshot needs the teams")
    squads = org.get("squads") or []
    team_ids = {s["id"] for s in squads}
    lead_of = {s["id"]: s.get("lead", "") for s in squads}

    # -- sources ---------------------------------------------------------------
    sources = {}

    def add_source(sid, path, as_of):
        cur = sources.setdefault(sid, {"id": sid, "path": path, "as_of": as_of or asof})
        if as_of and as_of > cur["as_of"]:
            cur["as_of"] = as_of

    # -- every claim, normalised to (kind, unit_id, owner|None, ref, as_of, source id)
    raw = []
    for c in claims_data.get("claims") or []:
        sid = family(c.get("source", ""))
        add_source(sid, f"org.ownership-claims#{str(c.get('source', '')).split(':', 1)[0]}", c.get("as_of"))
        raw.append({"kind": c.get("unit_kind"), "unit": c.get("unit_id"), "owner": c.get("owner_team"),
                    "ref": c.get("source", ""), "as_of": c.get("as_of", ""), "workstream": c.get("workstream", "")})
    settings_repos = {r["repo"]: r for r in settings.get("repos") or []}
    for r in settings_repos.values():
        teams = r.get("teams") or []
        add_source("repos.settings", "repos.settings", r.get("as_of") or settings.get("as_of"))
        raw.append({"kind": "repo", "unit": r["repo"], "owner": teams[0] if len(teams) == 1 else None,
                    "ref": r.get("source") or f"repos.settings:{r['repo']}", "as_of": r.get("as_of", ""),
                    "workstream": ""})
    for s in knowledge.get("systems") or []:
        add_source("knowledge.ownership", "knowledge.ownership", knowledge.get("as_of"))
        raw.append({"kind": "system", "unit": s["id"], "owner": s.get("squad"),
                    "ref": f"knowledge.ownership:{s['id']}", "as_of": knowledge.get("as_of", ""), "workstream": ""})
    for s in service_map.get("services") or []:
        add_source("architecture.service-map", "architecture.service-map", service_map.get("as_of"))
        owner = s.get("owning_squad")
        raw.append({"kind": "system", "unit": s["id"], "owner": owner if owner in team_ids else None,
                    "ref": f"architecture.service-map:{s['id']}", "as_of": service_map.get("as_of", ""),
                    "workstream": ""})

    # -- units -----------------------------------------------------------------
    answers = read_answers(previous)
    units, order = {}, []
    for c in raw:
        if c["kind"] not in UNIT_KINDS:
            continue
        uid = f"{c['kind']}:{c['unit']}"
        if uid not in units:
            repo, path = "", ""
            if c["kind"] == "repo":
                repo = c["unit"]
            elif c["kind"] == "path":
                repo, _, path = c["unit"].partition("/")
            units[uid] = {"id": uid, "kind": c["kind"], "repo": repo, "path": path,
                          "workstream": c["workstream"] or "", "owner_team": None, "claims": [], "mentions": []}
            order.append(uid)
        u = units[uid]
        if c["workstream"] and not u["workstream"]:
            u["workstream"] = c["workstream"]
        if c["owner"]:
            u["claims"].append({"source": c["ref"], "owner_team": c["owner"], "as_of": c["as_of"]})
        else:
            u["mentions"].append({"source": c["ref"], "as_of": c["as_of"]})

    consumers = {s["id"]: s.get("consumers") or [] for s in service_map.get("services") or []}
    conflicts, unowned = [], []
    for uid in order:
        u = units[uid]
        claimed = sorted({c["owner_team"] for c in u["claims"]})
        if uid in answers:
            u["answer"] = answers[uid]
            u["owner_team"] = answers[uid]["owner_team"]
        elif len(claimed) == 1:
            u["owner_team"] = claimed[0]
        elif len(claimed) > 1:
            conflicts.append({"unit": uid, **dispute(u["kind"], uid.split(":", 1)[1], u["claims"], lead_of)})
        else:
            name = uid.split(":", 1)[1]
            near = [t for t in consumers.get(name, []) if t in team_ids]
            unowned.append({
                "unit": uid,
                "mentions": [m["source"] for m in u["mentions"]],
                "candidates": near,
                "ask": "the director assigns an owner; no source names one"
                       + (f"; teams that consume it: {', '.join(near)}" if near else ""),
            })
        if not u["mentions"]:
            del u["mentions"]

    # -- teams, people, repos, workstreams ---------------------------------------
    teams = [{"id": s["id"], "name": s.get("name", s["id"]), "alias": team_alias(s.get("mission", "")),
              "type": s.get("type", "stream-aligned"), "lead_id": s.get("lead", "")} for s in squads]
    roster = {}
    for s in squads:
        if s.get("lead"):
            roster[s["lead"]] = {"id": s["lead"], "team": s["id"], "role": "lead"}
    for e in engineers.get("engineers") or []:
        roster.setdefault(e["id"], {"id": e["id"], "team": e.get("squad", ""), "role": "engineer"})
    people = [p for p in roster.values() if p["team"] in team_ids]

    person_claims = [c for c in raw if c["kind"] == "person"]
    claimed_people = {}  # every claim per person, not only the first
    for c in person_claims:
        claimed_people.setdefault(c["unit"], []).append(c)
    named = set((names.get("people") or {}).keys())
    # Drift compares the claims with the roster: with either side missing it is unknown, not "everyone".
    drift_missing = [k for k in ("org.ownership-claims", "career.engineers") if k in missing]
    compare = {} if drift_missing else claimed_people
    drift = {
        "in_claims_not_on_roster": [{"id": pid, "claimed_team": ", ".join(dict.fromkeys(c["owner"] for c in cs)),
                                     "source": ", ".join(c["ref"] for c in cs)}
                                    for pid, cs in compare.items() if pid not in roster],
        "on_roster_not_in_claims": [] if drift_missing else
                                   [{"id": pid, "roster_team": p["team"]}
                                    for pid, p in roster.items() if pid not in claimed_people],
        "team_mismatch": [{"id": pid, "roster_team": roster[pid]["team"], "claimed_team": c["owner"], "source": c["ref"]}
                          for pid, cs in compare.items() if pid in roster
                          for c in cs if c["owner"] != roster[pid]["team"]],
        "no_display_name": sorted(pid for pid in set(roster) | set(claimed_people) if names and pid not in named),
        "no_data": drift_missing,
    }

    repo_ids = list(dict.fromkeys(list(settings_repos) + [u["repo"] for u in units.values() if u["kind"] == "repo"]))
    repos = []
    stale = []
    host_known = "repos.settings" not in missing  # "not in the list" means "gone" only when there is a list
    for rid in repo_ids:
        r = settings_repos.get(rid, {})
        unit = units.get(f"repo:{rid}", {})
        repos.append({"id": rid, "product": r.get("product", ""), "owner_team": unit.get("owner_team"),
                      "archived": bool(r.get("archived", False)),
                      "in_code_host": (rid in settings_repos) if host_known else None})
        if host_known and rid not in settings_repos:
            stale.append({"repo": rid, "claims": [c["source"] for c in unit.get("claims", [])],
                          "ask": "confirm the repo is archived or gone, then drop the claim from its source"})

    ws_claims = {}
    for c in raw:
        if c["kind"] == "workstream":
            ws_claims.setdefault(c["unit"], []).append(c)
    workstreams, ws_conflicts = [], []
    for wid, cs in ws_claims.items():
        owners = sorted({c["owner"] for c in cs if c["owner"]})
        workstreams.append({"id": wid, "name": humanize(wid), "owner_team": owners[0] if len(owners) == 1 else None,
                            "sme_ids": [], "claims": [f"{c['ref']}: {c['owner']}" for c in cs]})
        # a workstream is not a unit (check-snapshot keeps `conflicts` to units), so its
        # disagreements and gaps go in their own lists, in the same shape
        if len(owners) > 1:
            ws_conflicts.append({"workstream": wid, **dispute(
                "workstream", wid, [{"source": c["ref"], "owner_team": c["owner"], "as_of": c["as_of"]}
                                    for c in cs if c["owner"]], lead_of)})
        elif not owners:
            unowned.append({"unit": f"workstream:{wid}", "mentions": [c["ref"] for c in cs], "candidates": [],
                            "ask": "the director assigns an owner; no source names one"})

    return {
        "as_of": asof,
        "sources": sorted(sources.values(), key=lambda s: s["id"]),
        "teams": teams,
        "people": people,
        "repos": repos,
        "workstreams": workstreams,
        "units": [units[u] for u in order],
        "conflicts": conflicts,
        "workstream_conflicts": ws_conflicts,
        "unowned": unowned,
        "roster_drift": drift,
        "stale_claims": stale,
        "no_data": missing,
    }


def facts(snap):
    d = snap["roster_drift"]
    answered = [u for u in snap["units"] if u.get("answer")]
    out = {
        "world-model.units": len(snap["units"]),
        "world-model.conflicts": len(snap["conflicts"]),
        "world-model.conflict-units": [c["unit"] for c in snap["conflicts"]],
        "world-model.workstream-conflicts": len(snap.get("workstream_conflicts") or []),
        "world-model.workstream-conflict-ids": [c["workstream"] for c in snap.get("workstream_conflicts") or []],
        "world-model.unowned": len(snap["unowned"]),
        "world-model.unowned-units": [u["unit"] for u in snap["unowned"]],
        "world-model.roster-drift": len(d["in_claims_not_on_roster"]) + len(d["on_roster_not_in_claims"])
                                    + len({x["id"] for x in d["team_mismatch"]}),
        "world-model.claims-not-on-roster": [x["id"] for x in d["in_claims_not_on_roster"]],
        "world-model.roster-not-in-claims": [x["id"] for x in d["on_roster_not_in_claims"]],
        "world-model.team-mismatch": len({x["id"] for x in d["team_mismatch"]}),  # people, not claims
        "world-model.stale-repo-claims": [s["repo"] for s in snap["stale_claims"]],
        "world-model.answers": len(answered),
        "world-model.owned-units": sum(1 for u in snap["units"] if u["owner_team"]),
    }
    if d.get("no_data"):
        for k in ("roster-drift", "claims-not-on-roster", "roster-not-in-claims", "team-mismatch"):
            out[f"world-model.{k}"] = kit.no_data_text(d["no_data"])
    if "repos.settings" in snap.get("no_data", []):
        out["world-model.stale-repo-claims"] = kit.no_data_text(["repos.settings"])
    return out


def human(snap):
    ws = snap.get("workstream_conflicts") or []
    out = [f"world-model snapshot as of {snap['as_of']}: {len(snap['units'])} units, "
           f"{len(snap['conflicts'])} conflict(s)" + (f" and {len(ws)} workstream conflict(s)" if ws else "")
           + f", {len(snap['unowned'])} unowned", ""]
    out.append("Conflicts")
    out.append(kit.table([[i + 1, c["question"], " | ".join(c["claims"]), c["ask"]]
                          for i, c in enumerate(snap["conflicts"] + ws)], ["#", "question", "claims", "ask"]))
    out += ["", "Unowned units"]
    out.append(kit.table([[u["unit"], u["mentions"], u["ask"]] for u in snap["unowned"]], ["unit", "mentioned by", "ask"]))
    d = snap["roster_drift"]
    out += ["", "Roster drift"]
    rows = [["in claims, not on roster", x["id"], x["claimed_team"], x["source"]] for x in d["in_claims_not_on_roster"]]
    rows += [["on roster, not in claims", x["id"], x["roster_team"], ""] for x in d["on_roster_not_in_claims"]]
    rows += [["team differs", x["id"], f"{x['roster_team']} vs {x['claimed_team']}", x["source"]] for x in d["team_mismatch"]]
    rows += [["no display name", pid, "", ""] for pid in d["no_display_name"]]
    if d.get("no_data"):
        out.append(kit.no_data_text(d["no_data"]))
    out.append(kit.table(rows, ["drift", "person id", "team", "source"]))
    out += ["", "Repo claims the code host doesn't list"]
    if "repos.settings" in snap.get("no_data", []):
        out.append(kit.no_data_text(["repos.settings"]))
    else:
        out.append(kit.table([[s["repo"], s["claims"], s["ask"]] for s in snap["stale_claims"]], ["repo", "claims", "ask"]))
    answered = [u for u in snap["units"] if u.get("answer")]
    out += ["", "Answers so far"]
    out.append(kit.table([[u["id"], u["answer"]["owner_team"], u["answer"]["source"], u["answer"]["date"]]
                          for u in answered], ["unit", "owner", "source", "date"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--json", action="store_true", help="print the whole snapshot as JSON")
    ap.add_argument("--write", action="store_true", help="save the snapshot to <output_dir>/world-model-<today>.json")
    ap.add_argument("--previous", help="earlier snapshot to carry answers from (default: the latest in output_dir)")
    ap.add_argument("--fact", help="print one fact's value")
    args = ap.parse_args(argv)
    kit.setup_streams()
    try:
        cfg = kit.config(args.config)
        out_dir = kit.output_dir(cfg)
        if args.previous and not Path(args.previous).is_file():  # a named file that's missing is a typo, not "no answers"
            raise kit.ls.SourceError(f"no such file for --previous: {args.previous}")
        previous = args.previous or latest_previous(out_dir)
        snap = build(cfg, previous)
    except kit.ls.SourceError as e:
        print(f"world-model: {e}", file=sys.stderr)
        return 1
    if args.fact:
        return kit.print_fact(facts(snap), args.fact)
    if args.write:
        errors = kit.load_script("check-snapshot").check(snap)
        if errors:  # never leave a snapshot other skills would read as the latest and that fails the check
            print("world-model: the snapshot fails check-snapshot, so nothing was written:", file=sys.stderr)
            for e in errors:
                print(f"  {e}", file=sys.stderr)
            return 1
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / f"world-model-{snap['as_of']}.json"
        target.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {kit.ls.cc.shown(target)}")
        return 0
    if args.json:
        kit.print_json(snap)
    else:
        print(human(snap))
    return 0


if __name__ == "__main__":
    sys.exit(main())
