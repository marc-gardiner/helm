# Knowledge map — all squads — teaching pairs

Config: example · As of: 2026-09-01 · Tier: private
Sources: `knowledge.ownership`, `career.engineers`, `career.retention-signals`, `career.lead-levels`, `leads.profiles`, `org`, `org.ownership-claims`, `initiatives`, `planning.roadmap-candidates`

## Summary
- **Main finding:** Three systems have a bus factor of one and four more are one departure away; every one has a teaching pair, and the experimentation platform's owner is disputed between Growth and Platform.
- **Headline numbers:** hard bus-factor-1 systems 3 (`knowledge.ownership`); one departure away 4 (`knowledge.ownership`); payment-intents-api effective bus factor 0.5 (`knowledge.ownership`).
- **Decisions asked for:** Back the payment-intents-api pair now, with the learner driving the next change (Marc, before the 2026-09-22 launch).
- **Open questions:** Who owns experimentation-platform: the repo page says Growth, the data-flow diagram says Platform (ask the Growth and Platform leads).

No snapshot: owner teams checked against `org.ownership-claims`. Compared with the hand-run report `tests/baseline/knowledge-map-all.md`.

## Effective bus factor

Rules: each primary counts 1; a primary who is a squad lead counts 0.5; a primary who is high flight risk counts 0.5; a high-flight-risk secondary is not coverage; no coverage is -0.5.

| System | Squad | Criticality | Raw | Effective | Tier | Owner claims |
|---|---|---|---|---|---|---|
| payment-intents-api | ledger | critical | 1 | 0.5 | hard | agreed |
| ci-cd-pipeline | platform | high | 1 | 0.5 | hard | agreed |
| data-warehouse-and-pipelines | growth | medium | 1 | 0.5 | hard | agreed |
| auth-service | platform | critical | 2 | 1.5 | one away | agreed |
| settlement-engine | ledger | critical | 2 | 1.5 | one away | agreed |
| experimentation-platform | growth | high | 2 | 1.5 | one away | conflict (growth vs platform) |
| mobile-release-pipeline | mobile | high | 2 | 1.5 | one away | agreed |

## Transfer plan (teaching pairs)

| System | Teacher | Learner | Vehicle | How | Rough duration |
|---|---|---|---|---|---|
| payment-intents-api | priya-raman | devi-menon | The payment-intents milestone on Unified Checkout, then pricing-revamp | Learner drives the contract tests; teacher reviews only | 2 sprints to drive, 2 quarters to primary |
| ci-cd-pipeline | tomas-guerrero | owen-blake | The ci-overhaul candidate (ephemeral runners) | Learner leads the runner change | 1 quarter |
| data-warehouse-and-pipelines | ivan-petrov | tom-ridley (script: greg-olsen) | The warehouse-migration candidate | Pair on the DataPipe double-write removal | 1 quarter |
| auth-service | tomas-guerrero | lee-park | auth-service-v2 cutover | Learner owns the cutover runbook | 1 sprint |
| settlement-engine | priya-raman | carl-ericsson | ledger-reliability candidate | Learner leads the retry idempotency fix | 1 quarter |
| experimentation-platform | bella-cruz | ivan-petrov | Experiment wrapper delivery | Pair on the wrapper, learner reviews assignment code | 1 sprint; ivan-petrov also holds data-warehouse, so watch his load |
| mobile-release-pipeline | kai-nakamura | rosa-iglesias | Crash-rate release gate (REV-04 action) | Learner builds the gate | 1 sprint |

## Differences from the hand-run report

Same at-risk systems in both: all seven. None missing, none extra. Two learners differ, each explained:

- data-warehouse-and-pipelines: the hand-run report picked tom-ridley, this run greg-olsen. Both are Growth E3s with no system roles and medium flight risk; the script breaks the tie on tenure. Either works; the hand-run choice also tied the move to Tom's growth focus, so keep tom-ridley.
- auth-service: the hand-run report grew nadia-rahman, who is already a primary; this run pairs the secondary, lee-park. The hand-run choice deepens a primary instead of adding coverage. Keep lee-park as the learner and nadia-rahman's growth plan as is.

## First step

payment-intents-api: Devi Menon's role on the contract tests is agreed in writing with Priya this week.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| knowledge.systems | Systems mapped | 7 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.systems` |
| knowledge.hard-bf1 | Systems at raw bus factor 1 | 3 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.hard-bf1` |
| knowledge.one-away | Systems one departure away | 4 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.one-away` |
| knowledge.effective.payment-intents-api | payment-intents-api effective bus factor | 0.5 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.effective.payment-intents-api` |
| knowledge.effective.ci-cd-pipeline | ci-cd-pipeline effective bus factor | 0.5 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.effective.ci-cd-pipeline` |
| knowledge.effective.data-warehouse-and-pipelines | data-warehouse-and-pipelines effective bus factor | 0.5 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.effective.data-warehouse-and-pipelines` |
| knowledge.effective.auth-service | auth-service effective bus factor | 1.5 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.effective.auth-service` |
| knowledge.effective.settlement-engine | settlement-engine effective bus factor | 1.5 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.effective.settlement-engine` |
| knowledge.effective.experimentation-platform | experimentation-platform effective bus factor | 1.5 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.effective.experimentation-platform` |
| knowledge.effective.mobile-release-pipeline | mobile-release-pipeline effective bus factor | 1.5 | `knowledge.ownership` | `python scripts/bus-factor.py --fact knowledge.effective.mobile-release-pipeline` |
| knowledge.learner.data-warehouse-and-pipelines | Proposed learner, data-warehouse-and-pipelines | greg-olsen | `career.engineers` | `python scripts/bus-factor.py --fact knowledge.learner.data-warehouse-and-pipelines` |
| knowledge.compare.missing | At-risk systems the hand-run report misses | 0 | `knowledge.ownership` | `python scripts/bus-factor.py --compare tests/baseline/knowledge-map-all.md --fact knowledge.compare.missing` |
| knowledge.compare.extra | Systems the hand-run report has that are not at risk | 0 | `knowledge.ownership` | `python scripts/bus-factor.py --compare tests/baseline/knowledge-map-all.md --fact knowledge.compare.extra` |
