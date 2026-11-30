# Data sources

A **source key** is a name for one piece of department data, such as `knowledge.ownership` or `finops.waste`. Skills ask for data by key and never by file path. The config file (`helm.config.local.toml` if it exists, otherwise `helm.config.example.toml`) says where each key lives. This page is the interface: for each key it says what the data represents and which fields skills rely on, so any real source (especially `docs`, where the documents are in some other layout) knows what it has to supply. See [the plan](../plans/config-sources.md) for the design.

| Kind | Fields | Meaning |
|---|---|---|
| `file` | `path` | One file in the fixture layout |
| `glob` | `path` | Several files in the fixture layout |
| `docs` | `path` (file, folder or glob), `notes` | Documents in another layout. The skill reads them and pulls out the fields listed below; `notes` says where to look |
| `command` | `run`, `notes` | A read-only CLI whose output is the data |
| `mcp` | `server`, `notes` | A connected MCP service, read operations only |
| `none` | none | No data yet. The report says "no data for <key>" and skips what depends on it |

A `file` or `docs` path that exists is used exactly as written, so a folder named `Q3 [draft]` works; only a path that doesn't exist, or a `glob` source, is read as a pattern (`*`, `?`, `[...]`).

Every kind is read-only. No config entry can make a skill change anything in a real system. "Today" comes from the config's `today`; when it is absent, today is the real date.

## Tiers, dropped fields and renames

Every key section below has two lines under its `Mock:` line. `scripts/check-config.py` fails (E8) when either is missing or malformed.

- `Tier:` is exactly one of `private` (read for local reasoning only; never in a shared report), `internal` (may go to the leads or Marc's manager after the share check), or `shareable` (anyone in the org). A report's tier is the strictest tier of the keys it read (private > internal > shareable), printed in its header. `scripts/share-check.py` refuses a `--share` version whose tier, or any source's tier, is private.
- `Drop fields:` is `none`, or a comma-separated list of backticked field names (`` `performance`, `salary` ``). `scripts/load-source.py` removes these fields, at any depth, before a skill sees the data. For a non-JSON source the loader lists them so the skill knows not to read them.

A config entry may also carry a `fields` map, `fields = { helm_name = "source_name" }` (strings only), when a real source uses other field names. The loader renames `source_name` to `helm_name` in every record, at any depth, so the file is read as it is. A `fields` map may not rename a field onto, or away from, one of the key's dropped fields (E1). A key with a `fields` map or a non-empty `Drop fields` is read through `python scripts/load-source.py <key>`, not opened directly.

## Groups

A skill reference ending in `.*` (for example `finops.*`) means every key with that prefix. Groups exist only where a skill already reads a whole folder, so they never widen what a skill reads.

| Group | Member keys |
|---|---|
| `finops.*` | `finops.cloud-spend`, `finops.commitments`, `finops.unit-economics`, `finops.waste` |
| `metrics.*` | `metrics.dora`, `metrics.flow`, `metrics.standards` |
| `quality.*` | `quality.adr-log`, `quality.quality-signals`, `quality.shift-left`, `quality.tech-debt` |
| `incidents.*` | `incidents.postmortems`, `incidents.oncall-rota` |

## Item references

Skills always name the whole source key; when a phase needs one record, it describes it in words (for example, "the initiative that triggers PCI scoping") instead of naming an item inside the key.

## Keys

### `architecture.service-map`

Mock: `mock-data/architecture/service-map.json`
Tier: internal
Drop fields: none

The services and capabilities the department runs, who owns them, who uses them, and where teams get in each other's way.

Fields skills rely on:
- `services[]`: `id`, `owning_squad`, `shape` (product-slice / platform-capability / specialist-subsystem), `sole_technical_owner`, `bus_factor`
- `services[].consumers`: squads that use the service
- `services[].consumer_initiatives`, `on_critical_path`: initiatives that depend on it, and the ones it blocks
- `services[].note`: why the shape or ownership matters
- `cross_team_edges[]`: `from`, `to`, `via`, `mode` (interaction type), `friction` (high / medium / low), `reason`
- `shapes`: the meaning of each shape value
- `observations[]`: written-down structural findings
- `as_of`

### `calendar.business-events`

Mock: `mock-data/calendar/business-events.json`
Tier: internal
Drop fields: none

Dated events on the engineering calendar over the next 90 days: governance, planning, financial, delivery, people and vendor events.

Fields skills rely on:
- `events[]`: `id`, `date`, `title`, `owner`
- `events[].type`: governance / planning / financial / delivery / people / vendor
- `events[].prep`: what has to be ready before the date
- `horizon_days`: how far ahead the list reaches
- `as_of`

### `calendar.events`

Mock: `mock-data/calendar/events.json`
Tier: internal
Drop fields: none

The director's own calendar over a window of days: every meeting and focus block on it, as the calendar read returns them.

Fields skills rely on:
- `events[]`: `start`, `end` (ISO date-times, local), `title`, `organizer_id` (person id), `attendee_count` (includes the calendar owner), `source` (the event's id)
- `events[].recurring`; `series_id` (optional, present on every recurring event)
- `events[].my_response`: organizer / accepted / tentative / declined
- `events[].focus_block`: a solo block the owner set for themselves
- `events[].recorded` (optional): whether the meeting tool records it
- `window`: `start`, `end` of the days covered
- `as_of`

### `career.engineer-ladder`

Mock: `mock-data/career/engineer-ladder.md`
Tier: shareable
Drop fields: none

The competency ladder for engineers: four levels (E2 to E5) across four dimensions.

Fields skills rely on:
- Level table: E2 Developing, E3 Solid, E4 Senior, E5 Staff, each with a one-line shorthand
- Dimensions section: Craft, Scope, Impact through others, Collaboration and communication, with what each level looks like
- Promotion readiness section: the definitions of "Ready now", "1-2 quarters" and "Not yet"

### `career.engineers`

Mock: `mock-data/career/engineers.json`
Tier: private
Drop fields: `performance`

The engineer roster, with level and promotion and retention status for each person.

Fields skills rely on:
- `engineers[]`: `id`, `name`, `squad`, `level` (E2-E5), `tenure_years`
- `engineers[].growth_focus`: what the person is working toward
- `engineers[].promotion_readiness`: ready now / 1-2 quarters / not yet
- `engineers[].flight_risk`: low / medium / high
- `summary`: `headcount`, `by_level`, `promotion_ready_now`, `high_flight_risk`, `note`
- No per-dimension scores exist; skills must not invent them

### `career.lead-ladder`

Mock: `mock-data/career/lead-ladder.md`
Tier: shareable
Drop fields: none

The competency ladder for team leads: three levels (TL1 to TL3) across five dimensions.

Fields skills rely on:
- Level table: TL1 Emerging lead, TL2 Established lead, TL3 Senior lead, each with a one-line shorthand
- Dimensions section: Technical direction, People development, Delivery execution, Stakeholder influence, Organisational impact, with what each level looks like
- Promotion readiness section: the definitions of "Ready now", "1-2 quarters" and "Not yet"

### `career.lead-levels`

Mock: `mock-data/career/lead-levels.json`
Tier: private
Drop fields: none

Each team lead's current assessment against the lead ladder.

Fields skills rely on:
- `dimensions[]`: the five dimension names, in order
- `leads.<lead-id>.current_level`, `target_level`, `last_promotion`
- `leads.<lead-id>.scores`: a 1-3 score per dimension
- `leads.<lead-id>.promotion_readiness`: ready now / 1-2 quarters / not yet
- `leads.<lead-id>.gap_to_target`: what is blocking the next level
- `leads.<lead-id>.retention_risk`: low / medium / high, with a reason
- `leads.<lead-id>.notes`

### `career.retention-signals`

Mock: `mock-data/career/retention-signals.json`
Tier: private
Drop fields: none

The flight-risk watch list, with the signals behind each name, plus attrition and tenure figures.

Fields skills rely on:
- `watch_list[]`: `person`, `role` (lead / engineer), `squad`, `flight_risk`
- `watch_list[].signals[]`: what makes this person a risk
- `watch_list[].if_they_leave`: what the department loses
- `watch_list[].recommended_action`
- `attrition_ytd`: `departures`, `regretted`, `non_regretted`, `annualised_rate_pct`, `notable`
- `tenure_distribution`: counts per band (`under_1yr`, `1_to_3yr`, `3_to_5yr`, `5yr_plus`) and a `read`

### `checks.claims`

Mock: command `python scripts/claims-check.py`
Tier: shareable
Drop fields: none

The claims check for a finished report: re-runs the Check command of every row in the report's Figures table and compares the result with the stated value.

Fields skills rely on:
- Input: the report path, as the last argument
- Exit code: 0 when every figure matches, 1 when any does not
- Output: every mismatch, by fact id

### `checks.leak`

Mock: command `python scripts/leak-check.py`
Tier: shareable
Drop fields: none

The leak check for a report about to be shared: finds people's and customers' names (from `people.names`) in it.

Fields skills rely on:
- Input: the report path, as the last argument
- Exit code: 0 when the report is clean, 1 on any hit
- Output: each hit with its line number

### `commitments.todo`

Mock: `mock-data/commitments/todo.json`
Tier: private
Drop fields: none

The director's TODO list, one record per item, with completed items kept as evidence.

Fields skills rely on:
- `items[]`: `id`, `title`, `section`, `do` (the day to work on it), `quick` (under 15 minutes), `related[]`, `source` (file and line)
- `items[].due`, `added`, `parent` (optional): the hard deadline, the day it was added, and the item it is a sub-item of
- `items[].section`: free text; `Done` marks a completed item
- `items[].related[]`: ids the item touches: onboarding goal ids (`plan.onboarding`), ADR, incident and credential ids, person ids, initiative and vendor ids
- A named group meeting appears in `title` (for example "Platform sync: ..."), which is how meeting prep finds the items for it
- `as_of`

### `credentials.expiry`

Mock: `mock-data/credentials/expiry.json`
Tier: internal
Drop fields: none

API tokens, certificates and keys that expire, with the team that must rotate each. Metadata only; the secrets themselves are never in the source.

Fields skills rely on:
- `credentials[]`: `id`, `system`, `owner_team` (squad id), `expires`, `kind` (api-token / certificate / service-account-key), `source`
- `as_of`

### `finops.cloud-spend`

Mock: `mock-data/finops/cloud-spend.json`
Tier: internal
Drop fields: none

Monthly cloud spend against budget, split by squad and by service.

Fields skills rely on:
- `monthly_budget_usd`
- `months[]`: `month`, `actual_usd`, `budget_usd`, `variance_pct`
- `months[].by_squad`, `by_service`: spend split, each summing to the month total
- `ytd`: `period`, `actual_usd`, `budget_usd`, `variance_pct`, `note`
- `drivers[]`: written-down causes of the movement
- `as_of`

### `finops.commitments`

Mock: `mock-data/finops/commitments.json`
Tier: internal
Drop fields: none

Committed-spend instruments (Savings Plans, Reserved Instances) with coverage and expiry.

Fields skills rely on:
- `commitments[]`: `id`, `instrument`, `term`
- `coverage_pct`, `eligible_compute_monthly_usd`, `committed_monthly_usd`
- `expires`, `decision_due`: the dates that drive the decision
- `recommendation`, `risk_if_no_action`
- `blocks_okr`: the key result this affects (optional)

### `finops.unit-economics`

Mock: `mock-data/finops/unit-economics.json`
Tier: internal
Drop fields: none

Cloud cost divided by business volume, month by month.

Fields skills rely on:
- `months[]`: `month`, `cloud_cost_usd`
- `months[].transactions`, `active_customers`: the volumes used as denominators
- `months[].cost_per_transaction_usd`, `cost_per_active_customer_usd`
- `read[]`: written-down interpretation of the trend

### `finops.waste`

Mock: `mock-data/finops/waste.json`
Tier: internal
Drop fields: none

Identified cloud waste: spend that buys nothing, with an owner and a fix.

Fields skills rely on:
- `items[]`: `id`, `title`, `detail`, `monthly_usd`
- `items[].owner`, `squad`
- `items[].effort`, `risk`: low / medium / high, used to rank the fixes
- `items[].fix`: the remediation
- `items[].blocks_okr`: the key result this affects (optional)
- `total_monthly_waste_usd`, `recoverable_monthly_usd`, `note`

### `hiring.pipeline`

Mock: `mock-data/hiring/pipeline.json`
Tier: private
Drop fields: none

Open requisitions and their hiring funnel, with benchmarks and the next headcount request.

Fields skills rely on:
- `open_reqs[]`: `id`, `title`, `squad`, `level`, `opened`, `status`, `priority`, `note`
- `open_reqs[].pipeline`: candidate counts at `sourced`, `phone_screen`, `onsite`, `offer`
- `funnel_benchmarks_last_6_months`: stage conversion percentages, `median_time_to_fill_days`, `target_time_to_fill_days`
- `interviewer_pool`: `trained_interviewers`, `note`
- `fy27_headcount_ask`: `requested`, `rationale`, `status`

### `incidents.postmortems`

Mock: `mock-data/incidents/INC-*.md`
Tier: internal
Drop fields: none

One Markdown file per incident. Quality varies: some are full post-mortems, some are a pasted chat thread, and an incident may have no file at all.

Fields skills rely on:
- Title: incident id and name
- Header bullets: `Squad`, `Severity`, `Date`, `Detected`, `Resolved`, `Duration`, `Runbook` (link or "none"), `Follow-up review` (date or "not scheduled")
- Impact section: who was affected and how much
- Timeline section: timestamped events
- Root cause section (a five-whys chain is the reference standard)
- Contributing factors section
- Action items: action, owner, due date, status (missing owners or dates are findings)
- Follow-up review notes section

### `incidents.oncall-rota`

Mock: `mock-data/incidents/oncall-rota.json`
Tier: internal
Drop fields: none

The next four weeks of on-call, the people available for each squad, and recent incident load.

Fields skills rely on:
- `escalation_policy`
- `rota[]`: `week_of`, `squad`, `primary`, `secondary` (a week can be unassigned)
- `pools.<squad>`: `responders[]`, `size`, `healthy`, `note`
- `recent_load`: incidents per squad over the last four sprints
- `as_of`

### `initiatives`

Mock: `mock-data/initiatives/*.json`
Tier: internal
Drop fields: none

One file per live cross-squad initiative.

Fields skills rely on:
- `id`, `name`, `one_line`, `owner`, `sponsor`, `business_case`, `status`
- `linked_okr`: the objective it serves
- `launch_commitment`: `date`, `type` (internal / external), `note`
- `milestones[]`: `id`, `squad`, `original_due`, `current_due`, `status`, `percent_complete`, `blocker`, `on_critical_path`
- `critical_path[]`: the ordered chain of milestones
- `risk`: written summary of the main threat
- `asks[]`: decisions needed from leadership

### `knowledge.ownership`

Mock: `mock-data/knowledge/ownership.json`
Tier: internal
Drop fields: none

Critical systems, who owns each, and how concentrated that knowledge is.

Fields skills rely on:
- `systems[]`: `id`, `squad`, `criticality` (critical / high / medium / low)
- `systems[].primary[]`: people who can design and lead changes
- `systems[].secondary[]`: people who can make safe changes with context
- `depth_levels[]`: what primary, secondary and aware mean
- `systems[].bus_factor`: raw count of people who can own it
- `systems[].note`
- `summary`: `critical_or_high_systems`, `bus_factor_1`, `effective_bus_factor_1`, `read`

### `leads.profiles`

Mock: `mock-data/leads/*.md`
Tier: private
Drop fields: none

One profile per team lead, written by their manager.

Fields skills rely on:
- Frontmatter: `lead_id`, `name`, `squad`, `role`, `tenure_as_lead`, `tenure_at_company`, `one_on_one_cadence`, `last_review_rating`
- Strengths section
- Growth areas section
- Active coaching thread section: the agreed experiment and its status
- Current squad context section: delivery and quality facts about the lead's squad
- Notes for 1:1s section

### `meetings`

Mock: `mock-data/meetings.json`
Tier: internal
Drop fields: none

The recurring meeting rhythm, with what each meeting costs and which decisions it owns.

Fields skills rely on:
- `meetings[]`: `id`, `name`, `cadence`, `duration_min`, `attendees`, `purpose`
- `meetings[].decisions_owned[]`: decisions that meeting is the place for
- `meetings[].marc_attends`: whether the director attends
- `meetings[].note`: optional
- `observations[]`: gaps already noticed, such as a decision no meeting owns

### `meetings.transcripts`

Mock: `mock-data/transcripts/*.md`
Tier: private
Drop fields: none

One file per recorded meeting: a header block, then the transcript with numbered lines.

Fields skills rely on:
- Header (`key: value` lines between `---` lines): `date`, `title`, `organizer` (optional), `attendee_ids` (comma-separated person ids), `transcript_path`, `notes_path` (optional), `source`
- `fact:` header lines, repeatable, written `fact: <line> | <text>`: the facts noted so far, each with the line it rests on (`facts[{text, ref}]`)
- Body: one line per utterance, `NNN [hh:mm:ss] <person id>: <text>`; `NNN` is the line number that facts, decisions and actions cite

### `metrics.dora`

Mock: `mock-data/metrics/dora.json`
Tier: internal
Drop fields: none

Delivery metrics per squad per sprint.

Fields skills rely on:
- `squads.<squad>[]`: one row per sprint, keyed by `sprint` (`2026-Snn`)
- `deploy_frequency_per_week`, `lead_time_hours`, `change_failure_rate_pct`, `mttr_hours`
- `throughput_stories`, `cycle_time_days`
- `unit_notes`: what each metric measures
- `baseline_note`: use the first sprint or the mean as the baseline for trends

### `metrics.flow`

Mock: `mock-data/metrics/flow.json`
Tier: internal
Drop fields: none

Work-in-progress and flow measures per squad per sprint.

Fields skills rely on:
- `squads.<squad>[]`: one row per sprint, keyed by `sprint`
- `wip_limit`, `wip_avg`: agreed and observed work in progress
- `planned_items`, `completed_items`: commitment against delivery
- `cycle_time_days`
- `context_switch_index`: average initiatives per person
- `unit_notes`

### `metrics.standards`

Mock: `mock-data/metrics/standards.json`
Tier: internal
Drop fields: none

Engineering-standards adherence per squad per sprint, plus the expected thresholds.

Fields skills rely on:
- `squads.<squad>[]`: one row per sprint, keyed by `sprint`
- `test_coverage_pct`, `review_turnaround_hours`
- `release_governance_pct`: releases with a completed pre-release checklist
- `prs_merged_without_review`
- `expectations`: the pass line for each metric (for example `>= 75`)
- `unit_notes`

### `okrs`

Mock: `mock-data/okrs/okrs.json`
Tier: shareable
Drop fields: none

The department's objectives and key results for the current quarter.

Fields skills rely on:
- `quarter`, `quarter_start`, `quarter_end`, `owner`, `as_of`
- `objectives[]`: `id`, `statement`
- `objectives[].key_results[]`: `id`, `statement`, `metric`, `unit`
- `baseline`, `current`, `target`: the three values progress is measured from
- `direction`: set to lower-is-better where a lower number is the goal
- `status`: on-track / at-risk / off-track
- `owner_confidence`: the owner's 1-10 score
- `linked_initiative`: the initiative that drives it (optional)
- `note`
- `confidence_check_hints[]`: known doubts about stated confidence

### `org`

Mock: `mock-data/org.json`
Tier: internal
Drop fields: none

The department's structure: squads, leads, headcount, cost, sprint calendar and how squads depend on each other.

Fields skills rely on:
- `department`, `director`, `reporting_line`, `as_of`, `fiscal_year`, `current_quarter`
- `sprint_cadence`, `sprints[]`: `id`, `start`, `end`
- `squads[]`: `id`, `name`, `mission`, `lead`, `type`, `headcount`, `engineers`
- `squads[].lead_span`, `cognitive_load`, `cognitive_load_note`
- `squads[].depends_on[]`, `consumed_by[]`: `squad`, `via`, `mode`, `health`
- `squads[].monthly_people_cost_usd`, `oncall_pool[]`
- `team_types`: the vocabulary for type, interaction mode and cognitive load
- `totals`: `engineering_headcount`, `monthly_people_cost_usd`, `annualised_people_cost_usd`
- `notes[]`

### `people.dates`

Mock: `mock-data/people/dates.json`
Tier: private
Drop fields: none

Birthdays and company start dates, for shout-out drafts.

Fields skills rely on:
- `people[]`: `person_id`, `start_date`, `opt_out`, `source`
- `people[].birthday` (optional): `MM-DD`, no year
- `opt_out: true`: leave the person out of every shout-out, birthday and anniversary alike
- `as_of`

### `people.leave`

Mock: `mock-data/people/leave.json`
Tier: private
Drop fields: none

Booked leave per person, for capacity over a window and on-call cover.

Fields skills rely on:
- `leave[]`: `person_id`, `team` (squad id), `start`, `end` (both inclusive), `kind` (vacation / personal / training, ...), `source`
- Only weekdays count as working days lost
- `freeze_window` (optional): `start`, `end` of the release freeze
- `as_of`

### `people.names`

Mock: `mock-data/people/names.json`
Tier: private
Drop fields: none

The only place a person id becomes a display name, plus the customer names that must never reach a shared report. The leak check reads it.

Fields skills rely on:
- `people`: person id -> display name, for every id any source uses
- `customers[]`: customer names
- `source`
- Every other source names people by id; shareable output shows teams and roles, never these names

### `people.one-on-ones`

Mock: `mock-data/one-on-ones/*.json`
Tier: private
Drop fields: none

One file per person the director holds 1:1s with: open topics, follow-ups, interests and the meeting log.

Fields skills rely on:
- `person_id`, `relationship` (manager / lead / skip / peer), `team` (optional), `source`
- `open_topics[]`: `text`, `source` (file and line)
- `follow_ups[]`: `text`, `owner` (person id), `by` (optional), `source`
- `skills_interests[]`: `text`, `date`, `source`
- `log[]`: `date`, `title`, `source`
- Private only: `performance_notes[]`, `framework_notes[]` (each `text`, `date`, `source`). Only `growth-plan` and `attrition-watch` read them, and only at the private tier; every other skill skips them

### `plan.onboarding`

Mock: `mock-data/plan/onboarding.json`
Tier: private
Drop fields: none

A 30/60/90-day onboarding plan: goals, the evidence that shows each is done, and the measures to baseline.

Fields skills rely on:
- `owner_id`, `manager_id`, `plan_start`, `as_of`
- `goals[]`: `goal_id`, `text`, `plan_ref` (line in the plan), `phase` (30 / 60 / 90), `deadline`, `evidence_rule`, `linked_items[]` (`commitments.todo` ids), `source`
- `measures[]`: `text`, `baseline_by`, `linked_items[]`, `source`

### `planning.capacity`

Mock: `mock-data/planning/capacity.json`
Tier: internal
Drop fields: none

The capacity model for the next planning period, per squad, in engineer-sprints.

Fields skills rely on:
- `planning_horizon`, `debt_allocation_target_pct`
- `squads.<squad>`: `engineers`, `gross_sprints_per_quarter`, `net_feature_sprints`
- `squads.<squad>.draws`: `oncall`, `bau_support`, `meetings_overhead`, `planned_leave`, `ramp` (what is taken off gross)
- `squads.<squad>.current_allocation_pct`: `features`, `debt`, `bau`
- `squads.<squad>.notes`
- `totals`: `net_feature_sprints_available` and the figure if the debt target is honoured

### `planning.roadmap-candidates`

Mock: `mock-data/planning/roadmap-candidates.json`
Tier: internal
Drop fields: none

Candidate initiatives for the next planning period, with size and priority.

Fields skills rely on:
- `candidates[]`: `id`, `name`, `sponsor`
- `candidates[].priority`: must-do / should-do / nice-to-have
- `candidates[].size_sprints`
- `candidates[].squads[]`: who would do the work
- `candidates[].depends_on[]`
- `candidates[].business_value`
- `demand_summary`: sprints per priority, `total_sprints`, `binding_constraint`

### `principles`

Mock: `mock-data/principles.json`
Tier: shareable
Drop fields: none

The engineering principles, and the tests every initiative must pass before it is funded.

Fields skills rely on:
- `principles[]`: `id`, `text`, `kind` (principle / initiative test), `source`

### `quality.adr-log`

Mock: `mock-data/quality/adr-log.json`
Tier: internal
Drop fields: none

The architecture decision log: what was decided, what was replaced, and what is still waiting.

Fields skills rely on:
- `adrs[]`: `id`, `title`, `status` (accepted / superseded / proposed), `date`, `teams[]`, `summary`, `consequences`
- `adrs[].superseded_by`: the replacing ADR (superseded entries)
- `adrs[].proposed_by`, `decision_needed_by`, `blocks[]`: open decisions and what waits on them
- `coverage_gaps[]`: decisions that were made but never written down

### `quality.quality-signals`

Mock: `mock-data/quality/quality-signals.json`
Tier: internal
Drop fields: none

Quality measures per squad per sprint, plus where the latest escaped defects came from.

Fields skills rely on:
- `squads.<squad>[]`: one row per sprint, keyed by `sprint`
- `escaped_defects`, `reopened_bugs`, `broken_main_builds`
- `flaky_test_rate_pct`, `test_suite_runtime_min`
- `mutation_score_pct`: null where the squad does not measure it
- `escaped_defect_root_stage.<squad>`: counts by stage the defect should have been caught at (`requirements`, `design_review`, `unit_test`, `integration_test`, `manual_qa`)
- `unit_notes`

### `quality.shift-left`

Mock: `mock-data/quality/shift-left.json`
Tier: internal
Drop fields: none

Six quality checks that should happen before code is written, scored per squad.

Fields skills rely on:
- `checks[]`: the six check names
- `squads.<squad>.<check>`: yes / partial / no for each of `acceptance_criteria_before_sprint`, `qa_or_test_engineer_in_story_kickoff`, `test_plan_written_before_code`, `contract_tests_for_cross_squad_apis`, `automated_quality_gate_blocks_merge`, `definition_of_done_enforced`
- `squads.<squad>.trend`: stable / regressed / and similar
- `squads.<squad>.note`: the mechanism behind the squad's defect numbers

### `quality.tech-debt`

Mock: `mock-data/quality/tech-debt.json`
Tier: internal
Drop fields: none

The tech-debt register and how much of the department's time goes to paying it down.

Fields skills rely on:
- `investment_ratio`: `target_pct`, `actual_last_quarter_pct`, `by_squad_pct`, `read`
- `items[]`: `id`, `title`, `squad`
- `items[].principal_sprints`: cost to fix
- `items[].interest`: what the debt costs now
- `items[].risk_if_unaddressed`
- `items[].linked[]`: related risks, incidents or initiatives
- `items[].recommendation`: includes what is already funded

### `retros`

Mock: `mock-data/retros/*.md`
Tier: internal
Drop fields: none

One Markdown file per past retrospective. The latest one is the continuity check for the next.

Fields skills rely on:
- Frontmatter: `retro_id`, `scope`, `sprint`, `date`, `facilitator`, `attendees[]`
- What went well section
- What didn't section
- What we learned section
- Action items table: number, action, owner, due date
- Carried from earlier retros section: actions still open

### `risks.register`

Mock: `mock-data/risks/register.json`
Tier: internal
Drop fields: none

The risks leadership already tracks.

Fields skills rely on:
- `risks[]`: `id`, `title`, `category`, `initiative`, `status`, `owner`
- `risks[].likelihood`, `impact`: 1-5 scores, with `exposure` as their product
- `risks[].mitigation`
- `risks[].early_warning`: the signal to watch
- `risks[].trigger_date`: when to act
- `scale`: what each likelihood and impact number means

### `runbooks`

Mock: `mock-data/runbooks/*.md`
Tier: internal
Drop fields: none

One Markdown runbook per operational procedure.

Fields skills rely on:
- Title: the procedure name
- Header bullets: `Service`, `Owner`, `Last reviewed` (date and what prompted it)
- Symptoms section
- Checks section
- Mitigation section: numbered steps
- Escalation section: who is called, in order
- Related section: linked incidents and alerts

### `security.posture`

Mock: `mock-data/security/posture.json`
Tier: internal
Drop fields: none

Security and compliance status: certifications, vulnerabilities, controls, pen test and review capacity.

Fields skills rely on:
- `compliance.soc2`: `status`, `observation_window`, `exception`, `gates_revenue`, `target_date`
- `compliance.pci_dss`: `status`, `next_attestation`, `risk`, `owner`
- `vulnerabilities`: `as_scanned`, `open` (counts by severity), `sla` (days by severity), `breaches` (past-SLA counts and detail)
- `controls`: `secret_scanning`, `dependency_scanning`, `sast_in_ci` (each `coverage_pct` and `gap`), `mfa_enforced`, `least_privilege_review`
- `pen_test`: `last`, `cadence_target`, `status`
- `security_review`: `sla`, `current_median_days`, `backlog`, `note`
- `training`: completion against target
- `summary_risks[]`

### `support.tickets`

Mock: `mock-data/support/tickets.json`
Tier: internal
Drop fields: none

The open support backlog, grouped into clusters.

Fields skills rely on:
- `window`: `start`, `end`; `backlog_total_open`
- `severity_weights`, `tier_weights`: the weights used to score impact
- `clusters[]`: `id`, `title`, `owning_squad`, `severity` (P1-P4), `count`, `trend`, `reopened_pct`
- `clusters[].customer_tiers`: ticket counts per tier (enterprise / mid / smb / free)
- `clusters[].csat_impact`, `suspected_cause`
- `clusters[].est_fix_effort`: S / M / L
- `clusters[].already_addressed`, `links[]`: the incident, initiative or ADR that covers it

### `vendors.usage-history`

Mock: `mock-data/vendors/usage-history.json`
Tier: internal
Drop fields: none

Six months of usage per vendor, for trend analysis.

Fields skills rely on:
- `vendors.<vendor-id>`: one entry per vendor, keyed by the same ids as `vendors.vendors`
- `licensed_seats` or `licensed_units`: what is paid for
- `active_seats`, `usage_gb` or `usage_build_minutes_k`: a month-by-month series (`YYYY-MM`)
- `trend`: written read of the direction
- `recommendation`: what to do at renewal
- `as_of`

### `vendors.vendors`

Mock: `mock-data/vendors/vendors.json`
Tier: internal
Drop fields: none

The vendor agreements and SaaS licenses, with renewal and notice dates.

Fields skills rely on:
- `vendors[]`: `id`, `name`, `category`, `type`, `owner`
- `annual_cost_usd`
- `seats_licensed`, `seats_active`, `utilization_pct`
- `renewal_date`, `notice_period_days`, `notice_deadline`: the dates that drive the decision
- `auto_renew`
- `notes`
- `as_of`
