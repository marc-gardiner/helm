# Tech debt — paydown plan check and flaky-test interest

Config: example · As of: 2026-09-01 · Tier: private
Sources: `quality.tech-debt`, `career.engineers`, `org.ownership-claims`, `org`, `quality.flaky-tests`

## Summary
- **Main finding:** Of the 4 paydown packages, one has no reviewer and two have no escalation cover; the one that matters is PD-01, where Ledger's most senior engineer leads the package and nobody takes their escalations.
- **Headline numbers:** packages 4 (`quality.tech-debt`); reviewer gaps 1 (`quality.tech-debt`); cover gaps 2, of which 1 where the lead is the most senior (`career.engineers`); department debt investment 13% vs a 20% target (`quality.tech-debt`); flaky-test interest Growth 4, Ledger 3, Mobile 3, Platform 2 (`quality.flaky-tests`).
- **Decisions asked for:** Name a cover for PD-01's lead before it starts (Ledger lead, this sprint). Add a register item for Mobile's flaky tests (Mobile lead, before FY27 planning).
- **Open questions:** Who owns payments-api: CODEOWNERS says Ledger, the team-topology config says Platform (ask the Ledger and Platform leads).

No snapshot: domain owners from `org.ownership-claims`. This sample covers the paydown check and the flaky-test interest; a full run also has the investment ratio, the rest of the register, the ranking and the capacity tie-in.

## Paydown plan check

| Package | Item | Domain | Owner | Lead | Reviewer | Cover | Lead most senior | Flags |
|---|---|---|---|---|---|---|---|---|
| PD-01 | TD-01 | payments-api | ledger: conflict (ledger vs platform), so the item's squad | sam-okafor | carl-ericsson | **gap** | yes | most senior leads it and nobody covers their escalations |
| PD-03 | TD-03 | ci-cd-pipeline | platform | owen-blake | lee-park | nadia-rahman | no | - |
| PD-05 | TD-05 | data-warehouse-and-pipelines | growth | ivan-petrov | **gap** | **gap** | no | no reviewer |
| PD-06 | TD-06 | growth-web | growth | bella-cruz | alex-kim | tom-ridley | yes | - |

What to do:

- PD-01: name a cover for the lead's escalations (Ledger's on-call pool), and settle the payments-api owner before the package starts.
- PD-05: name a reviewer. The lead is the only primary on the warehouse, so the reviewer is also the first step of a knowledge transfer (see `knowledge-map`).
- PD-06: the lead is Growth's most senior engineer and has a named cover, so the rule holds.

## Flaky tests as interest

Rule (tech-debt phase 3): a team's flake rate over the window scores 4 above 5%, 3 from 2% to 5%, 2 below 2%, 1 with no flaky failures. Flaky tests alone never score 5.

| Team | Flaky failures (30 days) | Flake rate % | Interest | Register item | Read |
|---|---|---|---|---|---|
| growth | 143 | 5.6 | 4 | TD-06 | Matches the item's own score (a large recurring drain). Its interest is now a number: 143 retried runs in 30 days. |
| ledger | 46 | 2.9 | 3 | TD-01 | TD-01 already scores 5 on CFR; the flaky tests add 46 retries but don't change its rank. |
| mobile | 23 | 2.5 | 3 | none | No register item covers Mobile's tests. Propose one (principal to be sized by the Mobile lead). |
| platform | 9 | 1.2 | 2 | none | Friction only; no item needed. |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| paydown.packages | Paydown packages | 4 | `quality.tech-debt` | `python scripts/paydown-check.py --fact paydown.packages` |
| paydown.reviewer-gaps | Packages with no reviewer | 1 | `quality.tech-debt` | `python scripts/paydown-check.py --fact paydown.reviewer-gaps` |
| paydown.cover-gaps | Packages with no escalation cover | 2 | `quality.tech-debt` | `python scripts/paydown-check.py --fact paydown.cover-gaps` |
| paydown.cover-gaps-needed | No cover where the lead is the most senior | 1 | `career.engineers` | `python scripts/paydown-check.py --fact paydown.cover-gaps-needed` |
| paydown.lead-most-senior | Packages led by the most senior engineer | 2 | `career.engineers` | `python scripts/paydown-check.py --fact paydown.lead-most-senior` |
| paydown.PD-01.cover | PD-01 cover | gap | `quality.tech-debt` | `python scripts/paydown-check.py --fact paydown.PD-01.cover` |
| paydown.PD-05.reviewer | PD-05 reviewer | gap | `quality.tech-debt` | `python scripts/paydown-check.py --fact paydown.PD-05.reviewer` |
| debt.actual-pct | Department debt investment, last quarter (%) | 13 | `quality.tech-debt` | `python scripts/load-source.py quality.tech-debt --get investment_ratio.actual_last_quarter_pct` |
| debt.target-pct | Debt investment target (%) | 20 | `quality.tech-debt` | `python scripts/load-source.py quality.tech-debt --get investment_ratio.target_pct` |
| flaky.team.growth.failures | Growth flaky failures, 30 days | 143 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.growth.failures` |
| flaky.team.growth.rate-pct | Growth flake rate (%) | 5.6 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.growth.rate-pct` |
| flaky.team.growth.interest | Growth flaky-test interest score | 4 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.growth.interest` |
| flaky.team.ledger.failures | Ledger flaky failures, 30 days | 46 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.ledger.failures` |
| flaky.team.ledger.rate-pct | Ledger flake rate (%) | 2.9 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.ledger.rate-pct` |
| flaky.team.ledger.interest | Ledger flaky-test interest score | 3 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.ledger.interest` |
| flaky.team.mobile.failures | Mobile flaky failures, 30 days | 23 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.mobile.failures` |
| flaky.team.mobile.rate-pct | Mobile flake rate (%) | 2.5 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.mobile.rate-pct` |
| flaky.team.mobile.interest | Mobile flaky-test interest score | 3 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.mobile.interest` |
| flaky.team.platform.failures | Platform flaky failures, 30 days | 9 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.platform.failures` |
| flaky.team.platform.rate-pct | Platform flake rate (%) | 1.2 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.platform.rate-pct` |
| flaky.team.platform.interest | Platform flaky-test interest score | 2 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.platform.interest` |
