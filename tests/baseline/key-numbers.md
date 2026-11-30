# Baseline key numbers

Taken from the six baseline runs in this folder: the skills as they were before the
config change (commit `49b3387`), the mock data, today = 2026-09-01. After the change,
re-running the same six skills with `helm.config.example.toml` must reproduce every
**firm** number below. Wording can differ. Items marked *soft* are judgement calls
the baseline itself flagged; a re-run may differ on them without failing.

## knowledge-map all

- 7 systems in the table; 3 at raw bus factor 1: payment-intents-api, ci-cd-pipeline, data-warehouse-and-pipelines (the last is "medium" but included because it is raw 1)
- Effective bus factor: payment-intents-api 0.5, ci-cd-pipeline 0.5, data-warehouse-and-pipelines 0.5, auth-service 1.5, settlement-engine 1.5, experimentation-platform 1.5, mobile-release-pipeline 1.5
- Rank order: payment-intents-api, ci-cd-pipeline, data-warehouse-and-pipelines, then the four at 1.5 (critical before high)
- Highest-risk system: payment-intents-api; transfer candidate Devi Menon
- Transfer pairs: ci-cd-pipeline → Owen Blake (ci-overhaul); data-warehouse → Tom Ridley (warehouse-migration); auth-service → Nadia Rahman (auth-service-v2); experimentation-platform → Ivan Petrov
- Flight-risk discount applies to one primary only: Bella Cruz (experimentation-platform)
- *Soft:* settlement-engine and mobile-release-pipeline dropping to 1.5 under the lead discount (the fixture calls them "Adequate" / "Healthy")

## flow-audit

- DORA S18 (deploys/wk, lead time h, CFR %, MTTR h): Ledger 3.5 / 30 / 22 / 6; Platform 0.8 / 120 / 13 / 20; Growth 9.0 / 48 / 19 / 5; Mobile 2.5 / 44 / 15 / 18
- CFR over 15%: Ledger 22, Growth 19. Lead time over 48h: Platform only (120h)
- WIP / limit S18: Ledger 9/6, Platform 9/5, Growth 17/8, Mobile 5/5; department 40 vs 24
- Say/do S18: department 60/72 = 83%; Mobile best at 11/12
- Furthest from healthy: Growth (WIP 2.1x limit)
- Critical path: auth-service-v2 (Platform, 70%, 08-14 → 09-11, +28 days) is the slipping node; 6 working days of buffer to the 2026-09-22 launch; fallback 2026-10-06
- Top intervention: auth-service-v2 fast lane, owner Tomás Guerrero
- *Soft:* the order of interventions 2 and 3

## finops-review

- August 2026: $248,000 actual vs $210,000 budget = +$38,000 (+18.1%); monthly variance May–Aug +1.0%, +4.8%, +11.9%, +18.1%
- YTD: $1,712,000 vs $1,680,000 = +$32,000 (+1.9%)
- Largest squad rise May → Aug: Growth +$20k
- Unit economics May → Aug: cost per transaction $0.0442 → $0.0400 (about −9.5%); cost per customer $1.77 → $1.84 (+4.0%)
- Waste: $32,000/mo gross across 5 items; $22,800/mo recoverable; waste alone leaves August at about $225,200 (+7.2%)
- Top optimization: Growth non-prod running 24/7, $12k/mo recoverable, owner Dana Whitfield
- Savings Plan coverage 52% vs 70% target; decision due 2026-09-30 (same day as FY27 budget submission)
- Savings Plan saving against August's run-rate: only the extra coverage, about $6.3k/mo at the stated 27.5% discount; waste + that + the search RI ($2.5k/mo) leave August about $6.4k/mo (~3%) over budget, not back to it
- Datawatch is the cloud bill's observability_passthrough line: counted once, not added to the vendor total
- Most time-sensitive decision: Datawatch right-size (250 → 120 seats, about $60k/yr), notice deadline 2026-09-11
- *Soft:* the flat-run-rate FY26 projection (the baseline's own derivation)

## retro sprint 2026-S18

- Window S18, 2026-08-17 to 2026-08-28; continuity against `2026-S16-retro.md`
- Continuity: 0 of 4 S16 actions landed (Growth WIP cap 14 → 15 → 17; Ledger QA backfill REQ-201 still open; CI runner spike stalled as ADR-017; weekly update lapsed)
- Department S18: say/do 83%, CFR 17.6%, lead time 58.4h, cycle time 7.3 days
- Escaped defects 23 (S15 10); unreviewed merges 13 (S15 3)
- Ledger: CFR 22% (S15 8%), coverage 67% (S15 78%), escaped defects 9 (S15 2)
- Incidents in window: INC-247 (2026-08-25) and INC-252 (2026-08-27); INC-241 is outside it
- Root causes named: Ledger's empty QA seat; Growth's WIP cap with no mechanism; Platform's release batching with no weekly cross-squad tracking

## incident-review

- Scores (max 12): INC-241 12 (reference); INC-247 2 (deficient); INC-252 absent (no post-mortem)
- INC-247: 4 actions, none with an owner or due date; follow-up not scheduled; no runbook
- Pool sizes: Ledger 4, Platform 4, Mobile 4, Growth 2 — Growth the only pool under 4
- Rota: week of 2026-09-15 unassigned; Growth on call the week of the 2026-09-22 launch
- Runbook coverage: 1 of 3 incidents (INC-241)
- Most important follow-up: owners and dates on INC-247's actions (it is the SOC 2 Type II exception; remediation due 2026-10-01, about $800k ARR gated)
- *Soft:* INC-247 root-cause dimension scored 1 rather than 0 (total 2 vs 1)

## exec-brief --audience board

- OKRs: 8 KRs; owners' statuses 1 on-track, 2 at-risk, 4 behind, 1 not-started; O3-KR1 is the only KR on track
- Hold KRs breached: O2-KR1 (say/do 83 vs 85), O2-KR2 (CFR 18 vs 15), O2-KR3 (lead time 58 vs 48), O3-KR2 (spend +18% vs 5%)
- Spend: August $248,000 vs $210,000 (+18.1%); YTD +1.9%
- Waste recovery $22,800/mo of $32,000 takes August to about $225,200 (+7.2%) — not enough on its own; with the Savings Plan's extra coverage and the search RI, about $6,400/mo (~3%) is still over
- Board risks: RISK-01 Unified Checkout launch 2026-09-22 (exposure 16); RISK-02 payment incident in launch week (exposure 15); SOC 2 Type II exception from INC-247 (about $800k ARR, plan due 2026-10-01)
- Key dates: Datawatch notice 2026-09-11, go/no-go 2026-09-15, launch 2026-09-22, Savings Plan + FY27 budget 2026-09-30, board 2026-10-15
- *Soft:* Helm's own re-read of KR status (1 on-track, 1 at-risk, 6 behind)
