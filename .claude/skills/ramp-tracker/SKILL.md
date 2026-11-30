---
name: ramp-tracker
argument-hint: "[--phase 30|60|90]"
description: >
  Track a 30/60/90-day onboarding plan against its goals and measures: for each goal, the evidence
  that shows it is done (from the TODO list and the calendar), with the source of that evidence,
  and a status of done / open / no evidence; for each measure, whether its baseline exists. First
  for the director's own onboarding plan, then for any new joiner whose plan has the same shape
  (from hiring-kit onboarding). Also the time from the plan's start to the owner's first merged
  pull request. Statuses come from scripts/ramp-tracker.py. Activate on "ramp
  tracker", "/ramp-tracker", "how is my onboarding going", "30/60/90 check", "onboarding plan
  status", "am I on track for day 60", "time to first PR". Produces a private report in the configured output_dir.
---

# ramp-tracker

A goal is done when the evidence says so, not when it feels done. Saved to
`<output_dir>/ramp-tracker-<owner>-<date>.md`. **Private tier**: the plan and the TODO
list are private sources, so this report never goes to anyone without Marc's edit.

## Does / does not

**Does:** match each goal's evidence rule to the evidence sources, give each goal a
status with the source line that backs it, show deadlines and days left, check the
measures' baselines, and propose the next actions that would close the open goals.

**Does not:** mark anything done, edit the TODO list or the plan, or judge the person.
An open goal is a gap in evidence, not a verdict. If evidence exists somewhere the
sources don't cover, the fix is to record it (a Done item), not to override the status.

## Definition of done

- [ ] Header and summary from `templates/_header.md` (Tier: private); then the sections of `templates/ramp-tracker.md`.
- [ ] Goals table: every goal with its evidence rule, the evidence found **with its source** (a TODO line, a calendar event id) or "none", status done / open / no evidence, deadline and days left.
- [ ] Every status, count and progress figure from `scripts/ramp-tracker.py`, in the Figures table with its `--fact` Check; `python scripts/claims-check.py <report>` passes.
- [ ] Measures table: measure, baseline by, status (baselined / open / no evidence), overdue flagged.
- [ ] **First merged PR**: the plan owner's first PR merged since the plan started, its merge date, the days from the start and which phase it landed in, with its source; or "none merged" with the days since the start; or "no data for `code.pull-requests`".
- [ ] Next actions: for each open or no-evidence goal due within 30 days, the one step that would produce its evidence, with a date.
- [ ] Report written to `<output_dir>/ramp-tracker-<owner>-<date>.md`.

## Data it reads

- `plan.onboarding` — the goals (phase, deadline, evidence rule, linked TODO items) and the measures
- `commitments.todo` — the evidence: items in the `Done` section are done; open items are evidence in progress
- `calendar.events` — recurring meetings, for a goal whose evidence rule accepts a calendar series
- `code.pull-requests` — the plan owner's merged PRs, for the time to the first one

## How a status is decided (fixed in the script)

| Status | When |
|---|---|
| done | the Done linked items reach the number the rule asks for ("A Done item" = 1, "Four Done ..." = 4, "both" = 2, else all linked items), or the rule accepts a calendar series and a recurring event shares two or more words with the goal |
| open | some evidence exists (a linked item, done or not), but not enough |
| no evidence | no linked item exists and no calendar match |

A done goal also shows whether its last Done item came on or before the deadline.

## Phases

### 0 — Scope
Resolve the keys through the config. If `plan.onboarding` is none, write "no data for
`plan.onboarding`" and stop. If `commitments.todo` or `calendar.events` is none, say
so in the summary: goals that rely on it will read "no evidence" for lack of a source,
not for lack of work. `--phase` limits the goals table to one phase; the counts
still cover the whole plan.

### 1 — Compute
Run `python scripts/ramp-tracker.py --json`. Copy each goal's status, progress
("1 of 4") and evidence sources from it. Do not upgrade a status by reading between
the lines.

### 2 — Read the evidence
For each goal, read the linked TODO items' titles: say in a few words what the
evidence shows ("first 1:1s with all four leads, done 07-31"). For an open goal, name
what is missing (three more weekly updates; the headcount ask itself). For a "no
evidence" goal, say plainly that nothing in the sources shows it, and what would.

### 3 — Measures
From the script's measures list: baselined, open or no evidence, and overdue when
the baseline date has passed. A measure with no linked item has no evidence.

### 3a — First merged PR
From the script's first-PR figures: the PR, when it merged, the days from the
plan start and the phase it landed in. For an engineer, a first merged PR in the
first weeks is the usual sign that access, environment and review all work; a long
wait points at one of those, not at the person. For a plan with no PR goal (a
director's), report it as context and say so. "None merged" is a fact about the
source, not a verdict: say how many days the plan has run.

### 4 — Next actions
For goals due in the next 30 days that are open or have no evidence, one action each:
the step and the date, ideally a TODO item Marc can add (draft its line; do not
write it).

### 5 — Write the report
Fill `templates/ramp-tracker.md` under the header block. `Tier: private`. Save to
`<output_dir>/ramp-tracker-<owner>-<date>.md` and run
`python scripts/claims-check.py <report>`. Never run the share step on it; a version
for the manager is written by hand from this one.

## House rules

- Evidence or it didn't happen: every "done" cites the line that proves it.
- "No evidence" is about the sources, not the person — say which source would hold it.
- A goal due in under a week with no evidence goes first in the summary.
- Same plan shape for a new joiner: point `plan.onboarding` at their plan; nothing in the skill changes.
