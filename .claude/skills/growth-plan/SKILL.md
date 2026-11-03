---
name: growth-plan
argument-hint: "[lead-id | engineer-id | all-leads | all]"
description: >
  Build a professional development plan for a team lead or an engineer: their assessment against the
  relevant competency ladder, the one or two dimensions that stand between them and their target
  level, quarter-by-quarter milestones, a stretch assignment paired with dropped BAU, promotion
  readiness, and Marc's commitments. Nests the near-term coaching thread inside the longer arc.
  Reads the lead and engineer ladders, the level assessments, and the profiles directly. Activate
  on "growth plan", "/growth-plan", "development plan for <person>", "promotion case for <person>",
  "is <person> ready for the next level", "IDP". Produces a report in .untracked/.
---

# growth-plan

The quarter-to-year development arc for a lead or an engineer, against a shared
ladder, ending in a promotion readiness call. Saved to
`.untracked/growth-plan-<person>-<date>.md`.

## Does / does not

**Does:** read the right ladder and the person's current assessment, name the gap
to target, lay out milestones and a stretch, state readiness, define Marc's part.

**Does not:** decide the promotion (that is calibration with the VP) or write the
full performance review.

## Person type

- A **lead id** (e.g. `tomas-guerrero`) → assess against `career/lead-ladder.md` and `career/lead-levels.json`.
- An **engineer id** (e.g. `bella-cruz`) → assess against `career/engineer-ladder.md` and `career/engineers.json`; for engineers, the "Marc's commitments" section is mostly "what the squad lead does", with Marc sponsoring at calibration.
  `engineers.json` has **no per-dimension scores** and engineers have no profile file. Do not invent scores: read each of the four ladder dimensions from the evidence (level, `growth_focus`, `promotion_readiness`, systems owned in `ownership.json`, squad metrics) and label it "Helm's read (emerging / solid)", not a calibrated score. Flight risk comes from `engineers.json` and `retention-signals.json`.
- `all-leads` → the four leads. `all` → leads + every engineer flagged `ready now` or a flight risk.

## Definition of done

- [ ] The assessment against the matching ladder: for a lead, the five scores from `lead-levels.json`; for an engineer, a one-line evidence read per engineer-ladder dimension (no numeric scores — none are on file).
- [ ] Current level, target level, promotion readiness (ready now / 1–2 quarters / not yet) stated up front.
- [ ] The gap to target named as one or two specific dimensions, with what "solid" looks like on each — observable, not abstract.
- [ ] Milestones table: 1–4 quarters out, each milestone tied to the dimension it moves and an observable done-signal.
- [ ] A stretch assignment, paired with named dropped BAU.
- [ ] The active coaching thread nested as the near-term step (lead: from the profile; engineer: from `growth_focus`).
- [ ] Marc's commitments listed.
- [ ] Report written to `.untracked/growth-plan-<person>-<date>.md` using `templates/growth-plan.md` (one per person if a group).

## Data it reads

- `mock-data/career/lead-ladder.md` / `career/engineer-ladder.md` — the levels and dimensions
- `mock-data/career/lead-levels.json` / `career/engineers.json` — current assessment, target, readiness, flight risk
- `mock-data/leads/<lead-id>.md` — for leads: strengths, growth areas, active coaching thread, squad context
- `mock-data/career/retention-signals.json` — retention context on the person
- `mock-data/knowledge/ownership.json` — systems the person owns (relevant to scope and to bus-factor-aware stretch choices)
- `mock-data/initiatives/*.json`, `mock-data/planning/roadmap-candidates.json`, `mock-data/metrics/*` — evidence behind a dimension score and candidate stretch assignments

## Phases

### 0 — Who, and which ladder
Parse `$ARGUMENTS`. Resolve to a lead or an engineer (see "Person type") and pick
the matching ladder. A group argument → one report each. No argument → list the
four leads and the promotion-ready engineers with their current → target level.

### 1 — Assessment
For a lead, pull the dimension scores from `lead-levels.json`. For an engineer,
write Helm's read of each dimension from the evidence — never a made-up number.
For each dimension, one line: what the score means at this level per the ladder, and the evidence (a
metric, an initiative outcome, an ADR they drove, a system they own, a person they
grew). State current level, target, readiness. Check the readiness on file
against the ladder's own rule (ready now / 1–2 quarters / not yet, by dimensions
short of the target); if they disagree, say so rather than silently picking one.
For an engineer rated "ready now", say which target-level dimensions the
fixtures actually evidence — the packet has to fill the rest.

### 2 — Gap to target
The one or two dimensions below the target level. For each, describe "solid" in
observable terms for this person — "runs a consistent weekly 1:1 with a written
growth plan per report, and has delegated the payment-intents design fully to
Devi" not "improve people development".

### 3 — Milestones
A table, 1–4 quarters out. Each milestone is a specific owned piece of work or a
sustained behaviour, mapped to the dimension it moves, with a signal Marc can see
without asking.

### 4 — Stretch assignment
The single piece of scope that most moves the gap dimension. Pull candidates from
the initiatives and department systems (GA cutover ownership, on-call health,
hiring loop, quality process). Pair it with dropped BAU — name what comes off.

### 5 — Coaching thread
Restate the active thread from the lead profile (for an engineer, their
`growth_focus`) as the near-term (this fortnight) step,
so the plan connects to the 1:1 kit.

### 6 — Marc's commitments
What Marc does: create the forum, hand over the system, sponsor the case at
calibration, remove a blocker, model the behaviour. A plan that is all on the lead
usually fails.

### 7 — Write the report
Fill `templates/growth-plan.md` and save to `.untracked/growth-plan-<person>-<date>.md`. End with the readiness call and
the single most important thing to happen this quarter.

## House rules

- Assess against the ladder, not against the other leads.
- Every milestone has an observable done-signal. "Get better at X" is not a milestone.
- A stretch without dropped BAU is just more work — always name what comes off.
- If retention risk is medium or high (leads: `lead-levels.json`; engineers: `engineers.json` and `retention-signals.json`), say so and make the plan address it.
