---
name: world-model
argument-hint: "[build | answer <unit> <team> <source>]"
description: >
  Build one ownership snapshot of the department (people -> teams -> repos -> workstreams ->
  systems) from every source that says who owns what, list the conflicts between sources with who
  to ask, the units nobody owns, and roster drift against the HR roster. Other skills
  (org-design, knowledge-map, incident routing) read the snapshot instead of re-deriving ownership.
  Activate on "world model", "/world-model", "who owns what", "ownership snapshot", "ownership
  conflicts", "who owns <repo>", "roster drift", "names don't say what they own". Produces a
  report and a JSON snapshot in the configured output_dir.
---

# world-model

One picture of who owns what, built from every ownership claim, with each
disagreement listed as a question for a named person. Report to
`<output_dir>/world-model-<date>.md`, snapshot to `<output_dir>/world-model-<date>.json`.

## Does / does not

**Does:** gather every claim (CODEOWNERS, repo pages, the data-flow diagram, the
team-topology config, the code host's repo list, the knowledge map, the service
map), set an owner only where every claim agrees, list each conflict with its
sources and who to ask, list units no source gives an owner, and compare the people
in the claims with the HR roster.

**Does not:** decide an owner, edit CODEOWNERS or any page, or change the roster.
An owner is recorded only when Marc writes an answer into the snapshot (see `answer`).

## Modes & definition of done

### `build` (default)
- [ ] Snapshot written with `python scripts/world-model.py --write` to `<output_dir>/world-model-<date>.json`, never anywhere in the repo outside `output_dir`, and `python scripts/check-snapshot.py <that file>` passes.
- [ ] The snapshot holds person **ids** only; no display name from `people.names` appears in it.
- [ ] Report opens with `templates/_header.md` (tier: private, because it reads private keys) and follows `templates/world-model.md`.
- [ ] Conflicts table: every conflict the script lists (units, then workstreams from `workstream_conflicts`), each with the question, what each source says (with its source ref and date), and who to ask.
- [ ] Unowned units: every unit (or `workstream:<id>`) no source gives an owner, with the sources that mention it and the teams that consume it.
- [ ] Roster drift: people in the claims who are not on the roster, people on the roster no claim places, and team mismatches.
- [ ] Repo claims the code host doesn't list (archived or deleted repos still claimed).
- [ ] Answers so far: every unit with a recorded answer.
- [ ] Figures table; `python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>` pass.

### `answer <unit> <team> <source>`
- [ ] Shows Marc the exact `answer` block to add to that unit in the latest snapshot (`{"owner_team", "source", "date"}`), and the command to re-run `build`. Helm does not edit the snapshot itself; the next `build` carries the answer forward, sets the owner and drops the conflict.

## Data it reads

- `org.ownership-claims` — every ownership claim: unit, kind, owner team (or none), source ref, date
- `org` — the teams, their type and lead (who to ask)
- `career.engineers` — the HR roster stand-in, with the leads in `org`, for roster drift
- `repos.settings` — the repos the code host lists; a repo with a single team is a claim
- `knowledge.ownership` — the squad each critical system sits with (a claim)
- `architecture.service-map` — each service's owning squad (a claim) and its consumers
- `people.names` — only to check every id has a name; names never enter the snapshot or the report

## Phases

### 0 — Mode
Parse `$ARGUMENTS`: `build` (default) or `answer <unit> <team> <source>`.

### 1 — Build the snapshot
Run `python scripts/world-model.py --write`. It reads every key above through the
loader, applies the rule (owner set only when every claim agrees, or an answer is
recorded; otherwise null and listed in `conflicts`), carries forward answers from
the latest earlier snapshot in `<output_dir>`, and writes the file. Then run
`python scripts/check-snapshot.py <output_dir>/world-model-<date>.json`; if it
fails, stop and report the errors — other skills must not read a bad snapshot.

### 2 — Read the results
Run `python scripts/world-model.py` (tables) or `--json`. Take every count and list
from it, never from your own reading of the claims: conflicts, unowned units, roster
drift, stale repo claims, answers. A count that reads "no data for <key>" goes in the
report as that (a missing roster or code-host list is not drift or a gone repo). For each conflict, add one line of context on why
it matters (e.g., in the mock data, the payments-api conflict sits on the checkout
critical path); keep the script's "ask".

### 3 — Who to ask
The script names the leads of the teams in each conflict and the newest claim.
Keep that; if a conflict touches a person on leave or a lead still ramping, say so
in the question's context. For an unowned unit the director assigns an owner; name
the consuming teams as candidates.

### 4 — Write
Fill `templates/world-model.md` under the header. Figures: one row per count, each
with a `python scripts/world-model.py --fact <id>` Check. Save to
`<output_dir>/world-model-<date>.md`. End with the one conflict to settle first and
who settles it.

## House rules

- **No owner by majority.** Two sources against one is still a conflict; only an answer settles it.
- **Every conflict names who to ask.** A conflict with no one to ask is just a complaint.
- **Ids, not names.** The snapshot and the report use person ids; the name map is read only to check coverage.
- **Plain-language aliases.** Each team carries an `alias` (what it does in plain words) next to its code name, so a reader can tell what a team owns without renaming anything.
- **The snapshot is the interface.** Other skills read `<output_dir>/world-model-*.json`; if its shape changes, `check-snapshot.py` changes first.
