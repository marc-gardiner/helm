# Tech debt — paydown plan check

Config: example · As of: 2026-09-01 · Tier: private
Sources: `quality.tech-debt`, `career.engineers`, `org.ownership-claims`, `org`

## Summary
- **Main finding:** Of the 4 paydown packages, one has no reviewer and two have no escalation cover; the one that matters is PD-01, where Ledger's most senior engineer leads the package and nobody takes their escalations.
- **Headline numbers:** packages 4 (`quality.tech-debt`); reviewer gaps 1 (`quality.tech-debt`); cover gaps 2, of which 1 where the lead is the most senior (`career.engineers`); department debt investment 13% vs a 20% target (`quality.tech-debt`).
- **Decisions asked for:** Name a cover for PD-01's lead before it starts (Ledger lead, this sprint).
- **Open questions:** Who owns payments-api: CODEOWNERS says Ledger, the team-topology config says Platform (ask the Ledger and Platform leads).

No snapshot: domain owners from `org.ownership-claims`. This sample covers the paydown check only; a full run also has the investment ratio, register, ranking and capacity tie-in.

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
