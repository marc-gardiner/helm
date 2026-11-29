> Baseline run on the pre-config skills (commit 49b3387), mock data, today = 2026-09-01.

# Retro — Sprint 2026-S18 (department) — 2026-09-01

Scope: sprint 2026-S18, all four squads. Facilitator: Marc Gardiner.
Data window: 2026-08-17 to 2026-08-28 (S18, per `org.json`). Trend baseline: S15 (2026-07-06 to 07-17); S17 shown as the prior sprint.

**Previous retro used for continuity:** `mock-data/retros/2026-S16-retro.md` (dated 2026-08-04, department, sprint scope). **Rhythm gap:** `meetings.json` says the department retro is fortnightly. There is no S17 retro on file (it would have fallen around 2026-08-18). So the four S16 actions, due 08-14 to 08-28, were never reviewed at a retro until now.

## What the data says happened

S18 planned 72 items and completed 60 (say/do 83%; S15 was 62/69 = 90%). Every quality and flow signal that was already moving in S15-S17 moved again in the same direction. Nothing reversed. The one that changed character is time-to-recover: two squads' MTTR jumped (Platform 8h to 20h, Mobile 6h to 18h), tied to the two incidents in the window.

Department figures below are headcount-weighted (Ledger 7, Platform 6, Growth 8, Mobile 6 = 27), except counts, which are sums. Sources: `metrics/dora.json`, `metrics/flow.json`, `metrics/standards.json`, `quality/quality-signals.json`.

| Signal (dept) | S15 | S17 | S18 | Read |
|---|---|---|---|---|
| Say/do (completed / planned items) | 62/69 = 90% | 61/74 = 82% | 60/72 = 83% | Below the 85% O2-KR1 target; S18 is flat on S17, down 7 pts on S15 |
| Change failure rate | 10.9% | 14.8% | 17.6% | Above the 15% O2-KR2 target; +6.7 pts since S15 |
| Lead time (hours) | 43.0 | 53.0 | 58.4 | Above the 48h O2-KR3 target; Platform's 120h dominates |
| Cycle time (days) | 4.9 | 6.4 | 7.3 | Up every sprint |
| Escaped defects (sum) | 10 | 18 | 23 | More than doubled since S15 |
| Broken-main builds (sum) | 9 | 16 | 24 | Growth 11, Platform 6, Ledger 5, Mobile 2 |
| PRs merged without review (sum) | 3 | 9 | 13 | Growth 8, Ledger 4, Mobile 1, Platform 0 |

Per squad, S18 versus S15 (S17 in brackets where it matters):

| Squad | WIP avg / limit | Say/do | CFR | Lead time h | Cycle days | Escaped defects | Coverage | Review turnaround h | Unreviewed merges |
|---|---|---|---|---|---|---|---|---|---|
| Ledger | 9 / 6 (S15: 6 / 6) | 15/18 = 83% (S15 90%) | 22% (S15 8%) | 30 (S15 20) | 4.6 (S15 3.2) | 9 (S15 2) | 67% (S15 78%) | 14 (S15 6) | 4 (S15 0) |
| Platform | 9 / 5 (S15: 6 / 5) | 8/10 = 80% (S15 83%) | 13% (S15 12%) | 120 (S15 90) | 12.0 (S15 8.0) | 1 (S15 1) | 82% (S15 82%) | 30 (S15 20) | 0 |
| Growth | 17 / 8 (S15: 12 / 8) | 26/32 = 81% (S15 92%) | 19% (S15 14%) | 48 (S15 30) | 7.0 (S15 4.0) | 8 (S15 5) | 58% (S15 65%) | 6 (S15 4) | 8 (S15 3) |
| Mobile | 5 / 5 (S15: 4 / 5) | 11/12 = 92% (S15 92%) | 15% (S15 9%) | 44 (S15 40) | 6.0 (S15 5.0) | 5 (S15 2) | 80% (S15 80%) | 10 (S15 8) | 1 (S15 0) |

Quality-signal detail (S18): Ledger flaky-test rate 9% (S15 3%), mutation score 50% (S15 62%), suite 16 min; Growth flaky 14%, 11 broken-main builds; Platform pre-merge suite 52 min (S15 42); Mobile escaped defects 5, of which 3 are the INC-252 analytics-SDK crash (`escaped_defect_root_stage.mobile.note`). Ledger's 9 escaped defects by earliest catchable stage: unit_test 4, design_review 2, integration_test 2, requirements 1.

**Incidents in the window** (referenced, not re-postmortemed; that is `incident-review`):

| Incident | Date | Squad | Sev | Record quality | Effect in the metrics |
|---|---|---|---|---|---|
| INC-247 CI outage | 2026-08-25 | Platform | SEV-2 | Gaps: 4h10m, ~30 engineer-hours lost, Ledger and Growth releases slipped a day, auth-service-v2 lost a day. No runbook, no follow-up scheduled, 4 actions with no owner or date | Platform MTTR 8h to 20h; Platform broken-main builds 2 to 6 |
| INC-252 Mobile crash spike after 4.2.0 | 2026-08-27 | Mobile | SEV-2 (after the fact) | No post-mortem; Slack paste only. Crash rate 0.3% to 4.1%, found from user reports, not alerting | Mobile MTTR 6h to 18h; Mobile CFR 10% to 15%; 3 of 5 escaped defects |

INC-241 (Ledger, 2026-08-12) fell in S17, not S18. It is the reference-quality post-mortem; its follow-up review was held 2026-08-26 (inside the window) and closed. Its action 3 (partner-onboarding batch question, Priya Raman) is due 2026-09-04 and still in progress.

**Dates that moved** (`initiatives/unified-checkout.json`, status at-risk, external launch 2026-09-22):

| Milestone | Squad | Original due | Current due | Moved | Status / % |
|---|---|---|---|---|---|
| auth-service-v2 | Platform | 2026-08-14 | 2026-09-11 | +28 days (4 weeks) | in-progress, 70% |
| payment-intents-api | Ledger | 2026-09-04 | 2026-09-04 | 0, but blocked on auth-service-v2 reaching staging | blocked, 85% |
| checkout-ui | Mobile | 2026-09-15 | 2026-09-15 | 0, blocked on the payment-intents contract | blocked, 60% |
| experiment-wrapper | Growth | 2026-09-11 | 2026-09-18 | +7 days | in-progress, 40% |
| ga-cutover | All | 2026-09-22 | 2026-09-22 | 0 | not-started, needs a 48h soak |

Buffer between auth-service-v2 (09-11) and GA (09-22) is 6 working days (per the initiative file). The payment-intents-api date (09-04) cannot be met while auth-service-v2 is not in staging before 09-11.

**Decisions and how they played out.** ADR-018 (experiment-wrapper build vs buy) was proposed 2026-08-18 and is still `proposed`; the wrapper then slipped a week. ADR-017 (CI runner strategy) was proposed 2026-08-26, the day after INC-247, with no owner for the evaluation. The initiative's two open decisions (pull a Platform engineer off BAU or move launch to 2026-10-06; Growth freezes new funnel experiments for one sprint) are not recorded as decided.

## Went well

- Mobile held its shape for the fourth sprint: WIP 5 against a limit of 5, say/do 92% (11/12), coverage 80%, no unreviewed-merge pattern (1). It is the only squad inside its WIP limit and the only one with no real say/do decay. A stable, coherent squad scope is the repeatable part.
- Platform kept its engineering standards under pressure: coverage 82%, 0 unreviewed merges, release governance 100%, 1 escaped defect. Strong shift-left (all six checks "yes" in `quality/shift-left.json`) is the reason.
- INC-241's process worked as designed: actions 1 and 2 done and verified under a synthetic 10x load test, runbook updated next day, follow-up review held on the date set.
- Mobile rolled back 4.2.0 within hours of detecting the crash (09:15 report, rollback submitted 10:05, crash rate under 0.5% by 15:20). Response was quick; detection was the gap.
- Growth shipped more stories than any other squad (26) and kept review turnaround at 6h. Speed is real, but see below for what it costs.

## Went badly

- Growth is at 17 in-progress items against a limit of 8 (2.1x) and 17 against the S16 retro's "hard cap of 10". Cycle time 7.0 days (S15 4.0), context-switch index 4.4 (S15 3.2), 8 PRs merged without review, 11 broken-main builds, 14% flaky tests. Cost: the experiment-wrapper slipped to 09-18 and is the least complete critical-path item that Growth owns (40%).
- Ledger's quality has fallen for four sprints with no reversal: CFR 8% to 22%, coverage 78% to 67% (below the 75% expectation), escaped defects 2 to 9, review turnaround 6h to 14h (expectation 8h), unreviewed merges 0 to 4, release governance 95% to 80% (expectation 90%). REQ-201 (QA backfill) has been open since 2026-06-15, 11 weeks against a 6-week target, with 2 candidates at onsite and no offer.
- Platform's lead time hit 120h (S15 90h) and cycle time 12.0 days (S15 8.0), with 0.8 deploys per week. Its auth-service-v2 date slipped 4 weeks and Ledger, Mobile, and the launch sit behind it.
- INC-247 left no runbook, no scheduled follow-up, and 4 unowned actions; INC-252 left no post-mortem and no crash-rate alert. Two SEV-2s in one week, and both closed with the learning still unwritten.
- Detection from customers, not systems, twice: INC-247 was found from #eng-help reports (on-call started looking at 13:20, builds failing from ~12:40); INC-252 from user reports and store reviews.
- Department say/do is 83%, below the 85% KR target. All four squads except Mobile fell short.

## Root causes

1. **Ledger's quality fall: the QA seat is empty.** CFR is up, so escaped defects are up, because the squad stopped doing quality work before code is written, because the embedded QA engineer left in June and nobody replaced them, because the backfill (REQ-201) has stalled at onsite for 11 weeks and the interim merge coverage gate was never reinstated (`automated_quality_gate_blocks_merge: no`, `qa_or_test_engineer_in_story_kickoff: no`). Systemic cause: the QA function lived in one person, and there was no interim cover.
2. **Growth WIP: a stated cap with no mechanism.** WIP 17 against a cap of 10, because new Product requests are taken without displacing anything, because there is no visible board and no one whose job it is to check it, because Product asks land directly on the squad. The S16 retro itself named this ("needs a visible mechanism and someone checking it"), and the response was still a stated cap. Part of the cause is structural: the Growth squad holds acquisition, onboarding, and the experimentation platform (`org.json` cognitive_load: high).
3. **auth-service-v2 slipping unseen: Platform batches releases and nothing weekly watches cross-squad dates.** Lead time is 120h because Platform ships about once a week, because its pre-merge suite takes 52 minutes and releases are batched, so changes sit for days (initiative file, blocker text). The slip stayed quiet because `meetings.json` has no meeting that owns weekly cross-squad delivery tracking, and the weekly update (A4 below) lapsed. Systemic cause: a critical-path node sits in the squad with the slowest cadence, with no operating-rhythm check on it.

## Learned

- A retro action that states an outcome ("cap WIP at 10") without a mechanism and a checker does not change the number. Growth's WIP went the wrong way after the cap was set (14 to 15 to 17).
- Not holding a retro for a sprint (S17) means actions go two sprints unreviewed. All four S16 actions came due in that gap.
- A recurring "carried again" item is itself a finding: the tech-debt allocation item has now been carried through S15 and S16.
- Detection is the weak layer: both S18 incidents were found by users or colleagues, not alerts.

## Continuity — did we action the last retro?

Source: `mock-data/retros/2026-S16-retro.md`. Result: **0 of 4 landed, 0 partial, 4 not landed.** Evidence uses data current to 2026-09-01.

| Prior action | Owner | Landed? | Evidence |
|---|---|---|---|
| A1 Growth hard WIP cap of 10, visible board, mid-sprint requests displace something in writing (due 2026-08-14) | Dana Whitfield | **No** | Growth WIP avg 14 (S16), 15 (S17), 17 (S18) against the cap of 10 and the limit of 8. Context-switch index 3.6 to 4.1 to 4.4. Unreviewed merges 5 to 6 to 8. Experiment-wrapper slipped 09-11 to 09-18 because of Growth's WIP. |
| A2 Backfill Ledger QA engineer; interim, reinstate merge coverage gate (due 2026-08-28) | Priya Raman / Marc | **No** | REQ-201 still `open` (opened 2026-06-15, 11 weeks, 0 offers; supplementary source `hiring/pipeline.json`). `automated_quality_gate_blocks_merge` still "no" for Ledger. Coverage 75% (S16) to 71% to 67%; unreviewed merges 1 to 2 to 4. |
| A3 Platform: spike ephemeral CI runners and bring a recommendation (due 2026-08-21) | Tomás Guerrero | **No (stalled)** | No recommendation delivered by 08-21. ADR-017 was opened 2026-08-26 (5 days late), after INC-247, listing two options with no recommendation and "No owner assigned to run the evaluation". Decision needed by 2026-10-15; blocks the GitFlow CI renewal (notice 2026-11-02). |
| A4 Tomás: weekly 5-line cross-squad delivery update; raise date risk the day it is known (ongoing) | Tomás Guerrero | **No** | The record holds no update artefact. auth-service-v2 moved from "a week behind" (S16) to 4 weeks behind (09-11 vs 08-14) and the experiment-wrapper slip is visible only in the initiative file. `meetings.json` still lists no meeting that tracks cross-squad delivery. This row is judged from absence of evidence; confirm with Tomás. |
| Carried from S15: define a department tech-debt allocation target | none named | **Partial** | A 20% target now exists in `planning/capacity.json` (`debt_allocation_target_pct: 20`) and `quality/tech-debt.json`. Actual last quarter is 13% (Ledger 9, Platform 25, Growth 5, Mobile 15), with no mechanism that moves it. The date the target was set is not in the data. |

> The same failure pattern repeats across all four: an owner and date, but no mechanism and no check. That, not any single action, is the finding.

## Actions

| # | Action | Owner | Due | Checkable by |
|---|--------|-------|-----|--------------|
| A1 | Decide the two open Unified Checkout asks: pull one Platform engineer onto auth-service-v2 or move launch to 2026-10-06; and freeze new Growth funnel experiments for one sprint. Record the decision in the initiative file. | Marc Gardiner (with VP Engineering) | 2026-09-03 | `initiatives/unified-checkout.json` asks resolved; `flow-audit` critical-path view shows auth-service-v2 date held |
| A2 | Growth: put the WIP board in view with a written "this displaces that" rule for every mid-sprint request, and name who checks it daily. Target WIP avg at or under 10 by the next sprint's end. | Dana Whitfield | 2026-09-04 (board), 2026-09-11 (WIP at or under 10) | `flow-audit`: Growth `wip_avg` at or under 10 in the next sprint of `metrics/flow.json` |
| A3 | Ledger: reinstate the merge coverage gate now as interim cover (do not wait for the hire); decide offer or interim contractor for the two REQ-201 onsite candidates. | Priya Raman (gate); Marc (hire decision) | 2026-09-04 (gate), 2026-09-11 (hire decision) | `quality-review`: `automated_quality_gate_blocks_merge` = yes, unreviewed merges = 0, coverage trending up from 67%; `hiring-kit`: REQ-201 offer stage above 0 |
| A4 | Start a weekly cross-squad delivery-risk review owned by a named person with a date table; first one this week. It replaces the lapsed update. | Marc (set up); Tomás Guerrero (reports Platform dates) | 2026-09-03 | `operating-rhythm`: a meeting exists that owns cross-squad delivery tracking; `ops-calendar` shows it recurring |
| A5 | Mobile: write the INC-252 post-mortem (timeline, root cause for the synchronous analytics-SDK init, decision on the SDK), add a crash-rate alert and a device-matrix gate before release. | Kai Nakamura | 2026-09-04 | `incident-review`: INC-252 moves from "no post-mortem" to a scored record with owned actions |
| A6 | Platform: give INC-247's four actions named owners and dates, write the CI runbook, schedule the follow-up review. | Tomás Guerrero | 2026-09-04 | `incident-review`: INC-247 actions each have owner and due; runbook field is populated |
| A7 | Assign an owner and a decision date for ADR-017 (CI runners) with a recommendation; assign an owner for ADR-018 (experiment wrapper, needed by 2026-09-10). | Marc (assign); Tomás (ADR-017); Dana (ADR-018) | 2026-09-04 (owners), 2026-09-10 (ADR-018 decided) | `architecture-decision`: ADR-018 status no longer `proposed`; ADR-017 has an owner |
| A8 | Hold a retro every fortnight, including the next one, so actions are reviewed within a sprint of coming due. | Marc | 2026-09-11 (next retro) | `operating-rhythm`: a retro on file for each completed sprint in `mock-data/retros/` |

## Feeds forward

| To | Item |
|---|---|
| `risk-scan` | RISK-01 (auth-service-v2 slips again) is now four weeks behind; payment-intents-api's 09-04 due date is not achievable. Add a dependency-date risk for the stacked chain (payment-intents-api, checkout-ui, experiment-wrapper) against the 09-22 external commitment. RISK-02 (Ledger CFR during launch week) has moved from 16% (S17) to 22% (S18). New: "customer-found incidents" (no crash-rate alerting on Mobile; CI runner disk had no alerting). |
| `one-on-one-kit` | Dana Whitfield: WIP mechanism and refusing unfunded Product asks (second retro in a row). Priya Raman: Ledger quality ownership while the QA seat is empty. Tomás Guerrero: cross-squad communication and incident follow-through (A4 lapsed; INC-247 actions unowned). Kai Nakamura: closing out incidents (INC-252 write-up promised for the week of 08-28). |
| `okr-review` | O2-KR1 say/do at 83% (target 85%), O2-KR2 CFR at 17.6% (target 15%), O2-KR3 lead time at 58.4h (target 48h): all three are behind, none is recovering. Confidence on O1-KR1 (Unified Checkout, status at-risk) should fall unless A1 is decided. |

## Single most important learning

Stating a target is not the same as changing the system: every one of the four S16 actions had an owner and a date, none had a mechanism or a check, and none landed.

## The one action that matters most

A1: decide the Unified Checkout asks by 2026-09-03. The 2026-09-22 external launch depends on auth-service-v2 holding 2026-09-11, and the other 7 actions only help if this one is made first.
