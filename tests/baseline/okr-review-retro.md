# OKR review and retro prep — Q3-2026 — as of 2026-09-01

Config: example · As of: 2026-09-01 · Tier: shareable
Sources: `okrs`

## Summary
- **Main finding:** 1 of 8 key results is on track; the four "hold" key results are all breached, so the quarter's predictability and cost story has gone backwards, not just stalled.
- **Headline numbers:** 8 KRs, 4 of them hold KRs, all 4 breached; owner says on track for 1, at risk or behind for 6 (`okrs`); O1-KR1 60% to target; O3-KR3 -20% (moved the wrong way) (`okrs`).
- **Decisions asked for:** the 2026-09-30 Savings Plan decision decides O3-KR3 (Marc, by 2026-09-30).
- **Open questions:** should the hold KRs carry into Q4 as hold KRs, or become recovery KRs with a new baseline? (Marc with the leads, at the retro)

Scope note: this sample scores the KRs and traces them from the `okrs` record; the metric re-check (phase 2) is shown in `tests/baseline/exec-brief-board.md`.

## Scorecard

| KR | Statement | Baseline → Current → Target | % to target | Owner conf. | Metric says | Status | Source |
|---|---|---|---|---|---|---|---|
| O1-KR1 | Unified Checkout reaches GA by 2026-09-22 | 0 → 60 → 100 | 60% | 5 | at-risk | at-risk | mock-data/okrs/okrs.json:18 |
| O1-KR2 | Checkout conversion 68.0% → 69.5% | 68.0 → 68.0 → 69.5 | 0% | 3 | behind | not-started | mock-data/okrs/okrs.json:31 |
| O2-KR1 | Say/do holds at 85% | 85 → 83 → 85 | breached (-2) | 6 | behind | behind | mock-data/okrs/okrs.json:50 |
| O2-KR2 | Change failure rate at or under 15% | 12 → 18 → 15 | breached (+3) | 4 | behind | behind | mock-data/okrs/okrs.json:62 |
| O2-KR3 | Lead time at or under 48 h | 45 → 58 → 48 | breached (+10) | 4 | behind | behind | mock-data/okrs/okrs.json:75 |
| O3-KR1 | Cost per transaction $0.042 → $0.038 | 0.042 → 0.04 → 0.038 | 50% | 8 | on-track | on-track | mock-data/okrs/okrs.json:94 |
| O3-KR2 | Cloud spend within 5% of budget | 5 → 18 → 5 | breached (+13) | 4 | behind | at-risk | mock-data/okrs/okrs.json:107 |
| O3-KR3 | Savings Plan coverage 70% | 55 → 52 → 70 | -20% | 6 | behind | behind | mock-data/okrs/okrs.json:120 |

## At-risk key results

- **O1-KR1:** the critical path runs through Platform's sign-in rework, a milestone 70% done with three weeks left (KR note). Unblock: finish that milestone; decision at the launch go/no-go.
- **O2-KR2:** Ledger's failure rate nearly tripled as coverage fell (KR note). Unblock: restore Ledger's pre-merge testing.
- **O3-KR3:** coverage drifted down as on-demand use grew; it moves only with the re-up decision on 2026-09-30.

## Confidence vs reality

| KR | Owner confidence | What the data supports | Gap |
|---|---|---|---|
| O1-KR1 | 5 | lower: blocked critical path, 3 weeks left | surprise on the downside |
| O3-KR3 | 6 | lower: moved the wrong way | only right if the re-up is certain |

## Narrative

**O1** — The new checkout is 60% of the way to launch, and its date depends on one shared sign-in piece that is behind. Conversion cannot move until it ships.

**O2** — All three predictability measures started the quarter inside their limits and are now outside them. The causes are known: one squad's batched releases and another's falling test coverage.

**O3** — Unit cost is genuinely improving; total spend and discount coverage are not. One decision on 2026-09-30 settles coverage.

## OKR-retro prep

| Objective | Result so far | Cause | Keep / change / drop | Carry-forward KR candidate |
|---|---|---|---|---|
| O1 | partly (60%) | one critical-path dependency, found late | keep; add a weekly dependency check | conversion 68.0% → 69.5%, starting from GA |
| O2 | missed (3 of 3 breached) | release batching; falling coverage | change: recovery KRs, not hold KRs | failure rate 18% → 15% |
| O3 | partly (1 of 3) | non-prod waste; coverage waits on one decision | keep cost per transaction; drop coverage if re-up is signed | spend over budget 18% → 5% |

**Questions the retro must answer**
1. Why were O1-KR1 and O3-KR3 confidences above what the data showed, and what would have shown it earlier?
2. Should a KR whose baseline already meets its target (a hold KR) be allowed again?
3. Which of O2's causes is the department's to fix in Q4, and which needs a decision above it?

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| okr.krs | key results this quarter | 8 | `okrs` | `python scripts/okr-scorecard.py --fact okr.krs` |
| okr.hold-krs | hold KRs | O2-KR1, O2-KR2, O2-KR3, O3-KR2 | `okrs` | `python scripts/okr-scorecard.py --fact okr.hold-krs` |
| okr.breached | hold KRs breached | 4 | `okrs` | `python scripts/okr-scorecard.py --fact okr.breached` |
| okr.owner-on-track | KRs the owner calls on track | 1 | `okrs` | `python scripts/okr-scorecard.py --fact okr.owner-on-track` |
| okr.owner-at-risk-or-behind | KRs the owner calls at risk or behind | 6 | `okrs` | `python scripts/okr-scorecard.py --fact okr.owner-at-risk-or-behind` |
| okr.O1-KR1.score | O1-KR1 % to target | 60 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O1-KR1.score` |
| okr.O1-KR1.source | O1-KR1 source line | mock-data/okrs/okrs.json:18 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O1-KR1.source` |
| okr.O1-KR2.score | O1-KR2 % to target | 0 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O1-KR2.score` |
| okr.O1-KR2.source | O1-KR2 source line | mock-data/okrs/okrs.json:31 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O1-KR2.source` |
| okr.O2-KR1.score | O2-KR1 hold result | breached | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR1.score` |
| okr.O2-KR1.gap | O2-KR1 gap to target | -2 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR1.gap` |
| okr.O2-KR1.source | O2-KR1 source line | mock-data/okrs/okrs.json:50 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR1.source` |
| okr.O2-KR2.score | O2-KR2 hold result | breached | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR2.score` |
| okr.O2-KR2.gap | O2-KR2 gap to target | 3 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR2.gap` |
| okr.O2-KR2.source | O2-KR2 source line | mock-data/okrs/okrs.json:62 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR2.source` |
| okr.O2-KR3.score | O2-KR3 hold result | breached | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR3.score` |
| okr.O2-KR3.gap | O2-KR3 gap to target | 10 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR3.gap` |
| okr.O2-KR3.source | O2-KR3 source line | mock-data/okrs/okrs.json:75 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O2-KR3.source` |
| okr.O3-KR1.score | O3-KR1 % to target | 50 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR1.score` |
| okr.O3-KR1.source | O3-KR1 source line | mock-data/okrs/okrs.json:94 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR1.source` |
| okr.O3-KR2.score | O3-KR2 hold result | breached | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR2.score` |
| okr.O3-KR2.gap | O3-KR2 gap to target | 13 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR2.gap` |
| okr.O3-KR2.source | O3-KR2 source line | mock-data/okrs/okrs.json:107 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR2.source` |
| okr.O3-KR3.score | O3-KR3 % to target | -20 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR3.score` |
| okr.O3-KR3.source | O3-KR3 source line | mock-data/okrs/okrs.json:120 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR3.source` |
