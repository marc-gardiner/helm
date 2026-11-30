# Flow Audit — Metrics Baseline — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: private
Sources: `work.tickets`, `work.boards`, `incidents.escalations`, `metrics.dora`, `metrics.flow`, `org`, `career.engineers`

## Summary
- **Main finding:** Since the 2026-08-18 baseline, 19 team metrics got worse and 8 better. Escalations ate 63% of Mobile's done points in S18, and every team finished under half of what it committed in S18.
- **Headline numbers:** Mobile escalation share S18 — 63% (`work.tickets`); Growth commit/done S18 — 20% (`work.tickets`); stuck tickets — 4 (`work.tickets`); Ledger CFR — up 6 points to 22% (`metrics.dora`).
- **Decisions asked for:** Growth's board order (by creation date) — the Growth lead decides whether to switch to rank, by the S19 planning.
- **Open questions:** merge-to-release time and revert rate — which system can give per-PR merge and release times? — Platform lead.

Scope: `--baseline` (phases 4–8). Figures from `python scripts/flow-stats.py`; the new baseline is written to `<output_dir>/flow-baseline-2026-09-01.json`. For this test run the earlier baseline is the fixture `tests/fixtures/flow/flow-baseline-2026-08-18.json` (`--against`). Team-level only: no figure is per person. The full report is private because the outside-team check reads `career.engineers`.

## Commit vs done (story points)

| Team | Sprint | Committed | Done | Done % | Escalation share |
|---|---|---|---|---|---|
| ledger | 2026-S17 | 28 | 13 | 46% | 23% |
| ledger | 2026-S18 | 39 | 16 | 41% | 19% |
| platform | 2026-S17 | 28 | 7 | 25% | 29% |
| platform | 2026-S18 | 38 | 11 | 29% | 27% |
| growth | 2026-S17 | 29 | 16 | 55% | 0% |
| growth | 2026-S18 | 30 | 6 | 20% | 0% |
| mobile | 2026-S17 | 17 | 17 | 100% | 12% |
| mobile | 2026-S18 | 19 | 8 | 42% | 63% |

Mobile's S18 went mostly to escalations (INC-252's fix among them). Growth committed the most and finished the least, the same overcommitment `metrics.flow` shows as WIP 17 against a limit of 8. Ledger's committed points rose each sprint while done stayed flat.

## Stuck tickets and work outside the team

| Ticket | Team | Status | Days in status |
|---|---|---|---|
| PLT-205 | platform | In Progress | 29 |
| LED-125 | ledger | Blocked | 14 |
| GRW-307 | growth | In Review | 13 |
| PLT-212 | platform | In Review | 11 |

One ticket is worked from outside its team: LED-125 (a Ledger ticket, assignee on Platform), and it is also one of the stuck ones. Two of the four stuck tickets sit in review: a review queue, not a build problem.

## Baseline and change since 2026-08-18

| Metric | Before | Now | Change | Read |
|---|---|---|---|---|
| ledger CFR (%) | 16 | 22 | +6 | worse |
| ledger escalation time to resolve (h) | 5.33 | 29.67 | +24.34 | worse |
| platform MTTR (h) | 8.0 | 20.0 | +12.0 | worse |
| platform PR lead time (h) | 110 | 120 | +10 | worse |
| mobile MTTR (h) | 6.0 | 18.0 | +12.0 | worse |
| mobile escalation share (%) | 12 | 63 | +51 | worse |
| growth commit/done (%) | 55 | 20 | -35 | worse |
| mobile commit/done (%) | 100 | 42 | -58 | worse |
| mobile escalation time to resolve (h) | 46.0 | 36.0 | -10.0 | better |

The largest moves only; 19 worse, 8 better, the rest held (full table from the script). No data for merge-to-release time and revert rate: no source key holds per-PR merge, release or revert records.

## Board order

| Board | Team | Orders by | WIP limit (In Progress) |
|---|---|---|---|
| BRD-LED | ledger | rank | 6 |
| BRD-PLT | platform | rank | 5 |
| BRD-GRW | growth | **created** | 8 |
| BRD-MOB | mobile | priority | 5 |

Growth's backlog is ordered by creation date, so the next item pulled is the oldest, not the most valuable: one reason its WIP runs at 17 against a limit of 8.

Biggest flow problem: Growth's overcommitment (20% done, WIP twice the limit). Most at risk: Mobile's sprint capacity, two-thirds gone to escalations. To do this week: switch Growth's board to rank order.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| flow.commit-done.ledger.2026-S17.committed | Ledger S17 committed points | 28 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S17.committed` |
| flow.commit-done.ledger.2026-S17.done | Ledger S17 done points | 13 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S17.done` |
| flow.commit-done.ledger.2026-S17.escalation-share-pct | Ledger S17 escalation share | 23 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S17.escalation-share-pct` |
| flow.commit-done.ledger.2026-S18.committed | Ledger S18 committed points | 39 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S18.committed` |
| flow.commit-done.ledger.2026-S18.done | Ledger S18 done points | 16 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S18.done` |
| flow.commit-done.ledger.2026-S18.escalation-share-pct | Ledger S18 escalation share | 19 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S18.escalation-share-pct` |
| flow.commit-done.platform.2026-S17.committed | Platform S17 committed points | 28 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S17.committed` |
| flow.commit-done.platform.2026-S17.done | Platform S17 done points | 7 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S17.done` |
| flow.commit-done.platform.2026-S17.escalation-share-pct | Platform S17 escalation share | 29 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S17.escalation-share-pct` |
| flow.commit-done.platform.2026-S18.committed | Platform S18 committed points | 38 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S18.committed` |
| flow.commit-done.platform.2026-S18.done | Platform S18 done points | 11 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S18.done` |
| flow.commit-done.platform.2026-S18.escalation-share-pct | Platform S18 escalation share | 27 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S18.escalation-share-pct` |
| flow.commit-done.growth.2026-S17.committed | Growth S17 committed points | 29 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S17.committed` |
| flow.commit-done.growth.2026-S17.done | Growth S17 done points | 16 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S17.done` |
| flow.commit-done.growth.2026-S17.escalation-share-pct | Growth S17 escalation share | 0 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S17.escalation-share-pct` |
| flow.commit-done.growth.2026-S18.committed | Growth S18 committed points | 30 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S18.committed` |
| flow.commit-done.growth.2026-S18.done | Growth S18 done points | 6 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S18.done` |
| flow.commit-done.growth.2026-S18.escalation-share-pct | Growth S18 escalation share | 0 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S18.escalation-share-pct` |
| flow.commit-done.mobile.2026-S17.committed | Mobile S17 committed points | 17 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S17.committed` |
| flow.commit-done.mobile.2026-S17.done | Mobile S17 done points | 17 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S17.done` |
| flow.commit-done.mobile.2026-S17.escalation-share-pct | Mobile S17 escalation share | 12 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S17.escalation-share-pct` |
| flow.commit-done.mobile.2026-S18.committed | Mobile S18 committed points | 19 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S18.committed` |
| flow.commit-done.mobile.2026-S18.done | Mobile S18 done points | 8 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S18.done` |
| flow.commit-done.mobile.2026-S18.escalation-share-pct | Mobile S18 escalation share | 63 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S18.escalation-share-pct` |
| flow.baseline.growth.commit-done-pct | Growth commit/done, latest sprint | 20 | `work.tickets` | `python scripts/flow-stats.py --fact flow.baseline.growth.commit-done-pct` |
| flow.baseline.ledger.commit-done-pct | Ledger commit/done, latest sprint | 41 | `work.tickets` | `python scripts/flow-stats.py --fact flow.baseline.ledger.commit-done-pct` |
| flow.baseline.platform.commit-done-pct | Platform commit/done, latest sprint | 29 | `work.tickets` | `python scripts/flow-stats.py --fact flow.baseline.platform.commit-done-pct` |
| flow.baseline.mobile.commit-done-pct | Mobile commit/done, latest sprint | 42 | `work.tickets` | `python scripts/flow-stats.py --fact flow.baseline.mobile.commit-done-pct` |
| flow.stuck | Stuck tickets | 4 | `work.tickets` | `python scripts/flow-stats.py --fact flow.stuck` |
| flow.stuck-keys | Which | PLT-205, LED-125, GRW-307, PLT-212 | `work.tickets` | `python scripts/flow-stats.py --fact flow.stuck-keys` |
| flow.outside-team | Tickets worked from outside the team | 1 | `career.engineers` | `python scripts/flow-stats.py --fact flow.outside-team` |
| flow.outside-team-keys | Which | LED-125 | `career.engineers` | `python scripts/flow-stats.py --fact flow.outside-team-keys` |
| flow.board-order.growth | Growth board order | created | `work.boards` | `python scripts/flow-stats.py --fact flow.board-order.growth` |
| flow.board-order-flagged | Boards not ordered by rank or priority | growth | `work.boards` | `python scripts/flow-stats.py --fact flow.board-order-flagged` |
| metrics.flow.growth.S18.wip-avg | Growth WIP, S18 | 17 | `metrics.flow` | `python scripts/load-source.py metrics.flow --get squads.growth.3.wip_avg` |
| metrics.flow.growth.S18.wip-limit | Growth WIP limit, S18 | 8 | `metrics.flow` | `python scripts/load-source.py metrics.flow --get squads.growth.3.wip_limit` |
| flow.compared-with | Earlier baseline date | 2026-08-18 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.compared-with` |
| flow.changes-worse | Metrics worse since the baseline | 19 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.changes-worse` |
| flow.changes-better | Metrics better since the baseline | 8 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.changes-better` |
| flow.baseline.ledger.cfr-pct | Ledger CFR now | 22 | `metrics.dora` | `python scripts/flow-stats.py --fact flow.baseline.ledger.cfr-pct` |
| flow.change.ledger.cfr-pct | Ledger CFR change | 6 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.ledger.cfr-pct` |
| flow.baseline.ledger.escalation-resolve-hours | Ledger escalation time to resolve now (h) | 29.67 | `incidents.escalations` | `python scripts/flow-stats.py --fact flow.baseline.ledger.escalation-resolve-hours` |
| flow.change.ledger.escalation-resolve-hours | Its change (h) | 24.34 | `incidents.escalations` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.ledger.escalation-resolve-hours` |
| flow.baseline.platform.mttr-hours | Platform MTTR now (h) | 20.0 | `metrics.dora` | `python scripts/flow-stats.py --fact flow.baseline.platform.mttr-hours` |
| flow.change.platform.mttr-hours | Its change (h) | 12.0 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.platform.mttr-hours` |
| flow.baseline.platform.pr-lead-time-hours | Platform PR lead time now (h) | 120 | `metrics.dora` | `python scripts/flow-stats.py --fact flow.baseline.platform.pr-lead-time-hours` |
| flow.change.platform.pr-lead-time-hours | Its change (h) | 10 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.platform.pr-lead-time-hours` |
| flow.baseline.mobile.mttr-hours | Mobile MTTR now (h) | 18.0 | `metrics.dora` | `python scripts/flow-stats.py --fact flow.baseline.mobile.mttr-hours` |
| flow.change.mobile.mttr-hours | Its change (h) | 12.0 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.mobile.mttr-hours` |
| flow.change.mobile.escalation-share-pct | Mobile escalation share change | 51 | `work.tickets` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.mobile.escalation-share-pct` |
| flow.change.growth.commit-done-pct | Growth commit/done change | -35 | `work.tickets` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.growth.commit-done-pct` |
| flow.change.mobile.commit-done-pct | Mobile commit/done change | -58 | `work.tickets` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.mobile.commit-done-pct` |
| flow.baseline.mobile.escalation-resolve-hours | Mobile escalation time to resolve now (h) | 36.0 | `incidents.escalations` | `python scripts/flow-stats.py --fact flow.baseline.mobile.escalation-resolve-hours` |
| flow.change.mobile.escalation-resolve-hours | Its change (h) | -10.0 | `incidents.escalations` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.change.mobile.escalation-resolve-hours` |
| flow.commit-done.ledger.2026-S17.done-pct | Ledger S17 done % | 46 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S17.done-pct` |
| flow.commit-done.ledger.2026-S18.done-pct | Ledger S18 done % | 41 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.ledger.2026-S18.done-pct` |
| flow.commit-done.platform.2026-S17.done-pct | Platform S17 done % | 25 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S17.done-pct` |
| flow.commit-done.platform.2026-S18.done-pct | Platform S18 done % | 29 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.platform.2026-S18.done-pct` |
| flow.commit-done.growth.2026-S17.done-pct | Growth S17 done % | 55 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S17.done-pct` |
| flow.commit-done.growth.2026-S18.done-pct | Growth S18 done % | 20 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.growth.2026-S18.done-pct` |
| flow.commit-done.mobile.2026-S17.done-pct | Mobile S17 done % | 100 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S17.done-pct` |
| flow.commit-done.mobile.2026-S18.done-pct | Mobile S18 done % | 42 | `work.tickets` | `python scripts/flow-stats.py --fact flow.commit-done.mobile.2026-S18.done-pct` |
| flow.before.ledger.cfr-pct | ledger.cfr-pct at the 2026-08-18 baseline | 16 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.ledger.cfr-pct` |
| flow.before.ledger.escalation-resolve-hours | ledger.escalation-resolve-hours at the 2026-08-18 baseline | 5.33 | `incidents.escalations` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.ledger.escalation-resolve-hours` |
| flow.before.platform.mttr-hours | platform.mttr-hours at the 2026-08-18 baseline | 8.0 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.platform.mttr-hours` |
| flow.before.platform.pr-lead-time-hours | platform.pr-lead-time-hours at the 2026-08-18 baseline | 110 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.platform.pr-lead-time-hours` |
| flow.before.mobile.mttr-hours | mobile.mttr-hours at the 2026-08-18 baseline | 6.0 | `metrics.dora` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.mobile.mttr-hours` |
| flow.before.mobile.escalation-share-pct | mobile.escalation-share-pct at the 2026-08-18 baseline | 12 | `work.tickets` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.mobile.escalation-share-pct` |
| flow.before.growth.commit-done-pct | growth.commit-done-pct at the 2026-08-18 baseline | 55 | `work.tickets` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.growth.commit-done-pct` |
| flow.before.mobile.commit-done-pct | mobile.commit-done-pct at the 2026-08-18 baseline | 100 | `work.tickets` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.mobile.commit-done-pct` |
| flow.before.mobile.escalation-resolve-hours | mobile.escalation-resolve-hours at the 2026-08-18 baseline | 46.0 | `incidents.escalations` | `python scripts/flow-stats.py --against tests/fixtures/flow/flow-baseline-2026-08-18.json --fact flow.before.mobile.escalation-resolve-hours` |
