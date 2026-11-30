# Ops calendar — as of 2026-09-01 — horizon 90 days

Config: example · As of: 2026-09-01 · Tier: private
Sources: `calendar.business-events`, `calendar.events`, `vendors.vendors`, `initiatives`, `incidents.oncall-rota`, `finops.commitments`, `security.posture`, `quality.adr-log`, `credentials.expiry`, `commitments.todo`, `people.leave`, `people.dates`

## Summary
- **Main finding:** 2026-09-10 to 2026-09-15 is the crunch: three vendor notice deadlines, the ADR-018 decision, auth-service-v2's due date and the FY27 kickoff land in four working days, with the freeze starting 2026-09-14 and no squad on call from 2026-09-15.
- **Headline numbers:** 56 dated items in 90 days (all sources); 1 credential expiring, CRED-02 in 48 days (`credentials.expiry`); 12 TODO due dates (`commitments.todo`); 1 work anniversary and 1 birthday for the shout-out draft (`people.dates`); 1 unassigned on-call week (`incidents.oncall-rota`).
- **Decisions asked for:** Marc — Datawatch seat count by 2026-09-11 (auto-renews at 250 seats); Marc with the leads — which squad takes the on-call week of 2026-09-15, by 2026-09-04 (`T-002`).
- **Open questions:** Ledger lead — who rotates CRED-02 while the Ledger lead is on leave 2026-09-28 to 2026-10-02?

## Forward calendar

56 items from `scripts/ops-dates.py` (vendor and initiative items merged into the business event on the same day), plus 1 from `security.posture` text.

| Date | Event | Type | Owner | What Helm must prepare |
|---|---|---|---|---|
| 2026-09-01 | CrashScope renewal call | meeting | Mobile lead | crash-rate alerting as a renewal condition |
| 2026-09-02 | Unified Checkout go/no-go prep | meeting | pm-lee | go/no-go criteria (`T-003`) |
| 2026-09-03 | Interview debrief + interview: senior QA engineer | meeting | Marc | — |
| 2026-09-03 | Pricing-revamp scoping | meeting | pm-lee | — |
| 2026-09-03 | SOC 2 exception check-in | meeting | Marc | control evidence (`T-012`) |
| 2026-09-04 | `T-002` due: assign a squad to the on-call week of 2026-09-15 | commitment | Marc | rota proposal |
| 2026-09-04 | Unified Checkout: payment-intents-api due (blocked) | delivery | ledger | blocked on auth-service-v2 |
| 2026-09-08 | Mid-year performance review cycle opens (+ kickoff meeting) | people | Marc | calibration prep |
| 2026-09-08 | Datawatch renewal decision | meeting | Marc | seat-count recommendation |
| 2026-09-09 | lee-park (platform) on vacation to 2026-09-11 | leave | — | Platform on-call cover that week |
| 2026-09-10 | ADR-018 decision needed (+ decision meeting); `T-006` due | governance | Marc | build-vs-buy options |
| 2026-09-10 | CrashScope notice deadline; `T-022` due | vendor | Mobile lead | renewal condition |
| 2026-09-11 | Datawatch notice deadline; `T-001` due | vendor | Platform lead | cut 250 -> 120 seats |
| 2026-09-11 | FeatureGate notice deadline | vendor | Growth lead | confirm straight renewal |
| 2026-09-11 | Unified Checkout: auth-service-v2 due (in progress) | delivery | platform | the launch trigger date |
| 2026-09-14 | Release freeze to 2026-09-27; `T-010` due | delivery | Marc | — |
| 2026-09-14 | carl-ericsson, rosa-iglesias, yuki-sato on leave (into the freeze) | leave | — | capacity in the freeze |
| 2026-09-15 | FY27 planning kickoff; `T-003`, `T-019` due | planning | Marc | capacity model, tech-debt share, headcount ask |
| 2026-09-15 | Unified Checkout: checkout-ui due (blocked) | delivery | mobile | — |
| 2026-09-15 | On-call week of 2026-09-15 has no squad | operations | Marc | see `T-002` |
| 2026-09-16 | nora-hale (ledger) on personal leave | leave | — | — |
| 2026-09-18 | `T-020` due; Unified Checkout: experiment-wrapper due | delivery | growth | third Growth on-call responder |
| 2026-09-21 | bea-santos (mobile) on vacation to 2026-09-25 | leave | — | — |
| 2026-09-21 | lee-park 5-year work anniversary | people | Marc | shout-out draft |
| 2026-09-22 | Unified Checkout GA (+ ga-cutover) | delivery | Marc | go/no-go on 2026-09-15 |
| 2026-09-24 | owen-blake (platform) on training to 2026-09-25 | leave | — | — |
| 2026-09-28 | priya-raman (ledger) on vacation to 2026-10-02 | leave | — | Ledger escalation cover |
| 2026-09-30 | FY27 budget deadline; Savings Plan re-up; search-cluster RI; `T-004`, `T-005`, `T-013` due | financial | Marc | budget pack |
| 2026-10-01 | SOC 2 remediation plan due (`security.posture`); `T-012` due | governance | Marc | remediation evidence |
| 2026-10-05 | mia-toivonen (ledger) on vacation to 2026-10-09 | leave | — | — |
| 2026-10-06 | Q4 Quarterly Business Review | governance | VP | Q3 scorecard |
| 2026-10-14 | devi-menon birthday | people | Marc | shout-out draft |
| 2026-10-15 | Q4 Board meeting; ADR-017 decision needed | governance | CTO / Marc | board brief |
| 2026-10-19 | `CRED-02` payment gateway settlement API token expires | credential | ledger | rotate by 2026-10-05 |
| 2026-11-02 | GitFlow CI notice deadline | vendor | Platform lead | runner evaluation first |
| 2026-11-13 | Company all-hands | people | Marc | engineering segment |
| 2026-11-16 | DesignHub notice deadline (auto-renews) | vendor | — | utilisation check |

## Decision windows (act before the date)

| By | Decision | Recommendation on file | Cost of missing it |
|---|---|---|---|
| 2026-09-10 | CrashScope renewal | make crash-rate alerting a condition | renews without the alert INC-252 needed |
| 2026-09-11 | Datawatch seat count | cut 250 -> 120 seats | auto-renews at 250, about $60k/yr |
| 2026-09-11 | FeatureGate renewal | straight renewal | rolls over silently 2026-09-25 |
| 2026-09-30 | Savings Plan re-up | 3-year, 70% coverage | about +$25k/month on-demand |
| 2026-11-16 | DesignHub renewal | none on file | auto-renews |

## Credentials expiring

| Expires | Id | System | Kind | Owner team | Days left | Rotate by |
|---|---|---|---|---|---|---|
| 2026-10-19 | CRED-02 | Payment gateway settlement API | api-token | ledger | 48 | 2026-10-05 |

`CRED-04` (GitFlow CI app token, 2026-12-14) is just outside the window.

## Commitments due

12 open TODO items fall due in the window; the earliest is `T-002` (todo.md:7, 2026-09-04) and the latest `T-012` (todo.md:17, 2026-10-01). Nine of them land on 2026-09-10 to 2026-09-15 or on 2026-09-30, the two collision weeks.

## People dates

1 work anniversary and 1 birthday in the window. The shout-out draft is `<output_dir>/shout-outs-2026-09-01.md` (sample: `tests/baseline/ops-calendar-shout-outs.md`): a draft file only, not posted or sent.

## Collisions

- **Week of 2026-09-07:** three vendor notices, ADR-018 and auth-service-v2's due date. Call: Marc takes Datawatch and ADR-018; the Growth lead confirms FeatureGate; the Mobile lead takes CrashScope.
- **Week of 2026-09-14:** freeze, FY27 kickoff, go/no-go and an unassigned on-call week. Call: settle the rota by 2026-09-04 so the week starts staffed.
- **2026-09-30:** budget, Savings Plan and three TODO items. Call: the headcount ask goes first; the Savings Plan recommendation is already written.

## Prep checklist — next 3 highest-stakes events

### Unified Checkout go/no-go — 2026-09-15
- [ ] Criteria agreed with pm-lee (`T-003`) — Marc
- [ ] auth-service-v2 status on 2026-09-11 — Platform lead

### FY27 planning kickoff — 2026-09-15
- [ ] Capacity model and tech-debt share (`T-019`) — Marc
- [ ] Headcount ask draft (`T-004`) — Marc

### FY27 budget submission — 2026-09-30
- [ ] Savings Plan recommendation (`T-005`) — Marc
- [ ] Pen test budget line (`T-013`) — Marc

Most time-sensitive: the on-call week of 2026-09-15 needs a squad by 2026-09-04.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| ops.items-in-window.90d | Dated items in 90 days | 56 | all sources | `python scripts/ops-dates.py --horizon 90 --fact ops.items-in-window.90d` |
| ops.credentials-in-window.90d | Credentials expiring in 90 days | 1 | `credentials.expiry` | `python scripts/ops-dates.py --horizon 90 --fact ops.credentials-in-window.90d` |
| ops.credential-days-left.CRED-02 | Days until CRED-02 expires | 48 | `credentials.expiry` | `python scripts/ops-dates.py --horizon 90 --fact ops.credential-days-left.CRED-02` |
| ops.todo-due-in-window.90d | TODO items due in 90 days | 12 | `commitments.todo` | `python scripts/ops-dates.py --horizon 90 --fact ops.todo-due-in-window.90d` |
| ops.anniversaries-in-window.90d | Work anniversaries in 90 days | 1 | `people.dates` | `python scripts/ops-dates.py --horizon 90 --fact ops.anniversaries-in-window.90d` |
| ops.birthdays-in-window.90d | Birthdays in 90 days | 1 | `people.dates` | `python scripts/ops-dates.py --horizon 90 --fact ops.birthdays-in-window.90d` |
| ops.unassigned-oncall-weeks.90d | On-call weeks with no squad | 1 | `incidents.oncall-rota` | `python scripts/ops-dates.py --horizon 90 --fact ops.unassigned-oncall-weeks.90d` |
