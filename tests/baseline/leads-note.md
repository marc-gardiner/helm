# Weekly note to the leads — week of 2026-08-31

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `org`, `decisions`, `release.checklists`, `credentials.expiry`, `quality.adr-log`, `initiatives`, `incidents.oncall-rota`, `calendar.business-events`, `vendors.vendors`, `finops.commitments`, `calendar.events`

## Summary
- **Main finding:** The auth-v2 cutover on 2026-09-10 spans Ledger and Platform and has no go/no-go owner and no rollback step yet.
- **Headline numbers:** 9 asks of the leads in the next 14 days, 7 rows once shared asks are merged (`release.checklists`, `quality.adr-log`, `initiatives`, `incidents.oncall-rota`, `credentials.expiry`); 1 decision since 2026-08-18 (`decisions`); 20 dated items coming up (`calendar.business-events`, `calendar.events`, `initiatives`).
- **Decisions asked for:** Ledger and Platform leads — one go/no-go owner for the auth-v2 cutover, by 2026-09-08; all leads — which squad takes the on-call week of 2026-09-15, by 2026-09-12.
- **Open questions:** none.

## Headline
Before the 2026-09-15 kickoff: name the auth-v2 cutover owner and staff the 2026-09-15 on-call week.

## Decisions made
- Ledger's QA backfill is deferred to FY27; developers self-test until then (DEC-004). It breaks principle P3, so we watch Ledger's escaped defects each sprint.

## What I need from you
| Who | What | By |
|---|---|---|
| Ledger lead | Say by when payment-intents-api can land once auth-service-v2 is in staging | 2026-09-04 |
| Ledger and Platform leads | Name one go/no-go owner for the auth-v2 cutover | 2026-09-08 |
| Platform lead | Add a tested rollback step to the release checklist before the cutover | 2026-09-08 |
| Growth and Ledger leads | Bring a position to the ADR-018 decision (experiment wrapper: build or buy) | 2026-09-10 |
| All leads | One squad takes the on-call week of 2026-09-15 | 2026-09-12 |
| Mobile lead | Say by when checkout-ui can land once unblocked | 2026-09-15 |
| Ledger lead | Plan the rotation of CRED-02 (payment gateway settlement API token, expires 2026-10-19) | 2026-10-05 |

## Coming up (next 14 days)
20 dated items in all; these change a lead's week.

| Date | What | Type |
|---|---|---|
| 2026-09-04 | payment-intents-api due (blocked) | delivery |
| 2026-09-08 | Mid-year performance review cycle opens | people |
| 2026-09-10 | ADR-018 decision; CrashScope notice deadline | governance / vendor |
| 2026-09-11 | auth-service-v2 due; Datawatch and FeatureGate notice deadlines | delivery / vendor |
| 2026-09-14 | Release freeze starts (to 2026-09-27); only the checkout release ships inside it | delivery |
| 2026-09-15 | FY27 planning kickoff; checkout-ui due; on-call week with no squad | planning / delivery |

## FYI
- Unified Checkout is at risk: auth-service-v2 is 70% done with a 2026-09-11 due date, and the external launch is 2026-09-22.
- Growth's on-call pool is two people.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| leads.asks.14d | Asks of the leads in the next 14 days | 9 | `release.checklists`, `quality.adr-log`, `initiatives`, `incidents.oncall-rota`, `credentials.expiry` | `python scripts/leads-note-inputs.py --fact leads.asks.14d` |
| leads.decisions-since.2026-08-18 | Decisions made since 2026-08-18 | 1 | `decisions` | `python scripts/leads-note-inputs.py --fact leads.decisions-since.2026-08-18` |
| ops.items-in-window.14d-internal | Dated items in the next 14 days | 20 | `calendar.business-events`, `calendar.events`, `initiatives` | `python scripts/ops-dates.py --max-tier internal --horizon 14 --fact ops.items-in-window.14d-internal` |
