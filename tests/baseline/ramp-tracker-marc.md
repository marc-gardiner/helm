# Ramp tracker — marc — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: private
Sources: `plan.onboarding`, `commitments.todo`, `calendar.events`, `code.pull-requests`

## Summary
- **Main finding:** the 30-day goals are done on time, but two of the three 60-day goals are not, and the day-60 deadline is in 3 days: the weekly leads update has 1 of 4 weeks, and the weekly delivery-risk review has no evidence at all.
- **Headline numbers:** goals 8: done 3, open 4, no evidence 1 (G60-3) (`plan.onboarding`, `commitments.todo`, `calendar.events`); G60-2 progress 1 of 4; measures baselined 3 of 4, 1 overdue (`plan.onboarding`); first merged PR 9 days after the start (`code.pull-requests`).
- **Decisions asked for:** whether to ask the manager to move the G60-2 and G60-3 deadlines, or to book the delivery-risk review this week (Marc, by 2026-09-04).
- **Open questions:** is there a regretted-departures baseline anywhere, given it was due 2026-08-05? (Marc / HR partner)

## Goals

| Goal | Phase | Goal text | Evidence rule | Evidence found (source) | Status | Deadline | Days left |
|---|---|---|---|---|---|---|---|
| G30-1 | 30 | First 1:1 with every lead, the peer directors and the Product counterpart | A Done item linked to G30-1 | T-026: first 1:1s with all four leads, the manager, peer directors and Product, done 2026-07-31 (todo.md:45) | done, on time | 2026-08-05 | -27 |
| G30-2 | 30 | One-page read of the department's operating risks for the manager | A Done item linked to G30-2 | T-027: one-page operating-risk read, done 2026-08-04 (todo.md:46) | done, on time | 2026-08-05 | -27 |
| G60-1 | 60 | DORA and flow baseline for every squad | A Done item linked to G60-1 | T-028: DORA and flow baseline per squad, done 2026-08-31 (todo.md:47) | done, on time | 2026-09-04 | 3 |
| G60-2 | 60 | Weekly update to the leads, four weeks in a row | Four Done weekly-update items in consecutive weeks | T-029: sent, week of 2026-08-17 (todo.md:48); T-015: this week's, open (todo.md:18) — 1 of 4 | open | 2026-09-04 | 3 |
| G60-3 | 60 | Weekly cross-squad delivery-risk review in the operating rhythm | A recurring calendar event, or a Done item linked to G60-3 | none: no linked TODO item, and no recurring event on the calendar matches | no evidence | 2026-09-04 | 3 |
| G90-1 | 90 | FY27 budget and headcount ask submitted | Done items for both the headcount ask and the Savings Plan recommendation | T-004: headcount ask draft, open (todo.md:12); T-005: Savings Plan recommendation, open (todo.md:22); T-025: waiting on the budget template (todo.md:34) — 0 of 2 | open | 2026-10-02 | 31 |
| G90-2 | 90 | FY27 tech-debt paydown share agreed with the leads | A Done item linked to G90-2 | T-019: proposal draft, open (todo.md:26) | open | 2026-10-02 | 31 |
| G90-3 | 90 | SOC 2 Type II exception remediation closed | A Done item linked to G90-3 | T-012: confirm the review control is live, open (todo.md:17) | open | 2026-10-02 | 31 |

## Measures

| Measure | Baseline by | Status | Evidence (source) |
|---|---|---|---|
| Lead time for changes per squad | 2026-09-04 | baselined | T-028 (todo.md:47) |
| Change failure rate, Ledger | 2026-09-04 | baselined | T-028 (todo.md:47) |
| Lead 1:1s held as scheduled | 2026-09-04 | baselined | T-026 (todo.md:45) |
| Regretted departures in the department | 2026-08-05 | no evidence (overdue) | none: no linked item |

## First merged PR

| PR (source) | Merged | Days from plan start | Phase | Merged since the start |
|---|---|---|---|---|
| ci-pipeline#72, a docs fix to the CI README (github:ci-pipeline/pull/72) | 2026-07-15 | 9 | day 30 | 1 |

The plan has no PR goal, so this is context, not a status: access and review worked in the second week. For an engineer's plan, the same row is the first ramp signal to read.

## Next actions

| Goal | Action | By | Draft TODO line |
|---|---|---|---|
| G60-3 | Book a recurring weekly delivery-risk review (leads + Product) and link it to G60-3 | 2026-09-04 | - [ ] **Do:** 2026-09-02 — Book the weekly cross-squad delivery-risk review (G60-3) |
| G60-2 | Send this week's update (T-015); the four-week run cannot finish by 09-04, so agree a new date with the manager | 2026-09-04 | - [ ] **Do:** 2026-09-03 — Ask the manager to move G60-2 to 2026-09-25 |
| G90-1 | Draft the headcount ask (T-004) once the budget template arrives (T-025) | 2026-09-30 | (already on the list) |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| ramp.goals | goals in the plan | 8 | `plan.onboarding` | `python scripts/ramp-tracker.py --fact ramp.goals` |
| ramp.done | goals with evidence they are done | 3 | `plan.onboarding`, `commitments.todo` | `python scripts/ramp-tracker.py --fact ramp.done` |
| ramp.open | goals with some evidence, not enough | 4 | `plan.onboarding`, `commitments.todo` | `python scripts/ramp-tracker.py --fact ramp.open` |
| ramp.no-evidence | goals with no evidence | 1 | `plan.onboarding`, `commitments.todo`, `calendar.events` | `python scripts/ramp-tracker.py --fact ramp.no-evidence` |
| ramp.no-evidence-goals | which goals have no evidence | G60-3 | `plan.onboarding`, `calendar.events` | `python scripts/ramp-tracker.py --fact ramp.no-evidence-goals` |
| ramp.G60-2.progress | weekly updates done of those needed | 1 of 4 | `commitments.todo` | `python scripts/ramp-tracker.py --fact ramp.G60-2.progress` |
| ramp.G90-1.progress | budget items done of those needed | 0 of 2 | `commitments.todo` | `python scripts/ramp-tracker.py --fact ramp.G90-1.progress` |
| ramp.G30-1.status | G30-1 status | done | `commitments.todo` | `python scripts/ramp-tracker.py --fact ramp.G30-1.status` |
| ramp.G60-3.status | G60-3 status | no evidence | `calendar.events` | `python scripts/ramp-tracker.py --fact ramp.G60-3.status` |
| ramp.measures-baselined | measures with a baseline | 3 | `plan.onboarding`, `commitments.todo` | `python scripts/ramp-tracker.py --fact ramp.measures-baselined` |
| ramp.measures-overdue | measures past their baseline date with none | 1 | `plan.onboarding` | `python scripts/ramp-tracker.py --fact ramp.measures-overdue` |
| ramp.first-pr | the owner's first merged PR | ci-pipeline#72 | `code.pull-requests` | `python scripts/ramp-tracker.py --fact ramp.first-pr` |
| ramp.first-pr-merged | when it merged | 2026-07-15 | `code.pull-requests` | `python scripts/ramp-tracker.py --fact ramp.first-pr-merged` |
| ramp.first-pr-days | days from plan start to the first merged PR | 9 | `plan.onboarding`, `code.pull-requests` | `python scripts/ramp-tracker.py --fact ramp.first-pr-days` |
| ramp.first-pr-phase | the phase it landed in | day 30 | `plan.onboarding`, `code.pull-requests` | `python scripts/ramp-tracker.py --fact ramp.first-pr-phase` |
| ramp.prs-merged | PRs merged since the plan started | 1 | `code.pull-requests` | `python scripts/ramp-tracker.py --fact ramp.prs-merged` |
