# Risk scan — Unified Checkout (leads version) — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `risks.register`, `initiatives`, `incidents.escalations`, `knowledge.ownership`, `release.checklists`, `work.tickets`

## Summary
- **Main finding:** The launch rests on auth-service-v2, and the release that cuts it over has nobody to call go/no-go and no rollback step. Fix that this week; the slip risk (RISK-01) is already on the register.
- **Headline numbers:** escalations in 90 days — 13, most on Ledger (5) (`incidents.escalations`); systems at bus factor 1 — 3 (`knowledge.ownership`); cutover gaps — go/no-go GAP, rollback GAP (`release.checklists`); freeze items at risk — 1, MOB-418 (`work.tickets`)
- **Decisions asked for:** a go/no-go owner and a rollback step for auth-v2-cutover (Platform and Ledger leads, by 2026-09-08).
- **Open questions:** none

Scope: Unified Checkout. Left out of the leads version: lead levels, retention signals and the hiring pipeline (private sources).

## Risk register

| ID | Risk | Category | L | I | Exposure | Status | Early-warning signal | Act by |
|---|---|---|---|---|---|---|---|---|
| RISK-01 | auth-service-v2 slips again and the launch misses 2026-09-22 | schedule | 4 | 4 | 16 | open | auth-service-v2 under 90% complete by 2026-09-08 (`initiatives`) | 2026-09-15 |
| RISK-02 | Ledger's change-failure trend causes a payment incident in launch week | quality | 3 | 5 | 15 | open | Ledger CFR above 20% in S19; Ledger carries the most escalations (`incidents.escalations`) | 2026-09-15 |
| R-new-1 | auth-v2-cutover ships with no go/no-go owner and no rollback step | dependency | 3 | 4 | 12 | **new** | both still missing on the Platform release checklist (`release.checklists`) | 2026-09-08 |
| R-new-2 | payment-intents-api has one engineer who can lead changes, on the critical path | key-person | 2 | 5 | 10 | **new** | the transfer to a second engineer not done by launch (`knowledge.ownership`) | 2026-09-15 |
| R-new-3 | MOB-418 is in the checkout release and not started, inside the freeze | schedule | 3 | 2 | 6 | **new** | still To Do at the freeze start (`work.tickets`) | 2026-09-14 |

## Top risks — detail

### R-new-1 — cutover with no owner and no way back · exposure 12
- **Why it's a risk now:** the cutover spans Ledger and Platform, the Platform checklist names no go/no-go owner and has no rollback item, and 0 of its 3 tickets are done 9 days out.
- **What it hits:** the auth-service-v2 milestone, then payment-intents-api and checkout-ui behind it.
- **Mitigation:** name the go/no-go owner and add a tested rollback step, owner Platform lead, by 2026-09-08.

## Changes since last scan

- No earlier scan in this folder. RISK-01 and RISK-02 still open; three new risks added.

## This week

R-new-1: name who calls go/no-go on auth-v2-cutover and what the rollback is, by 2026-09-08.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| risk.escalations.total | escalations in the last 90 days | 13 | `incidents.escalations` | `python scripts/risk-signals.py --fact risk.escalations.total` |
| risk.escalations.top-team | team with the most | ledger | `incidents.escalations` | `python scripts/risk-signals.py --fact risk.escalations.top-team` |
| risk.escalations.top-team-count | its count | 5 | `incidents.escalations` | `python scripts/risk-signals.py --fact risk.escalations.top-team-count` |
| risk.bus-factor-1 | systems at bus factor 1 | 3 | `knowledge.ownership` | `python scripts/risk-signals.py --fact risk.bus-factor-1` |
| release.auth-v2-cutover.go-no-go | cutover go/no-go owner | GAP | `release.checklists` | `python scripts/release-readiness.py --fact release.auth-v2-cutover.go-no-go` |
| release.auth-v2-cutover.rollback | cutover rollback step | GAP | `release.checklists` | `python scripts/release-readiness.py --fact release.auth-v2-cutover.rollback` |
| rollout.auth-v2-cutover.tickets-done | cutover tickets done | 0/3 | `work.tickets` | `python scripts/release-readiness.py --rollout auth-v2-cutover --fact rollout.auth-v2-cutover.tickets-done` |
| rollout.auth-v2-cutover.days-to-target | days to the cutover | 9 | `release.checklists` | `python scripts/release-readiness.py --rollout auth-v2-cutover --fact rollout.auth-v2-cutover.days-to-target` |
| freeze.risky-ids | freeze items at risk | MOB-418 | `work.tickets` | `python scripts/release-readiness.py --freeze 2026-09-14 2026-09-27 --fact freeze.risky-ids` |
