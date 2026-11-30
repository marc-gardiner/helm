# Incident Review — Escalations — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: private
Sources: `incidents.escalations`, `policies.incident`, `incidents.reviews`, `work.tickets`, `alerts.rules`, `org.ownership-claims`, `incidents.oncall-rota`, `people.leave`, `people.names`, `calendar.business-events`

## Summary
- **Main finding:** The escalation policy mostly holds (one breach of each rule), but the department does not finish what its reviews decide: 3 review actions are stale and 3 were never ticketed, and one never-tracked action (a mobile crash-rate alert) is exactly the gap that let INC-252 be found from store reviews.
- **Headline numbers:** escalations — 13 (`incidents.escalations`); P1 pickup breaches — 1, ESC-107 (`policies.incident`); review actions stale — 3, never tracked — 3 (`incidents.reviews`, `work.tickets`); unrouted alerts — 1, AL-07 (`alerts.rules`); on-call weeks with the person on call on leave — 1 (`people.leave`).
- **Decisions asked for:** who owns `experimentation-platform` alerts (Growth or Platform) — Marc with the Growth and Platform leads, by 2026-09-08; who covers Platform primary on call 2026-09-09 to 2026-09-11 — Platform lead, by 2026-09-04.
- **Open questions:** why ESC-107 (SEV-1, 04:25 UTC) took 2.25 h to pick up — was the page delivered? — Platform lead.

Scope: `escalations` (phases 5–11; post-mortem scoring is in the full run). Figures from `python scripts/escalation-stats.py`. No world-model snapshot in `<output_dir>`: alert ownership is read from `org.ownership-claims` only ("no snapshot").

## Escalation compliance

| Key | Team | Priority | Broken | Figure vs limit |
|---|---|---|---|---|
| ESC-107 | platform | P1 / SEV-1 | Pickup over SLA; later than the SEV-1 trigger | 2.25 h vs 1 h (trigger 30 min) |
| ESC-105 | mobile | P2 | Update gap over the interval | 40.0 h vs 24 h |
| ESC-110 | mobile | P2 | No incident channel | channel required for P2 |

One escalation breaks each rule; the rest meet the policy. ESC-104 is INC-241 and ESC-111 is INC-252 (linked), so they are not counted again as incidents. ESC-113 is still open.

## Action follow-through

| Review | Action | Ticket | Status |
|---|---|---|---|
| REV-01 | Raise consumer autoscaling max and load-test it | LED-110 | done |
| REV-01 | Alert when consumers sit at max for 5+ minutes | LED-111 | done |
| REV-01 | Batch-pattern question in partner onboarding | LED-112 | open |
| REV-02 | Idempotency key on the settlement retry path | LED-103 | **stale** |
| REV-02 | Daily settlement reconciliation alert | no ticket | **never tracked** |
| REV-02 | Contract test for the refund API | LED-104 | done |
| REV-03 | Patch the v1 token refresh edge case | PLT-202 | done |
| REV-03 | Move clients to the auth-service-v2 refresh flow | PLT-205 | open |
| REV-03 | Runbook for auth refresh failures | no ticket | **never tracked** |
| REV-03 | Monitor password reset email delivery | PLT-206 | **stale** |
| REV-04 | Device matrix test for push notifications | MOB-402 | open |
| REV-04 | Alert on crash rate after each release | no ticket | **never tracked** |
| REV-04 | 10 percent staged rollout as the default | MOB-403 | **stale** |

Done 4 · open 3 · stale 3 · never tracked 3. REV-04's two unfinished actions (crash-rate alert, 10% staged rollout) are the two things that would have caught INC-252: it rolled to 50% and was found from user reports.

## Alert routing

| Alert | Service | Owner · route | 30-day fires / actioned | Ownership claims | Finding |
|---|---|---|---|---|---|
| AL-07 | data-warehouse-and-pipelines | none · none | 12 / 0 | agreed: growth | **Unrouted.** Draft: route to the Growth on-call |
| AL-06 | experimentation-platform | growth · chat | 88 / 1 | **conflict** (repo page growth, data-flow diagram platform) | **Noisy.** Retune or delete; settle the owner first |
| AL-08 | experimentation-platform | growth · chat | 31 / 3 | **conflict** (same) | Owner unsettled |

Every other alert is routed and its owner matches the claims. No source holds a mobile crash-rate alert (see REV-04 above).

## Escalation path

| Severity | Policy path | Within | Escalations | Picked up later than the trigger |
|---|---|---|---|---|
| SEV-1 | on-call primary → squad lead → director | 30 min | 1 | ESC-107 |
| SEV-2 | on-call primary → squad lead | 60 min | 4 | none |
| SEV-3 | owning squad queue | 480 min | 8 | none |

The rota's path is primary → secondary (15 min) → squad lead (30 min) → director, so a SEV-1 reaches the director only after 30 minutes: later than the policy's 30. The rota needs a SEV-1 shortcut straight to the director.

## On-call cover vs leave

| Week of | Squad | Finding |
|---|---|---|
| 2026-09-08 | platform | Primary `lee-park` is on leave 2026-09-09 to 2026-09-11 |
| 2026-09-15 | — | Unassigned: no squad, inside the 2026-09-14 → 2026-09-27 freeze |
| every week | growth | Pool of 2 (below 4) all 4 weeks |

The release freeze (2026-09-14 to 2026-09-27, from `calendar.business-events`) touches three rota weeks: 2026-09-08, 2026-09-15 and 2026-09-22.

12 pool-weeks fall below 4 available responders across the window, mostly from freeze leave (Ledger, Mobile, Platform at 3, Mobile at 2 in the week of 2026-09-15) and Growth's two-person pool.

## Cuts by issue type and team

| Type | Count | Median pickup h | Median resolve h | Breaches |
|---|---|---|---|---|
| bug | 6 | 0.75 | 17.33 | 1 |
| integration | 3 | 2.0 | 62.0 | 1 |
| performance | 2 | 1.33 | 22.25 | 0 |
| data | 1 | 1.5 | 78.0 | 0 |
| outage | 1 | 2.25 | 7.08 | 1 |

| Team | Count | Median pickup h | Median resolve h | Breaches |
|---|---|---|---|---|
| ledger | 5 | 1.0 | 29.67 | 0 |
| platform | 4 | 2.12 | 25.67 | 1 |
| mobile | 4 | 1.5 | 36.0 | 2 |

Integration escalations are slow to resolve (median 62 h: they wait on a third party); Mobile carries 2 of the 3 policy breaches.

## Chase list

| # | Action | Owner | Marc asks | By |
|---|---|---|---|---|
| 1 | Raise tickets (drafts) for the 3 never-tracked actions, crash-rate alert first | kai-nakamura, priya-raman, tomas-guerrero | each squad lead | 2026-09-04 |
| 2 | Cover Platform primary on call 2026-09-09 to 2026-09-11 | tomas-guerrero | tomas-guerrero | 2026-09-04 |
| 3 | Assign the week of 2026-09-15 (freeze) | Marc | — | 2026-09-02 |
| 4 | Settle `experimentation-platform` ownership, then retune AL-06 | dana-whitfield, tomas-guerrero | both | 2026-09-08 |
| 5 | Route AL-07 to Growth (draft route) | dana-whitfield | dana-whitfield | 2026-09-08 |
| 6 | Find out why ESC-107's SEV-1 page took 2.25 h; add a SEV-1 → director shortcut to the rota | tomas-guerrero | tomas-guerrero | 2026-09-11 |
| 7 | Revive or close the 3 stale actions (LED-103, PLT-206, MOB-403) | squad leads | each lead | 2026-09-11 |

Most important follow-up: #1. The cheapest incident to prevent is one a review already named; three of those have no ticket at all.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| escalations.count | Escalations in the 90 days | 13 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.count` |
| escalations.open | Escalations still open | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.open` |
| escalations.pickup-breaches | Pickups over SLA | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.pickup-breaches` |
| escalations.pickup-breach-keys | Which | ESC-107 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.pickup-breach-keys` |
| escalations.p1-pickup-breaches | P1 pickups over SLA | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.p1-pickup-breaches` |
| escalations.ESC-107.pickup-hours | ESC-107 pickup hours | 2.25 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.ESC-107.pickup-hours` |
| policy.pickup-sla-hours.P1 | P1 pickup SLA hours | 1 | `policies.incident` | `python scripts/load-source.py policies.incident --get pickup_sla_hours.P1` |
| escalations.update-gap-breaches | Update gaps over the interval | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.update-gap-breaches` |
| escalations.update-gap-keys | Which | ESC-105 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.update-gap-keys` |
| escalations.ESC-105.longest-update-gap-hours | ESC-105 longest gap hours | 40.0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.ESC-105.longest-update-gap-hours` |
| policy.update-interval-hours.P2 | P2 update interval hours | 24 | `policies.incident` | `python scripts/load-source.py policies.incident --get update_interval_hours.P2` |
| escalations.no-channel | Escalations missing a required channel | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.no-channel` |
| escalations.no-channel-keys | Which | ESC-110 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.no-channel-keys` |
| escalations.trigger-misses | Pickups later than the severity trigger | 1 | `policies.incident` | `python scripts/escalation-stats.py --fact escalations.trigger-misses` |
| escalations.severity.SEV-1 | SEV-1 escalations | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.severity.SEV-1` |
| escalations.severity.SEV-2 | SEV-2 escalations | 4 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.severity.SEV-2` |
| escalations.severity.SEV-3 | SEV-3 escalations | 8 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.severity.SEV-3` |
| reviews.actions | Review actions | 13 | `incidents.reviews` | `python scripts/escalation-stats.py --fact reviews.actions` |
| reviews.actions-done | Done | 4 | `work.tickets` | `python scripts/escalation-stats.py --fact reviews.actions-done` |
| reviews.actions-open | Open | 3 | `work.tickets` | `python scripts/escalation-stats.py --fact reviews.actions-open` |
| reviews.actions-stale | Stale (30+ days without an update) | 3 | `work.tickets` | `python scripts/escalation-stats.py --fact reviews.actions-stale` |
| reviews.actions-stale-list | Which | LED-103, PLT-206, MOB-403 | `work.tickets` | `python scripts/escalation-stats.py --fact reviews.actions-stale-list` |
| reviews.actions-never-tracked | Never tracked (no ticket) | 3 | `incidents.reviews` | `python scripts/escalation-stats.py --fact reviews.actions-never-tracked` |
| reviews.actions-never-tracked-list | Which | REV-02#2, REV-03#3, REV-04#2 | `incidents.reviews` | `python scripts/escalation-stats.py --fact reviews.actions-never-tracked-list` |
| alerts.count | Alert rules | 9 | `alerts.rules` | `python scripts/escalation-stats.py --fact alerts.count` |
| alerts.unrouted | Unrouted alerts | 1 | `alerts.rules` | `python scripts/escalation-stats.py --fact alerts.unrouted` |
| alerts.unrouted-ids | Which | AL-07 | `alerts.rules` | `python scripts/escalation-stats.py --fact alerts.unrouted-ids` |
| alerts.noisy | Noisy alerts | 1 | `alerts.rules` | `python scripts/escalation-stats.py --fact alerts.noisy` |
| alerts.noisy-ids | Which | AL-06 | `alerts.rules` | `python scripts/escalation-stats.py --fact alerts.noisy-ids` |
| alerts.owner-conflict-ids | Alerts whose service owner is in conflict | AL-06, AL-08 | `org.ownership-claims` | `python scripts/escalation-stats.py --fact alerts.owner-conflict-ids` |
| oncall.leave-clashes | Rota weeks with the on-call person on leave | 1 | `people.leave` | `python scripts/escalation-stats.py --fact oncall.leave-clashes` |
| oncall.leave-clash-weeks | Which | 2026-09-08 platform primary | `people.leave` | `python scripts/escalation-stats.py --fact oncall.leave-clash-weeks` |
| oncall.freeze-window | Release freeze | 2026-09-14 to 2026-09-27 | `calendar.business-events` | `python scripts/escalation-stats.py --fact oncall.freeze-window` |
| oncall.freeze-weeks | Rota weeks with a day inside the freeze | 2026-09-08, 2026-09-15, 2026-09-22 | `calendar.business-events` | `python scripts/escalation-stats.py --fact oncall.freeze-weeks` |
| oncall.unassigned-weeks | Unassigned rota weeks | 2026-09-15 | `incidents.oncall-rota` | `python scripts/escalation-stats.py --fact oncall.unassigned-weeks` |
| oncall.short-pool-weeks | Pool-weeks under 4 available | 12 | `incidents.oncall-rota` | `python scripts/escalation-stats.py --fact oncall.short-pool-weeks` |
| escalations.by-type.bug | Bug escalations | 6 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.bug` |
| escalations.by-type.bug.median-resolve-hours | Bug median resolve h | 17.33 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.bug.median-resolve-hours` |
| escalations.by-type.integration | Integration escalations | 3 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.integration` |
| escalations.by-type.integration.median-resolve-hours | Integration median resolve h | 62.0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.integration.median-resolve-hours` |
| escalations.by-type.integration.median-pickup-hours | Integration median pickup h | 2.0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.integration.median-pickup-hours` |
| escalations.by-type.bug.median-pickup-hours | Bug median pickup h | 0.75 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.bug.median-pickup-hours` |
| escalations.by-type.performance | Performance escalations | 2 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.performance` |
| escalations.by-type.performance.median-pickup-hours | Performance median pickup h | 1.33 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.performance.median-pickup-hours` |
| escalations.by-type.performance.median-resolve-hours | Performance median resolve h | 22.25 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.performance.median-resolve-hours` |
| escalations.by-type.data.median-resolve-hours | Data median resolve h | 78.0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.data.median-resolve-hours` |
| escalations.by-type.outage.median-resolve-hours | Outage median resolve h | 7.08 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.outage.median-resolve-hours` |
| escalations.by-team.ledger.median-resolve-hours | Ledger median resolve h | 29.67 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.ledger.median-resolve-hours` |
| escalations.by-team.platform.median-pickup-hours | Platform median pickup h | 2.12 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.platform.median-pickup-hours` |
| escalations.by-team.platform.median-resolve-hours | Platform median resolve h | 25.67 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.platform.median-resolve-hours` |
| escalations.by-team.mobile.median-resolve-hours | Mobile median resolve h | 36.0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.mobile.median-resolve-hours` |
| escalations.by-team.mobile.breaches | Mobile policy breaches | 2 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.mobile.breaches` |
| escalations.by-team.platform.breaches | Platform policy breaches | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.platform.breaches` |
| escalations.by-type.bug.breaches | type bug breaches | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.bug.breaches` |
| escalations.by-type.data | type data | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.data` |
| escalations.by-type.data.median-pickup-hours | type data median-pickup-hours | 1.5 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.data.median-pickup-hours` |
| escalations.by-type.data.breaches | type data breaches | 0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.data.breaches` |
| escalations.by-type.integration.breaches | type integration breaches | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.integration.breaches` |
| escalations.by-type.outage | type outage | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.outage` |
| escalations.by-type.outage.median-pickup-hours | type outage median-pickup-hours | 2.25 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.outage.median-pickup-hours` |
| escalations.by-type.outage.breaches | type outage breaches | 1 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.outage.breaches` |
| escalations.by-type.performance.breaches | type performance breaches | 0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-type.performance.breaches` |
| escalations.by-team.ledger | team ledger | 5 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.ledger` |
| escalations.by-team.ledger.median-pickup-hours | team ledger median-pickup-hours | 1.0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.ledger.median-pickup-hours` |
| escalations.by-team.ledger.breaches | team ledger breaches | 0 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.ledger.breaches` |
| escalations.by-team.mobile | team mobile | 4 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.mobile` |
| escalations.by-team.mobile.median-pickup-hours | team mobile median-pickup-hours | 1.5 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.mobile.median-pickup-hours` |
| escalations.by-team.platform | team platform | 4 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.by-team.platform` |
