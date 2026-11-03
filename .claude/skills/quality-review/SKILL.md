---
name: quality-review
argument-hint: "[squad|all] [sprint-range]"
description: >
  Audit quality engineering across the squads: quality-signal trends (escaped defects, flaky tests,
  mutation score, build health), a shift-left scorecard of how much quality work happens before code
  is written, release-governance adherence, and a root-stage analysis of where escaped defects
  should have been caught — ending in ranked quality interventions with named owners. Reads the
  quality, standards, and DORA fixtures directly. Activate on "quality review", "/quality-review",
  "quality engineering audit", "shift-left check", "why is our change failure rate up", "escaped
  defects", "test health". Produces a report in .untracked/.
---

# quality-review

Whether the department is building quality in or inspecting it afterwards, and the
two or three changes that would shift that. Saved to
`.untracked/quality-review-<date>.md`.

## Does / does not

**Does:** read the quality signals and shift-left practice, compute trends, trace
escaped defects to the stage that should have caught them, rank fixes.

**Does not:** change CI config, add test gates, or reorganise a squad. It tells
Marc and the leads where the quality process is leaking.

## Definition of done

- [ ] Quality-signals table per squad, current sprint + trend vs S15: escaped defects, flaky rate, mutation score (or "not measured"), suite runtime, broken-main builds, reopened bugs.
- [ ] Shift-left scorecard: the six pre-code checks per squad (yes/partial/no), regressions flagged, tied to that squad's escaped-defect and CFR numbers.
- [ ] Release-governance line: adherence % and unreviewed-merge count per squad (from `standards.json`).
- [ ] Escaped-defect root-stage analysis for the current sprint: where the defects should have been caught, and what that says about the process.
- [ ] Top 3 quality interventions, each with squad, named owner, expected effect, tradeoff.
- [ ] Report written to `.untracked/quality-review-<date>.md`.

## Data it reads

- `mock-data/quality/quality-signals.json` — escaped defects, flaky, mutation, build health, root-stage
- `mock-data/quality/shift-left.json` — the pre-code practice scorecard
- `mock-data/metrics/standards.json` — coverage, review turnaround, governance, unreviewed merges
- `mock-data/metrics/dora.json` — CFR and MTTR, to connect quality practice to reliability outcome
- `mock-data/incidents/*` — incidents that trace back to a quality gap

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. Default: all squads, S15–S18. A squad name narrows every
section.

### 1 — Quality signals
Per squad, current-sprint value + trend arrow vs S15. Flag: escaped defects rising
3+ sprints, flaky rate above 5%, mutation score falling, broken-main builds above
3/sprint. For a squad that does not measure mutation score, say so — an unmeasured
gap is a finding.

### 2 — Shift-left scorecard
The six checks per squad as a yes/partial/no grid. Flag any `trend: regressed`.
For each squad, state in one line how its shift-left posture explains its escaped
-defect and CFR numbers. Ledger is the worked example: practice regressed after a
QA departure → escaped defects and CFR climbed.

### 3 — Release governance
Adherence % and unreviewed-merge count per squad from `standards.json`. Flag
anything below 90% adherence or above 0 unreviewed merges.

### 4 — Root-stage analysis
For the current sprint's escaped defects, use `escaped_defect_root_stage`: how
many should have been caught at requirements / design review / unit test /
integration / manual QA. A cluster at "requirements" is a shift-left problem; a
cluster at "unit test" is a coverage problem. Name the dominant leak per squad.

### 5 — Ranked interventions
Top 3, ranked by (reliability impact × speed to land) ÷ cost:

| # | Intervention | Squad | Owner | Expected effect | Tradeoff |
|---|---|---|---|---|---|

Be concrete: "backfill Ledger's embedded QA role and reinstate the merge coverage
gate — arrests the CFR climb — costs a hire and ~5% slower merges" not "improve
Ledger quality".

### 6 — Write the report
Save to `.untracked/quality-review-<date>.md`. End with the single biggest quality
leak and the one fix to start this week.

## House rules

- Connect practice to outcome. A shift-left "no" is only interesting next to the escaped-defect number it produced.
- "Not measured" is a finding, not a blank — especially mutation score and mobile release gates.
- Platform's strong practice has a cost (52-min suite → batching). Name tradeoffs both ways; the goal is not maximum gates everywhere.
