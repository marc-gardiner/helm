---
name: hiring-kit
argument-hint: "rubric <req-id> | onboarding <name> <req-id> | pipeline | plan | case <req-id>"
description: >
  Hiring support across four modes. rubric <req-id> = a role-specific interview rubric and loop from
  the engineer ladder. onboarding <name> <req-id> = a 90-day onboarding plan. pipeline = funnel
  health review (conversion, time-to-fill, interviewer load, bottlenecks). plan = translate the
  headcount ask into a phased hiring plan against roadmap demand. case <req-id> = a requisition
  business case (why this role, what it fixes, cost of not hiring) where every claim cites a
  capacity-in-hours or escalation-load figure. Reads the hiring, ladder,
  capacity, and roadmap sources directly. Activate on "hiring kit", "/hiring-kit", "interview
  rubric for <role>", "onboarding plan for <name>", "pipeline health", "headcount plan", "how's
  hiring going", "business case for <req>", "justify this req", "requisition case". Produces a
  report in the configured output_dir.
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

### `case <req-id>`
- [ ] **Why this role**: the team's shortfall over the window (headroom, FTE gap) and its standing capacity and escalation load — each claim a figure from `scripts/capacity-hours.py`.
- [ ] **What it fixes**: what one more engineer on that team does to its headroom (the scenario that adds one, or a `--move` that does), and which stopgap it ends (who lends today, and what that costs them).
- [ ] **Cost of not hiring**: the shortfall that repeats every window like this one, uncovered on-call, escalation hours that keep landing on the team.
- [ ] **Every claim cites a figure**: each bullet ends with the fact id(s) it rests on in square brackets (`[capacity.hours.as-is.platform.headroom]`), and every cited id is a row of the Figures table with its `--fact` Check. A sentence with no figure behind it is cut, not softened.
- [ ] The req itself (title, level, squad, days open vs target) from `hiring.pipeline`, and the ask: approve, who approves, by when.
- [ ] `claims-check.py` and `drift-check.py` pass.
- [ ] → `<output_dir>/hiring-case-<req-id>-<date>.md` using `templates/hiring-case.md`.

## Data it reads

- `hiring.pipeline` — open reqs, funnel benchmarks, interviewer pool, headcount ask
- `career.engineer-ladder` — the bar per level, for rubrics
- `career.engineers` — current roster, level distribution, ramp status
- `planning.capacity` + `planning.roadmap-candidates` — demand the plan serves
- `career.retention-signals` — where a backfill is really a retention save
- `people.leave` + `incidents.oncall-rota` + `org` — leave, on-call and team membership behind the capacity-in-hours figures (`case`)
- `incidents.escalations` — escalation load per team (`case`)

## Phases

0. **Mode** — parse `$ARGUMENTS`. No argument → `pipeline` (the only mode that
   needs no further input). `rubric` without a req id → ask which req, listing
   the open ones from `hiring.pipeline`.
1. **Do the mode** per the checklist above.
   For `case`: find the req in `hiring.pipeline` (no req id → list the open ones
   and ask). Run `python scripts/capacity-hours.py --json` (the `capacity-plan
   hours` computation; window and scenarios as booked in `planning.capacity`). If
   no booked scenario adds an engineer to the req's team, rerun with a move that
   does (e.g. `--move person:<an engineer elsewhere>=<team>` as a stand-in for the
   hire) and cite the `custom` figures with the same arguments in the Check.
   Escalation load is the script's `capacity.escalations.*` figures; until
   `incident-review`'s escalation script is merged these are computed here
   (say so in the report), and after the merge its figures may be cited by
   name in the Check column. **Every number in the case comes from the script.**
2. **Write** — open with the header from `templates/_header.md` (Config, As of,
   Tier, Sources, Summary), then save to the mode's path. End with the single
   most urgent hiring action. A mode that states computed numbers ends with the
   Figures table.

## House rules

- Rubrics assess against the ladder bar for the level, not against "smart".
- A req open past 1.5x the target time-to-fill is a finding — name the bottleneck.
- The headcount plan shows when capacity actually arrives (fill + ramp), never the req count as if it were instant.
- If a backfill is on the retention watch list, say the hire is also a risk mitigation.
- A business case claim without a figure is an opinion; cut it. Capacity figures are team-level: never "X is overloaded", always "Platform is N hours short".
