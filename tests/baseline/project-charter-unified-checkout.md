# Project charter — Unified Checkout — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `initiatives`, `org`, `okrs`, `principles`, `decisions`, `risks.register`, `knowledge.ownership`, `release.checklists`, `work.tickets`

## Summary
- **Main finding:** The plan can run, but its first milestone is the risk. auth-service-v2 has slipped 28 days, its cutover has no go/no-go owner and no rollback step, and two later milestones wait on it. Five milestones, four squads, one external launch date.
- **Headline numbers:** milestones — 5 (`initiatives`); squads — 4 (`initiatives`); launch — 2026-09-22 (`initiatives`); largest slip — 28 days (`initiatives`); bus-factor-1 systems — 3 (`knowledge.ownership`)
- **Decisions asked for:** name the auth-v2-cutover go/no-go owner (Platform and Ledger leads, by 2026-09-08). Protect the auth-service-v2 date or move the launch to the fallback (director, by the 2026-09-15 go/no-go).
- **Open questions:** does NOI-002 (move payment-intents-api to Platform) wait until after launch? (Ledger and Platform leads)

## Purpose and success measure

One checkout flow across web and mobile, on the new auth-service, with an experiment wrapper so Growth can test conversion changes. Success: O1-KR1, GA by 2026-09-22, then O1-KR2, checkout conversion from 68.0% to 69.5%.

## Scope

- **In:** auth-service-v2, payment-intents-api, checkout-ui, experiment-wrapper, the GA cutover.
- **Out:** new funnel experiments for one sprint (the initiative's ask); the payment-intents-api ownership move (NOI-002, separate notice).

## Teams and RACI

| Work | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| auth-service-v2 | Platform | Platform lead | Ledger, Mobile | Growth |
| payment-intents-api | Ledger | Ledger lead | Mobile, Growth | Platform |
| checkout-ui | Mobile | Mobile lead | Ledger | Growth |
| experiment-wrapper | Growth | Growth lead | Ledger | Mobile |
| ga-cutover | all four squads | Director of Engineering | VP Engineering (sponsor) | Support, Marketing |

## Milestones

| Milestone | Owner | Date | Exit test |
|---|---|---|---|
| auth-service-v2 | Platform lead | 2026-09-11 | refresh-token flow and session migration in staging; load test passed |
| payment-intents-api | Ledger lead | 2026-09-04 | contract tests pass against auth-service-v2 in staging |
| checkout-ui | Mobile lead | 2026-09-15 | contract tests pass against payment-intents-api; wallet payments done |
| experiment-wrapper | Growth lead | 2026-09-18 | wrapper live behind a flag on the checkout path |
| ga-cutover | Director of Engineering | 2026-09-22 | all four upstream milestones done plus a 48-hour soak; go/no-go recorded |

## Dependencies

| From | Needs | From whom | By | Status |
|---|---|---|---|---|
| payment-intents-api | auth-service-v2 in staging | Platform | 2026-09-04 | blocked |
| checkout-ui | payment-intents-api contract | Ledger | 2026-09-15 | blocked |
| experiment-wrapper | Growth WIP room | Growth | 2026-09-18 | at risk (over the WIP limit) |
| ga-cutover | all four upstream milestones | all | 2026-09-22 | not started |

## Risks — people / process / technology

| Kind | Risk | L | I | Exposure | Leading indicator | Act by |
|---|---|---|---|---|---|---|
| technology | auth-service-v2 slips again and the launch misses 2026-09-22 (RISK-01) | 4 | 4 | 16 | auth-service-v2 under 90% complete by 2026-09-08 (`risks.register`) | 2026-09-15 |
| technology | Ledger change-failure rate causes a payment incident in launch week (RISK-02) | 3 | 5 | 15 | Ledger CFR above 20% in S19 (`risks.register`) | 2026-09-15 |
| process | auth-v2-cutover has no go/no-go owner and no rollback step (**new**) | 3 | 4 | 12 | owner and rollback still missing on the Platform checklist (`release.checklists`) | 2026-09-08 |
| people | payment-intents-api is at bus factor 1 on the critical path (**new**) | 2 | 5 | 10 | the transfer to a second engineer not done by launch (`knowledge.ownership`) | 2026-09-15 |

## Principles check

| Principle | Stance | Why |
|---|---|---|
| P2 | upholds | the plan's ask is a fast lane for auth-service-v2 instead of weekly batching |
| P5 | breaks | the plan's critical path runs through payment-intents-api, a critical system with one person who can lead changes |
| P6 | breaks | checkout builds on payment-intents-api while a stream team owns it; NOI-002 would fix this after launch |

- **Decision record:** none
- **Breaks:** P5 and P6. P5 asks for two people who can lead changes: finish the second engineer's transfer before launch. P6 asks for a platform owner and a published contract: publish the contract now and decide NOI-002 after launch.
- **T1 — key result moved:** O1-KR1 (GA by 2026-09-22) and then O1-KR2 (checkout conversion 68.0% to 69.5%); we'll know at GA and within one quarter from the conversion rate.
- **T2 — stop or defer:** Growth stops new funnel experiments for one sprint; the payment-intents-api ownership move is deferred until after launch.

## Status

| Date | Overall | Milestones moved | Risks changed | Decisions needed |
|---|---|---|---|---|
| 2026-09-01 | at risk | auth-service-v2 08-14 → 09-11; experiment-wrapper 09-11 → 09-18 | two new risks (cutover owner, bus factor) | cutover go/no-go owner; protect the date or fall back |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| charter.unified-checkout.milestones | milestones | 5 | `initiatives` | `python scripts/charter-check.py --initiative unified-checkout --fact charter.unified-checkout.milestones` |
| charter.unified-checkout.squads | squads on milestones | 4 | `initiatives` | `python scripts/charter-check.py --initiative unified-checkout --fact charter.unified-checkout.squads` |
| charter.unified-checkout.launch | launch date | 2026-09-22 | `initiatives` | `python scripts/charter-check.py --initiative unified-checkout --fact charter.unified-checkout.launch` |
| charter.unified-checkout.max-slip-days | largest milestone slip, days | 28 | `initiatives` | `python scripts/charter-check.py --initiative unified-checkout --fact charter.unified-checkout.max-slip-days` |
| charter.unified-checkout.slip-days.experiment-wrapper | experiment-wrapper slip, days | 7 | `initiatives` | `python scripts/charter-check.py --initiative unified-checkout --fact charter.unified-checkout.slip-days.experiment-wrapper` |
| risk.bus-factor-1 | systems at bus factor 1 | 3 | `knowledge.ownership` | `python scripts/risk-signals.py --fact risk.bus-factor-1` |
| release.auth-v2-cutover.go-no-go | auth-v2-cutover go/no-go owner | GAP | `release.checklists` | `python scripts/release-readiness.py --fact release.auth-v2-cutover.go-no-go` |
| release.auth-v2-cutover.rollback | auth-v2-cutover rollback step | GAP | `release.checklists` | `python scripts/release-readiness.py --fact release.auth-v2-cutover.rollback` |
