# Release readiness — all — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `release.checklists`, `work.tickets`, `calendar.business-events`

## Summary
- **Main finding:** auth-v2-cutover (Ledger and Platform, 2026-09-10) has no go/no-go owner and no rollback step, and none of its three tickets is done nine days out. It is the least ready release, and the checkout launch inside the freeze sits behind it.
- **Headline numbers:** releases with no go/no-go owner — 1, cross-team (`release.checklists`); releases with no rollback step — 1 (`release.checklists`); auth-v2-cutover tickets done — 0/3 (`work.tickets`); freeze items — 4, risky 1 (`work.tickets`)
- **Decisions asked for:** name the go/no-go owner for auth-v2-cutover and add a rollback step to the Platform release checklist (Platform and Ledger leads, with the director, by 2026-09-08). Hold MOB-418 out of the checkout release (Mobile lead, by 2026-09-14).
- **Open questions:** Growth and Mobile shipped without rollback evidence. Was a rollback plan tested and not recorded? (Growth and Mobile leads)

## Release

| Version | Teams | Date | Checklist | Go/no-go owner | Rollback step | Post-release monitoring |
|---|---|---|---|---|---|---|
| auth-v2-cutover | ledger, platform | 2026-09-10 | platform release | **GAP** (cross-team) | **GAP** | set |
| checkout-2026.09.22 | ledger, mobile, growth, platform | 2026-09-22 | ledger release | Ledger lead | set | set |
| mobile-4.2.0 | mobile | 2026-08-26 | mobile release | Mobile lead | set | **GAP** |
| growth-2026.08.3 | growth | 2026-08-24 | growth release | Growth lead | set | set |
| ledger-2026.08.2 | ledger | 2026-08-18 | ledger release | Ledger lead | set | set |

## Checklist by stage — auth-v2-cutover

| Stage | Item | Evidence needed | Status | Evidence or reason |
|---|---|---|---|---|
| scope | Release scope agreed and linked to tickets | yes | evidence | jira:epic/PLT-205 |
| handoff | Dev-to-test handoff notes written | yes | evidence | confluence:PLT-REL-0910#handoff |
| tester entry | Test environment matches the release build | yes | not yet | |
| PO sign-off | Product owner accepts the scope | yes | not yet | |
| tester exit | Regression suite passed | yes | not yet | |
| go/no-go and deploy | Go/no-go call recorded | yes | not yet | nobody owns the call |
| go/no-go and deploy | Deploy run linked | yes | not yet | |
| go/no-go and deploy | (no rollback item on the Platform checklist) | — | **GAP** | |
| post-release | Post-release monitoring watched for 24 hours | yes | not yet | |

Shipped releases, gaps only:

| Release | Stage | Item | Status | Reason |
|---|---|---|---|---|
| ledger-2026.08.2 | tester entry | Test environment matches the release build | skipped | No embedded QA since June; developers self-tested |
| growth-2026.08.3 | tester entry | Test environment matches the release build | skipped | Growth has no dedicated tester |
| growth-2026.08.3 | handoff, PO sign-off, go/no-go and deploy, post-release | handoff notes, PO acceptance, rollback plan tested, monitoring watched | no evidence | none given |
| mobile-4.2.0 | go/no-go and deploy | Rollback plan tested | no evidence | none given |

## Risks

- **auth-v2-cutover:** two teams, no named go/no-go owner, and no rollback step. If the cutover goes wrong the only way back is a hotfix under pressure.
- **Two skips name a missing role (no tester).** That is a staffing gap on two teams, not a one-off.
- **mobile-4.2.0 shipped with no rollback evidence.** MOB-406 ("Roll back 4.2.0 and fix analytics SDK init") was then needed.

## Post-release monitoring

- ledger-2026.08.2: evidenced (datawatch:dashboard/ledger).
- growth-2026.08.3: a step on the checklist, no evidence.
- mobile-4.2.0: not on the Mobile checklist (**GAP**).

## Freeze readiness — 2026-09-14 → 2026-09-27

The window is the release freeze event in `calendar.business-events`.

| Item | Team | Release | Status | Risk | Hold? |
|---|---|---|---|---|---|
| LED-123 | ledger | checkout-2026.09.22 | Done | - | - |
| LED-126 | ledger | checkout-2026.09.22 | In Review | - | - |
| MOB-416 | mobile | checkout-2026.09.22 | In Progress | - | - |
| MOB-418 | mobile | checkout-2026.09.22 | To Do | not started | hold |

## Rollout tracking — auth-v2-cutover

| Target date | Days to target | Tickets done | Test steps done | Read |
|---|---|---|---|---|
| 2026-09-10 | 9 | 0/3 | 0/2 | at risk: PLT-205 stuck 29 days in In Progress, PLT-212 stuck 11 days in In Review, the load test PLT-215 not started |

## Decision needed

Who calls go/no-go on auth-v2-cutover, and what the rollback is. Platform and Ledger leads with the director, by 2026-09-08 (two days before the cutover).

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| release.count | releases on record | 5 | `release.checklists` | `python scripts/release-readiness.py --fact release.count` |
| release.gaps.go-no-go | releases with no go/no-go owner | 1 | `release.checklists` | `python scripts/release-readiness.py --fact release.gaps.go-no-go` |
| release.gaps.cross-team-go-no-go | of those, spanning teams | 1 | `release.checklists` | `python scripts/release-readiness.py --fact release.gaps.cross-team-go-no-go` |
| release.auth-v2-cutover.go-no-go | auth-v2-cutover go/no-go owner | GAP | `release.checklists` | `python scripts/release-readiness.py --fact release.auth-v2-cutover.go-no-go` |
| release.auth-v2-cutover.rollback | auth-v2-cutover rollback step | GAP | `release.checklists` | `python scripts/release-readiness.py --fact release.auth-v2-cutover.rollback` |
| release.gaps.rollback | releases with no rollback step | 1 | `release.checklists` | `python scripts/release-readiness.py --fact release.gaps.rollback` |
| release.gaps.monitoring-ids | releases with no monitoring step | mobile-4.2.0 | `release.checklists` | `python scripts/release-readiness.py --fact release.gaps.monitoring-ids` |
| release.skipped | steps skipped with a reason | 2 | `release.checklists` | `python scripts/release-readiness.py --fact release.skipped` |
| release.growth-2026.08.3.no-evidence | growth-2026.08.3 required steps with no evidence | 4 | `release.checklists` | `python scripts/release-readiness.py --fact release.growth-2026.08.3.no-evidence` |
| release.mobile-4.2.0.no-evidence | mobile-4.2.0 required steps with no evidence | 1 | `release.checklists` | `python scripts/release-readiness.py --fact release.mobile-4.2.0.no-evidence` |
| freeze.window | the freeze window | 2026-09-14 to 2026-09-27 | `calendar.business-events` | `python scripts/release-readiness.py --fact freeze.window` |
| freeze.items | tickets due to land in the freeze | 4 | `work.tickets` | `python scripts/release-readiness.py --fact freeze.items` |
| freeze.risky | of those, risky | 1 | `work.tickets` | `python scripts/release-readiness.py --fact freeze.risky` |
| freeze.risky-ids | the risky ones | MOB-418 | `work.tickets` | `python scripts/release-readiness.py --fact freeze.risky-ids` |
| rollout.auth-v2-cutover.days-to-target | days to the cutover | 9 | `release.checklists` | `python scripts/release-readiness.py --rollout auth-v2-cutover --fact rollout.auth-v2-cutover.days-to-target` |
| rollout.auth-v2-cutover.tickets-done | cutover tickets done | 0/3 | `work.tickets` | `python scripts/release-readiness.py --rollout auth-v2-cutover --fact rollout.auth-v2-cutover.tickets-done` |
| rollout.auth-v2-cutover.test-steps-done | cutover test steps done | 0/2 | `release.checklists` | `python scripts/release-readiness.py --rollout auth-v2-cutover --fact rollout.auth-v2-cutover.test-steps-done` |
