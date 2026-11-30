# Exec brief — last 30 days — audience: manager

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `incidents.escalations`, `support.tickets`, `okrs`, `vendors.vendors`, `work.tickets`, `org`, `incidents.oncall-rota`, `risks.register`

## Summary
- **Main finding:** urgent customer problems took about a quarter of last sprint's finished work, and the checkout launch on 2026-09-22 still hinges on one shared sign-in piece; the quick wins are cheap and the September contract deadlines are the money decisions.
- **Headline numbers:** 7 top-priority escalations in 30 days, 3 of them the most severe (`incidents.escalations`); 27% of last sprint's finished work went to escalations (`work.tickets`); 342 support tickets open, 3 problem areas rising (`support.tickets`); 6 of 8 key results at risk or behind (`okrs`); 3 contract notice deadlines by 2026-09-11 (`vendors.vendors`).
- **Decisions asked for:** approve ring-fencing one Platform engineer for the sign-in work (you, by 2026-09-08); air cover to fill the payments team's open QA role ahead of the headcount cycle (you, this month).
- **Open questions:** none.

## Top themes
- **Escalations pulled teams off plan.** 7 in 30 days (Ledger 3, Platform 2, Mobile 2), 1 still open. The payments team's release failure rate has nearly tripled as its test coverage fell, and its QA role is still unfilled. *Ask: see the payments risk below.*
- **Customer pain is rising in three places:** delayed payment confirmations, login and password-reset failures, and a slow dashboard. The first two are partly fixed by work in flight; the slow dashboard is fixed by nothing. *Ask: back the dashboard fix as a quick win (below).*
- **The quarter's plan is under strain.** 6 of 8 key results are at risk or behind; the headline one, the new checkout, depends on a sign-in component that is behind. *Ask: the ring-fence below.*

## Quick wins
- **Three small support fixes nobody has scheduled:** the slow dashboard, a wrong tax line on invoices, and minor display issues. Each is small. *No action needed: I am taking them to Product for ranking.*
- **Contract notices:** CrashScope 2026-09-10, Datawatch 2026-09-11, FeatureGate 2026-09-11. Datawatch is under half used; cutting seats before its notice date saves money at no risk. *No action needed: decision is mine, on 2026-09-11.*

## Risks

| Risk | Why it matters to you | What is being done | Ask |
|---|---|---|---|
| Checkout launch slips past 2026-09-22 | the launch is promised to customers | proposal to ring-fence one Platform engineer and ship this work daily, not yet approved; early warning if the sign-in work is not 90% done by 2026-09-08 | approve the ring-fence by 2026-09-08 |
| A payments failure during launch week | payment confidence, refunds, support load | nothing in place yet: coverage still falling, QA role unfilled | air cover to fill the QA role now |
| Thin on-call cover on Growth | one person out leaves the team without cover | accepted for now; two more engineers cross-trained in Q4 | no action needed |

3 risks are open in the register.

## Capacity
In the last sprint (2026-S18), 27% of finished work went to escalations: Mobile 63%, Platform 27%, Ledger 19%, Growth 0%. Mobile's planned work was mostly displaced by the app-crash recovery.

## Stressors
- 4 pieces of work are stuck (more than 10 days in one status).
- The on-call week of 2026-09-15 has no team assigned.
- The Growth on-call pool is too small to be healthy.

A branded deck is made from this Markdown in the company workspace with its brand skill; Helm does not make it.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| mgr.window | the 30-day window | 2026-08-03 to 2026-09-01 | `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.window` |
| mgr.escalations | escalations opened in the window | 7 | `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.escalations` |
| mgr.escalations-p1 | of which P1 | 3 | `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.escalations-p1` |
| mgr.escalations-by-team | escalations by team | ledger 3, platform 2, mobile 2 | `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.escalations-by-team` |
| mgr.escalations-open | escalations still open | 1 | `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.escalations-open` |
| mgr.support-open | support tickets open | 342 | `support.tickets` | `python scripts/manager-insights.py --fact mgr.support-open` |
| mgr.support-rising | rising support clusters | TICK-PAY-01, TICK-AUTH-01, TICK-PERF-01 | `support.tickets` | `python scripts/manager-insights.py --fact mgr.support-rising` |
| mgr.quick-wins | small, unaddressed support clusters | TICK-PERF-01, TICK-BILL-01, TICK-UI-01 | `support.tickets` | `python scripts/manager-insights.py --fact mgr.quick-wins` |
| mgr.krs-at-risk-or-behind | key results at risk or behind | 6 | `okrs` | `python scripts/manager-insights.py --fact mgr.krs-at-risk-or-behind` |
| mgr.risks-open | open risks in the register | 3 | `risks.register` | `python scripts/manager-insights.py --fact mgr.risks-open` |
| mgr.vendor-notices | contract notice deadlines in the next 30 days | CrashScope 2026-09-10, Datawatch 2026-09-11, FeatureGate 2026-09-11 | `vendors.vendors` | `python scripts/manager-insights.py --fact mgr.vendor-notices` |
| mgr.last-sprint | last finished sprint | 2026-S18 | `org` | `python scripts/manager-insights.py --fact mgr.last-sprint` |
| mgr.escalation-share | share of last sprint's done points that escalations took | 27 | `work.tickets`, `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.escalation-share` |
| mgr.escalation-share-by-team | the same, per team | ledger 19%, platform 27%, growth 0%, mobile 63% | `work.tickets`, `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.escalation-share-by-team` |
| mgr.stuck-tickets | tickets over 10 days in one status | 4 | `work.tickets` | `python scripts/manager-insights.py --fact mgr.stuck-tickets` |
| mgr.oncall-unassigned-weeks | on-call weeks with no team | 2026-09-15 | `incidents.oncall-rota` | `python scripts/manager-insights.py --fact mgr.oncall-unassigned-weeks` |
| mgr.oncall-thin-pools | on-call pools not healthy | growth | `incidents.oncall-rota` | `python scripts/manager-insights.py --fact mgr.oncall-thin-pools` |
