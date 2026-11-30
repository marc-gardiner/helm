---
name: project-charter
argument-hint: "<initiative> [update]"
description: >
  Charter cross-team work: purpose and success measure, scope in and out, teams and RACI,
  milestones each with an owner, a date and an exit test, dependencies, a risk register by people /
  process / technology change (risk-scan's reasoning, leads version), the principles gate from
  architecture-decision, and a status section filled in at each update. Written without personal
  names so it can go to the leads. Reads the initiative, org, OKR, principles, decision, risk,
  ownership, release and ticket sources directly. Activate on "project charter", "/project-charter",
  "charter <initiative>", "RACI for <initiative>", "set up the cross-team project", "status report
  for <initiative>". Produces a charter in the configured output_dir.
---

# project-charter

One page that says what a cross-team project is for, who owns each piece, and what
could sink it. Saved to `<output_dir>/charter-<initiative>-<date>.md`.

## Does / does not

**Does:** draft the charter from the initiative's own data, assign an owner role to
every milestone, run the principles gate, build the risk register with risk-scan's
reasoning, and fill the status section on `update`.

**Does not:** create a project, a board, tickets or a page anywhere, or commit any team
to a date it has not given. Unknown owners and dates are written as gaps for Marc to
settle, and the charter fails its own check until they are filled.

## Definition of done

- [ ] Header from `templates/_header.md` and the Summary block.
- [ ] Purpose and success measure tied to a key result in `okrs` (in the mock data, Unified Checkout serves O1).
- [ ] Scope in and out.
- [ ] Teams and RACI: one Accountable per row; roles and teams only, no personal names.
- [ ] Milestones: every milestone of the initiative, each with an **owner**, a date and an exit test. A milestone the initiative assigns to "all" is owned by the initiative's accountable role.
- [ ] Dependencies, from the initiative's critical path and milestone blockers.
- [ ] Risks by people / process / technology, scored like `risk-scan` (L, I, exposure, leading indicator, act-by date), with no personal names.
- [ ] Principles check: every principle the plan breaks, named, and an answer to each initiative test; `python scripts/principles-gate.py <charter>` passes.
- [ ] `python scripts/charter-check.py <charter> --initiative <id>` passes (principles gate + an owner for every milestone + every milestone listed).
- [ ] Figures table; `python scripts/claims-check.py` and `python scripts/drift-check.py` pass; `python scripts/share-check.py <charter> --share leads` passes.
- [ ] `update`: a new Status row (date, overall, milestones moved, risks changed, decisions needed), earlier rows kept.
- [ ] Charter → `<output_dir>/charter-<initiative>-<date>.md`, from `templates/project-charter.md`.

## Data it reads

- `initiatives` — purpose, owner and sponsor roles, milestones with squads and dates, critical path, launch commitment, asks
- `org` — squads, their type and the dependency edges between them, for the RACI
- `okrs` — the key result the project moves (initiative test T1)
- `principles` — the principles and initiative tests the charter is gated on
- `decisions` — decision records and notices of intent that touch the project's scope
- `risks.register` — the risks already tracked against the initiative
- `knowledge.ownership` — bus-factor-1 systems on the critical path (people risk; counts and systems only)
- `release.checklists` + `work.tickets` — release gaps and ticket status on the milestones' releases (process risk)

## Phases

### 0 — Scope
Parse `$ARGUMENTS`: an initiative id (required), and `update` to add a status row to
an existing charter in `<output_dir>`.

### 1 — Purpose, scope, RACI
From `initiatives`: the one-line purpose and business case, the linked objective and
its key results from `okrs`. Scope in = the milestones; scope out = what the
initiative's asks and blockers push elsewhere. RACI from the milestone squads and the
`org` dependency edges. The initiative's `owner` is the Accountable **role**
(e.g., "Director of Engineering"), never the person's name.

### 2 — Milestones and dependencies
One row per milestone with its owner role, current due date and an exit test (what
has to be true to call it done, e.g., "contract tests pass in staging"). Get the
milestone count, squad count, launch date and slips from
`python scripts/charter-check.py --initiative <id> --fact charter.<id>.<fact>`.

### 3 — Risks
Run `risk-scan`'s reasoning, leads version, scoped to the initiative: re-score its
`risks.register` entries, then walk the patterns (single-threaded critical path, key
system at bus factor 1, release process gaps, decision latency). Sort each risk under
people, process or technology. Figures from `python scripts/risk-signals.py` and
`python scripts/release-readiness.py`. Never copy a name from a source's free text.

### 4 — Principles gate
Fill the Principles check from `principles` (the architecture-decision gate): for
each principle the plan touches, does the plan uphold or break it? A plan that
builds on a capability a stream team owns, or on a bus-factor-1 system, breaks that
principle today; say so and what it would take to stop. Answer T1 with a key result
and a number; T2 with what the project stops or defers. Run
`python scripts/principles-gate.py <charter>`.

### 5 — Write and check
Fill `templates/project-charter.md` with a Figures table, then run
`python scripts/charter-check.py <charter> --initiative <id>`,
`python scripts/claims-check.py <charter>`, `python scripts/drift-check.py <charter>` and
`python scripts/share-check.py <charter> --share leads`. Fix what they report. Save to
`<output_dir>/charter-<initiative>-<date>.md`.

## House rules

- Every milestone has one owner. "All" is not an owner; neither is a team with no named role. The owner is one role named in `org` (a reporting-line role or "<squad> lead"); `charter-check` fails "all", a bare team, a gap or TBD, and a person's name.
- Exit tests are checks, not activities. "Integration done" is an activity; "contract tests pass in staging" is a test.
- Weigh the change on people and process, not just technology: who has to learn something, which meeting or step changes.
- The charter names the principles it breaks. Hiding a break to pass the gate defeats the gate.
- Written for the leads: roles and teams, never personal names. If a fact needs a name, it belongs in Marc's private notes, not the charter.
