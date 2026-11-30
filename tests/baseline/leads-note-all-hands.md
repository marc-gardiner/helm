# All-hands prep — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: shareable
Sources: `okrs`, `quality.sonar`, `principles`

## Summary
- **Main finding:** The quarter is one launch and one habit. Unified Checkout is 60% of the way to GA, and every key result that was meant to hold a line (say/do, change failure rate, lead time, cloud spend) has slipped past it.
- **Headline numbers:** GA scope 60% done; 4 of 4 hold key results breached; 1 of 8 key results on track (`okrs`); new code meets its coverage bar in 4 of 9 repos (`quality.sonar`).
- **Decisions asked for:** how firm to be about the launch date in the room (the director, before the all-hands).
- **Open questions:** none.

## Themes
1. **Ship Unified Checkout.** GA is the quarter's headline key result, targeted for 2026-09-22, and 60% of its scope is done. The critical path runs through Platform's auth work.
2. **Make delivery predictable again.** Say/do is 83% against 85%, change failure rate 18% against 15%, lead time 58 hours against 48. These are the measures customers feel, before any feature does.
3. **Ship small, and let the gate block the merge.** Principles P2 and P3 are the fix for theme 2. New code meets its coverage bar in 4 of 9 repos.

## Numbers worth saying

| Number | What to say | Fact id |
|---|---|---|
| 60% | of Unified Checkout's GA scope is done | okr.O1-KR1.score |
| 4 | hold key results, and all 4 are past their line | okr.breached |
| 18% vs 15% | change failure rate against its target | okr.O2-KR2.current |
| 58 vs 48 hours | lead time for changes against its target | okr.O2-KR3.current |
| 50% | of the way to the cost-per-transaction target; the one key result on track | okr.O3-KR1.score |
| 18% | over the cloud budget in August | okr.O3-KR2.current |
| 4 of 9 | repos whose new code meets the coverage bar | sonar.new-code-meets |

## Likely questions

| Question | Suggested answer | Backed by |
|---|---|---|
| Are we launching on 2026-09-22? | That is still the target. 60% of GA scope is done and the critical path runs through one Platform dependency. If the date moves, you will hear it here first. | okr.O1-KR1.score |
| Why is the change failure rate up? | Most of the rise is one squad, where test coverage fell and testing moved later in the work. The fix is P3: quality gates block the merge, and a bypass needs a logged exception. | okr.O2-KR2.current, P3 |
| Why does lead time matter if we still ship? | Big batches hide date risk and make failures bigger. Most of the 58 hours is one squad's release batching; P2 says no team batches more than a week of changes. | okr.O2-KR3.current, P2 |
| Are we in trouble on cost? | Unit cost is improving: cost per transaction is half way to its target. Monthly spend ran 18% over budget in August, mostly non-production environments left on around the clock. That is fixable, and not fixed yet. | okr.O3-KR1.score, okr.O3-KR2.current |
| What should I do differently? | Ship small and let the quality gate stop a merge. New code meets its coverage bar in only 4 of 9 repos, so the gate is where to start. | sonar.new-code-meets, P2, P3 |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| okr.krs | key results this quarter | 8 | `okrs` | `python scripts/okr-scorecard.py --fact okr.krs` |
| okr.O1-KR1.score | O1-KR1 % to target | 60 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O1-KR1.score` |
| okr.breached | hold KRs breached | 4 | `okrs` | `python scripts/okr-scorecard.py --fact okr.breached` |
| okr.hold-krs | hold KRs | O2-KR1, O2-KR2, O2-KR3, O3-KR2 | `okrs` | `python scripts/okr-scorecard.py --fact okr.hold-krs` |
| okr.owner-on-track | KRs the owner calls on track | 1 | `okrs` | `python scripts/okr-scorecard.py --fact okr.owner-on-track` |
| okr.O2-KR1.current | say/do ratio (%) | 83 | `okrs` | `python scripts/load-source.py okrs --get objectives.1.key_results.0.current` |
| okr.O2-KR1.target | say/do target (%) | 85 | `okrs` | `python scripts/load-source.py okrs --get objectives.1.key_results.0.target` |
| okr.O2-KR2.current | change failure rate (%) | 18 | `okrs` | `python scripts/load-source.py okrs --get objectives.1.key_results.1.current` |
| okr.O2-KR2.target | change failure rate target (%) | 15 | `okrs` | `python scripts/load-source.py okrs --get objectives.1.key_results.1.target` |
| okr.O2-KR3.current | lead time (hours) | 58 | `okrs` | `python scripts/load-source.py okrs --get objectives.1.key_results.2.current` |
| okr.O2-KR3.target | lead time target (hours) | 48 | `okrs` | `python scripts/load-source.py okrs --get objectives.1.key_results.2.target` |
| okr.O3-KR1.score | O3-KR1 % to target | 50 | `okrs` | `python scripts/okr-scorecard.py --fact okr.O3-KR1.score` |
| okr.O3-KR2.current | cloud spend over budget, latest month (%) | 18 | `okrs` | `python scripts/load-source.py okrs --get objectives.2.key_results.1.current` |
| sonar.projects | Projects in the baseline | 9 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.projects` |
| sonar.new-code-meets | Repos whose new code meets the gate's bar | 4 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.new-code-meets` |
