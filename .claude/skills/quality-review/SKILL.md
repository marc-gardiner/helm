---
name: quality-review
argument-hint: "[squad|all] [sprint-range] | baseline"
description: >
  Audit quality engineering across the squads: quality-signal trends (escaped defects, flaky tests,
  mutation score, build health), a shift-left scorecard of how much quality work happens before code
  is written, release-governance adherence, and a root-stage analysis of where escaped defects
  should have been caught — ending in ranked quality interventions with named owners. Reads the
  quality, standards, and DORA sources directly. Activate on "quality review", "/quality-review",
  "quality engineering audit", "shift-left check", "why is our change failure rate up", "escaped
  defects", "test health", "Sonar baseline", "quality KR baseline", "mutation testing status".
  `baseline` = the per-repo Sonar baseline for a quality key result plus mutation-testing status
  per team. Produces a report in the configured output_dir.
---

# quality-review

Whether the department is building quality in or inspecting it afterwards, and the
two or three changes that would shift that. Saved to
`<output_dir>/quality-review-<date>.md`.

## Does / does not

**Does:** read the quality signals and shift-left practice, compute trends, trace
escaped defects to the stage that should have caught them, rank fixes.

**Does not:** change CI config, add test gates, or reorganise a squad. It tells
Marc and the leads where the quality process is leaking.

## Definition of done

- [ ] Quality-signals table per squad, current sprint + trend vs the first sprint in range (S15 in the mock data): escaped defects, flaky rate, mutation score (or "not measured"), suite runtime, broken-main builds, reopened bugs.
- [ ] Shift-left scorecard: the six pre-code checks per squad (yes/partial/no), regressions flagged, tied to that squad's escaped-defect and CFR numbers.
- [ ] Release-governance line: adherence % and unreviewed-merge count per squad (from `metrics.standards`).
- [ ] Escaped-defect root-stage analysis for the current sprint: where the defects should have been caught, and what that says about the process.
- [ ] Sonar baseline per repo (from `python scripts/sonar-baseline.py`): coverage, new-code coverage, the new-code bar the gate enforces (or "no real bar" when its condition can't fail), meets / below, blocker + critical issues, scanner version.
- [ ] Mutation-testing status per team: projects measured of total ("2 of 3", "not measured") and the mean score of the measured ones; "not measured" is a finding.
- [ ] Top 3 quality interventions, each with squad, named owner, expected effect, tradeoff.
- [ ] Report opens with `templates/_header.md` and ends with a Figures table; every Sonar number has a `python scripts/sonar-baseline.py --fact <id>` Check, and `claims-check.py` and `drift-check.py` pass.
- [ ] Report written to `<output_dir>/quality-review-<date>.md`.

### `baseline` mode
- [ ] Only the Sonar baseline and the mutation-testing status, framed as the starting point of a quality key result: the department line (projects, mean coverage, how many meet their new-code bar, how many have no real bar), the per-repo table, the per-team mutation table.
- [ ] Every figure from `scripts/sonar-baseline.py`, with its `--fact` Check, so a later run (or `okr-review`) compares against the same fact ids.
- [ ] Report written to `<output_dir>/quality-baseline-<date>.md`.

## Data it reads

- `quality.quality-signals` — escaped defects, flaky, mutation, build health, root-stage
- `quality.shift-left` — the pre-code practice scorecard
- `metrics.standards` — coverage, review turnaround, governance, unreviewed merges
- `metrics.dora` — CFR and MTTR, to connect quality practice to reliability outcome
- `incidents.postmortems` + `incidents.oncall-rota` — incidents that trace back to a quality gap
- `quality.sonar` — per-repo gate, conditions, coverage, issues, scanner version, mutation score

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. Default: all squads, every sprint in the source (S15–S18 in the mock data). A squad name narrows every
section. `baseline` runs only phases 1b and 6.

### 1 — Quality signals
Per squad, current-sprint value + trend arrow vs the first sprint in range. Flag: escaped defects rising
3+ sprints, flaky rate above 5%, mutation score falling, broken-main builds above
3/sprint. For a squad that does not measure mutation score, say so — an unmeasured
gap is a finding.

### 1b — Sonar baseline and mutation testing
Run `python scripts/sonar-baseline.py` (`--json` for everything). Copy its numbers;
do not recompute them. Per repo: coverage, new-code coverage against the bar the
gate enforces, blocker + critical issues, scanner version. A gate whose coverage
condition can't fail (e.g., in the mock data, a `new_coverage lt 0` condition) has
"no real bar": the repo is not "meeting" anything, say so. Per team: mutation
testing measured on how many of its projects, and the mean score. Cross-check the
measured scores against `mutation_score_pct` in `quality.quality-signals` for the
latest sprint; a mismatch is a data finding. If `quality.sonar` has no data, write
"no data for quality.sonar" and skip this section.

### 2 — Shift-left scorecard
The six checks per squad as a yes/partial/no grid. Flag any `trend: regressed`.
For each squad, state in one line how its shift-left posture explains its escaped
-defect and CFR numbers. In the mock data, Ledger is the worked example: practice regressed after a
QA departure → escaped defects and CFR climbed.

### 3 — Release governance
Adherence % and unreviewed-merge count per squad from `metrics.standards`. Flag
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

Be concrete (e.g., in the mock data): "backfill Ledger's embedded QA role and reinstate the merge coverage
gate — arrests the CFR climb — costs a hire and ~5% slower merges" not "improve
Ledger quality".

### 6 — Write the report
Open with `templates/_header.md` (Config, As of, Tier, Sources, Summary). End with
the Figures table: one row per Sonar figure stated, fact ids as the script names
them (`sonar.<repo>.new-coverage`, `mutation.<team>.status`, ...), each with its
`python scripts/sonar-baseline.py --fact <id>` Check. Save to
`<output_dir>/quality-review-<date>.md` (or `quality-baseline-<date>.md` in
`baseline` mode). End with the single biggest quality leak and the one fix to start
this week.

## House rules

- Connect practice to outcome. A shift-left "no" is only interesting next to the escaped-defect number it produced.
- "Not measured" is a finding, not a blank — especially mutation score (and, in the mock data, mobile release gates).
- In the mock data, Platform's strong practice has a cost (52-min suite → batching). Name tradeoffs both ways; the goal is not maximum gates everywhere.
- A baseline is only useful if the next run measures the same thing. Keep the fact ids stable and the bar the gate's own, not a number picked for the report.
