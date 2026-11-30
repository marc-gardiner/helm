# Evidence pack — priya-raman — mid-year review

Config: example · As of: 2026-09-01 · Tier: private
Sources: `career.lead-ladder`, `career.lead-levels`, `leads.profiles`, `decisions`, `quality.adr-log`, `incidents.reviews`, `work.tickets`, `retros`, `knowledge.ownership`, `initiatives`, `people.one-on-ones`

## Summary
- **Main finding:** Evidence is thickest on delivery execution and technical direction. Stakeholder influence has no evidence in the period, and people development rests on one open ticket and two 1:1 notes about the same hand-over.
- **Headline numbers:** 13 items gathered, 13 in the review period; 1 dimension with no evidence in the period (`decisions`, `quality.adr-log`, `incidents.reviews`, `work.tickets`, `retros`, `knowledge.ownership`, `initiatives`, `people.one-on-ones`, `career.lead-ladder`).
- **Decisions asked for:** none (Marc writes the review)
- **Open questions:** How did Product experience Ledger's dates and the payment-intents contract this half? The Product partner on the Product / Eng sync can say.

Review period: 2026-03-01 to 2026-09-01
Ladder: `career.lead-ladder` · Current level: TL2 (`career.lead-levels`)

## Evidence by dimension

### Technical direction
Ladder (TL2): Owns the squad's architecture. Contributes to cross-squad ADRs. Balances debt and delivery deliberately.

| Date | Evidence | Ref | Source |
|---|---|---|---|
| 2026-08-10 | Raised a notice of intent to move payment-intents-api to Platform; still proposed | NOI-002 | `decisions` decisions/NOI-002.md:1 |
| 2026-08-20 | Owns the decision to defer Ledger's QA backfill to FY27, with developers self-testing until then | DEC-004 | `decisions` decisions/DEC-004.md:1 |
| 2026-09-01 | The only primary owner of payment-intents-api (critical) | system:payment-intents-api | `knowledge.ownership` systems[payment-intents-api] |
| 2026-09-01 | One of two primary owners of settlement-engine (critical) | system:settlement-engine | `knowledge.ownership` systems[settlement-engine] |

### People development
Ladder (TL2): Consistent 1:1 rhythm, timely specific feedback, an active growth plan per report, delegates real ownership.

| Date | Evidence | Ref | Source |
|---|---|---|---|
| 2026-08-24 | Ownership hand-over plan for payment-intents-api; ticket still to do | LED-132 | `work.tickets` LED-132 |
| 2026-08-31 | Delegation experiment: an engineer owns the payment-intents-api design; Priya stepped back in when auth-service-v2 slipped | one-on-ones/priya-raman.md:6 | `people.one-on-ones` one-on-ones/priya-raman.md:6 |
| 2026-09-07 | Follow-up she owns: write down which payment-intents-api decisions the engineer makes alone | one-on-ones/priya-raman.md:12 | `people.one-on-ones` one-on-ones/priya-raman.md:12 |

### Delivery execution
Ladder (TL2): Predictable delivery. Manages WIP, dependencies, and risk proactively. Say/do consistently high.

| Date | Evidence | Ref | Source |
|---|---|---|---|
| 2026-08-04 | Retro action, shared with Marc: backfill Ledger's QA role and reinstate the merge coverage gate meanwhile; due 2026-08-28 | 2026-S16-retro/A2 | `retros` 2026-S16-retro.md:35 |
| 2026-08-14 | Review action from the payment-confirmation incident: add a batch-pattern question to partner onboarding; ticket LED-112 still to do | REV-01/3 | `incidents.reviews` confluence:LED-PIR-0814 action 3 |
| 2026-08-27 | The same onboarding-checklist ticket, still to do | LED-112 | `work.tickets` LED-112 |
| 2026-08-31 | Open topic: Ledger's change failure rate went from 8% to 22%; what the squad stops doing to get shift-left back | one-on-ones/priya-raman.md:7 | `people.one-on-ones` one-on-ones/priya-raman.md:7 |
| 2026-09-01 | Unified Checkout milestone payment-intents-api: due 2026-09-04 (date unchanged), 85% done, blocked on auth-service-v2 | milestone:payment-intents-api | `initiatives` unified-checkout: payment-intents-api |

### Stakeholder influence
Ladder (TL2): Proactive, clear upward and outward communication. Negotiates scope and dates. Trusted by Product.

No item in the sources names Priya on this dimension.

### Organisational impact
Ladder (TL2): Improves things beyond the squad occasionally — a shared practice, a hiring loop, an incident process.

| Date | Evidence | Ref | Source |
|---|---|---|---|
| 2026-08-10 | Proposed moving the API other squads build on to a platform owner, a change beyond Ledger | NOI-002 | `decisions` decisions/NOI-002.md:1 |

## Gaps

| Dimension | Gap | Where Marc could look |
|---|---|---|
| Stakeholder influence | no evidence in the period | Product's view of Ledger's dates; the Product / Eng sync, where she took the contract-freeze action (transcripts are not read by this pack) |

## Not placed

| Date | Item | Ref | Source |
|---|---|---|---|
| 2026-08-31 | Leave cover for Ledger escalations after the freeze | one-on-ones/priya-raman.md:8 | `people.one-on-ones` one-on-ones/priya-raman.md:8 |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| growth.priya-raman.current-level | Current level | TL2 | `career.lead-levels` | `python scripts/load-source.py career.lead-levels --get leads.priya-raman.current_level` |
| evidence.priya-raman.2026-03-01.items | Items gathered | 13 | `decisions`, `quality.adr-log`, `incidents.reviews`, `work.tickets`, `retros`, `knowledge.ownership`, `initiatives`, `people.one-on-ones` | `python scripts/evidence-pack.py priya-raman --since 2026-03-01 --fact evidence.priya-raman.2026-03-01.items` |
| evidence.priya-raman.2026-03-01.in-period | Items in the review period | 13 | `decisions`, `quality.adr-log`, `incidents.reviews`, `work.tickets`, `retros`, `knowledge.ownership`, `initiatives`, `people.one-on-ones` | `python scripts/evidence-pack.py priya-raman --since 2026-03-01 --fact evidence.priya-raman.2026-03-01.in-period` |
| evidence.priya-raman.2026-03-01.gaps | Dimensions with no evidence in the period | 1 | `career.lead-ladder` | `python scripts/evidence-pack.py --check tests/baseline/growth-plan-evidence-priya-raman.md --fact evidence.priya-raman.2026-03-01.gaps` |
| evidence.priya-raman.2026-03-01.gap-dimensions | Which dimensions | Stakeholder influence | `career.lead-ladder` | `python scripts/evidence-pack.py --check tests/baseline/growth-plan-evidence-priya-raman.md --fact evidence.priya-raman.2026-03-01.gap-dimensions` |
