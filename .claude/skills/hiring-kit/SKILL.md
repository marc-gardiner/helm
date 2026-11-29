---
name: hiring-kit
argument-hint: "rubric <req-id> | onboarding <name> <req-id> | pipeline | plan"
description: >
  Hiring support across four modes. rubric <req-id> = a role-specific interview rubric and loop from
  the engineer ladder. onboarding <name> <req-id> = a 90-day onboarding plan. pipeline = funnel
  health review (conversion, time-to-fill, interviewer load, bottlenecks). plan = translate the
  headcount ask into a phased hiring plan against roadmap demand. Reads the hiring, ladder,
  capacity, and roadmap sources directly. Activate on "hiring kit", "/hiring-kit", "interview
  rubric for <role>", "onboarding plan for <name>", "pipeline health", "headcount plan", "how's
  hiring going". Produces a report in the configured output_dir.
---

# hiring-kit

Rubrics, onboarding plans, pipeline health, and the headcount plan. Output to
`<output_dir>`.

## Modes & definition of done

### `rubric <req-id>`
- [ ] First-6-months outcomes for the role (concrete, not a JD).
- [ ] Competency-to-signal table from `career.engineer-ladder` at the req's level, each mapped to an interview stage and a weight.
- [ ] The loop: stages, focus, interviewer type, duration.
- [ ] Scoring rules (written feedback before debrief, no averaging) and role-specific red flags.
- [ ] → `<output_dir>/rubric-<req-id>-<date>.md` using `templates/hiring-rubric.md`.

### `onboarding <name> <req-id>`
- [ ] A 90-day plan from `templates/onboarding-plan.md`, tailored with the role-specific ramp (e.g., in the mock data, a QA hire owns the coverage-gate reinstatement by day 30).
- [ ] → `<output_dir>/onboarding-<name>-<date>.md`.

### `pipeline`
- [ ] Per open req: stage counts, days open vs target, conversion vs benchmark.
- [ ] Funnel bottleneck analysis (which stage is losing candidates, or starving).
- [ ] Interviewer-load check: distribution, over-loaded people, squads with too few trained interviewers.
- [ ] Actions: what to fix, who owns it.
- [ ] → `<output_dir>/pipeline-health-<date>.md`.

### `plan`
- [ ] The headcount ask (in the mock data, the FY27 ask) broken into: backfills, roadmap-demand hires, by squad and level.
- [ ] Sequenced against realistic time-to-fill + ramp, showing when each hire actually adds capacity.
- [ ] Cross-referenced to `capacity-plan` — which roadmap commitments the plan makes possible.
- [ ] → `<output_dir>/headcount-plan-<date>.md`.

## Data it reads

- `hiring.pipeline` — open reqs, funnel benchmarks, interviewer pool, headcount ask
- `career.engineer-ladder` — the bar per level, for rubrics
- `career.engineers` — current roster, level distribution, ramp status
- `planning.capacity` + `planning.roadmap-candidates` — demand the plan serves
- `career.retention-signals` — where a backfill is really a retention save

## Phases

0. **Mode** — parse `$ARGUMENTS`. No argument → `pipeline` (the only mode that
   needs no further input). `rubric` without a req id → ask which req, listing
   the open ones from `hiring.pipeline`.
1. **Do the mode** per the checklist above.
2. **Write** — put the `Config:` line under the title, then save to the mode's path. End with the single most urgent hiring action.

## House rules

- Rubrics assess against the ladder bar for the level, not against "smart".
- A req open past 1.5x the target time-to-fill is a finding — name the bottleneck.
- The headcount plan shows when capacity actually arrives (fill + ramp), never the req count as if it were instant.
- If a backfill is on the retention watch list, say the hire is also a risk mitigation.
