---
name: growth-plan
argument-hint: "[lead-id | engineer-id | all-leads | all] [--goal \"<goal>\" [--months 6-9]]"
description: >
  Build a professional development plan for a team lead or an engineer: their assessment against the
  relevant competency ladder, the one or two dimensions that stand between them and their target
  level, quarter-by-quarter milestones, a stretch assignment paired with dropped BAU, promotion
  readiness, and Marc's commitments. Nests the near-term coaching thread inside the longer arc.
  Reads the lead and engineer ladder, level-assessment, and profile sources directly. Activate
  on "growth plan", "/growth-plan", "development plan for <person>", "promotion case for <person>",
  "is <person> ready for the next level", "IDP", "goal with milestones", "HR goal for <person>".
  With --goal it also writes one development goal in the HR system's goal shape: dated milestones,
  each mapped to a competency of the career framework. Produces a report in the configured
  output_dir.
---

# growth-plan

The quarter-to-year development arc for a lead or an engineer, against a shared
ladder, ending in a promotion readiness call. Saved to
`<output_dir>/growth-plan-<person>-<date>.md`.

## Does / does not

**Does:** read the right ladder and the person's current assessment, name the gap
to target, lay out milestones and a stretch, state readiness, define Marc's part.

**Does not:** decide the promotion (that is calibration with the VP) or write the
full performance review.

## The ladder is the department's career framework

`career.lead-ladder` and `career.engineer-ladder` are the career framework. In
the example config they point at the mock ladders; a local config points them
at the department's own career progression framework. Competency names are the
`###` headings under the ladder's `## Dimensions` section, exactly as written
there; a goal's milestones use those names and no others.

## Person type

- A **lead id** (e.g., in the mock data, `tomas-guerrero`) → assess against `career.lead-ladder` and `career.lead-levels`.
- An **engineer id** (e.g., in the mock data, `bella-cruz`) → assess against `career.engineer-ladder` and `career.engineers`; for engineers, the "Marc's commitments" section is mostly "what the squad lead does", with Marc sponsoring at calibration.
  `career.engineers` has **no per-dimension scores** and engineers have no profile file. Do not invent scores: read each of the four ladder dimensions from the evidence (level, `growth_focus`, `promotion_readiness`, systems owned in `knowledge.ownership`, squad metrics) and label it "Helm's read (emerging / solid)", not a calibrated score. Flight risk comes from `career.engineers` and `career.retention-signals`.
- `all-leads` → every lead. `all` → leads + every engineer flagged `ready now` or a flight risk.

## Definition of done

- [ ] The assessment against the matching ladder: for a lead, the five scores from `career.lead-levels`; for an engineer, a one-line evidence read per engineer-ladder dimension (no numeric scores — none are on file).
- [ ] Current level, target level, promotion readiness (ready now / 1–2 quarters / not yet) stated up front.
- [ ] The gap to target named as one or two specific dimensions, with what "solid" looks like on each — observable, not abstract.
- [ ] Milestones table: 1–4 quarters out, each milestone tied to the dimension it moves and an observable done-signal.
- [ ] A stretch assignment, paired with named dropped BAU.
- [ ] The active coaching thread nested as the near-term step (lead: from the profile; engineer: from `growth_focus`).
- [ ] Marc's commitments listed.
- [ ] With `--goal`: a **Goal** section in the HR system's goal shape (`templates/growth-plan.md`): title, description, ladder, start and due dates (default 6–9 months out from today; `--months` sets it), measure of success, and a milestones table **Due | Milestone | Competency | Done signal** — at least two milestones, dated in order inside the goal, each mapped to one framework competency and with an observable done signal. `python scripts/goal-check.py <report>` passes.
- [ ] Opens with the header from `templates/_header.md` (Tier is private: `career.lead-levels`, `career.engineers` and `leads.profiles` are private). Scores and other figures quoted from a source are in the Figures table (Check: `python scripts/load-source.py <key> --get <path>`); `claims-check.py` and `drift-check.py` pass.
- [ ] Report written to `<output_dir>/growth-plan-<person>-<date>.md` using `templates/growth-plan.md` (one per person if a group).

## Data it reads

- `career.lead-ladder` / `career.engineer-ladder` — the levels and dimensions
- `career.lead-levels` / `career.engineers` — current assessment, target, readiness, flight risk
- `leads.profiles` — for leads: strengths, growth areas, active coaching thread, squad context
- `career.retention-signals` — retention context on the person
- `knowledge.ownership` — systems the person owns (relevant to scope and to bus-factor-aware stretch choices)
- `initiatives`, `planning.roadmap-candidates`, `metrics.*` — evidence behind a dimension score and candidate stretch assignments

## Phases

### 0 — Who, and which ladder
Parse `$ARGUMENTS`. Resolve to a lead or an engineer (see "Person type") and pick
the matching ladder. A group argument → one report each. No argument → list the
leads and the promotion-ready engineers with their current → target level.

### 1 — Assessment
For a lead, pull the dimension scores from `career.lead-levels`. For an engineer,
write Helm's read of each dimension from the evidence — never a made-up number.
For each dimension, one line: what the score means at this level per the ladder, and the evidence (a
metric, an initiative outcome, an ADR they drove, a system they own, a person they
grew). State current level, target, readiness. Check the readiness on file
against the ladder's own rule: a dimension is short when it scores 1 against the
target level; ready now = all five solid; not yet = more than two short, or the
current level not yet consistently solid (`current_level_solid` false); otherwise
1–2 quarters. Say which clause gives the label. A label marked with a
`readiness_override` is a deliberate call: report it as an override, with the
label the rule gives and the reason on file. If an unmarked label disagrees with
the rule, say so rather than silently picking one.
For an engineer rated "ready now", say which target-level dimensions the
sources actually evidence — the packet has to fill the rest.

### 2 — Gap to target
The one or two dimensions below the target level. For each, describe "solid" in
observable terms for this person — (e.g., in the mock data, "runs a consistent weekly 1:1 with a written
growth plan per report, and has delegated the payment-intents design fully to
Devi") not "improve people development".

### 3 — Milestones
A table, 1–4 quarters out. Each milestone is a specific owned piece of work or a
sustained behaviour, mapped to the dimension it moves, with a signal Marc can see
without asking.

### 4 — Stretch assignment
The single piece of scope that most moves the gap dimension. Pull candidates from
the initiatives and department systems (e.g., in the mock data, GA cutover ownership, on-call health,
hiring loop, quality process). Pair it with dropped BAU — name what comes off.

### 5 — Coaching thread
Restate the active thread from the lead profile (for an engineer, their
`growth_focus`) as the near-term (this fortnight) step,
so the plan connects to the 1:1 kit.

### 6 — Marc's commitments
What Marc does: create the forum, hand over the system, sponsor the case at
calibration, remove a blocker, model the behaviour. A plan that is all on the lead
usually fails.

### 6b — Goal (with `--goal`)
Turn the gap and the stretch into one goal the person can enter in the HR
system. Title it as an outcome ("Builds and runs Platform's 12-month technology
roadmap"), not an activity. Start is today (the config's `today`); due is 6–9
months out, or `--months`. Then 3–5 milestones: each a dated, owned piece of
work, mapped to the single ladder competency it most moves (the exact heading
name), with a done signal Marc can see without asking. Spread them so the gap
dimensions from phase 2 each get at least one. Run
`python scripts/goal-check.py <report>` on the written report and fix every
problem it lists.

### 7 — Write the report
Open with the header from `templates/_header.md` (Config, As of, Tier, Sources,
Summary), then fill `templates/growth-plan.md` and save to `<output_dir>/growth-plan-<person>-<date>.md`. End with the readiness call and
the single most important thing to happen this quarter.

## House rules

- Assess against the ladder, not against the other leads.
- Every milestone has an observable done-signal. "Get better at X" is not a milestone.
- A stretch without dropped BAU is just more work — always name what comes off.
- A goal milestone maps to one framework competency, by its exact name. A milestone with no competency, or a made-up one, is rewritten.
- If retention risk is medium or high (leads: `career.lead-levels`; engineers: `career.engineers` and `career.retention-signals`), say so and make the plan address it.
