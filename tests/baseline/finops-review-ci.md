# FinOps review — CI minutes — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `ci.usage`, `repos.settings`

## Summary
- **Main finding:** August CI cost $11.04 for 485 minutes. 106 of those minutes were waste: superseded runs nobody cancelled and checks run twice. Three settings changes would save about 100 minutes and $2.05 a month. The dollar line is small; the fix is cheap, so do it.
- **Headline numbers:** total — 485 min, $11.04 (`ci.usage`); waste — 106 min, $1.33 (`ci.usage`); estimated saving — 100 min, $2.05 (`ci.usage`, `repos.settings`)
- **Decisions asked for:** none — the Growth, Ledger and Platform leads each own one setting change
- **Open questions:** does payments-api's release workflow need full history for its tags? (the Ledger lead)

## CI minutes, 2026-08-01 to 2026-08-31

| By runner OS | Minutes | Cost $ |
|---|---|---|
| linux | 310 | 3.44 |
| windows | 100 | 1.60 |
| macos | 75 | 6.00 |

| By repo | Minutes | Cost $ |
|---|---|---|
| payments-api | 154 | 1.23 |
| growth-web | 120 | 1.92 |
| ci-pipeline | 100 | 1.60 |
| mobile-app | 75 | 6.00 |
| auth-service | 36 | 0.29 |

macOS (75 minutes, $6.00) is the iOS build; it is the biggest cost line and expected.

## Waste patterns (investigate only)

| Pattern | Workflow | Min saved | $ saved | Basis | Owner |
|---|---|---|---|---|---|
| No cancel-in-progress | growth-web `ci.yml` | 56 | 0.90 | 4 superseded runs would stop after ~1 min | growth |
| Duplicate checks | payments-api `pr-checks.yml` | 44 | 0.35 | 4 runs repeat checks `ci.yml` already ran | ledger |
| Windows where Linux would do | ci-pipeline `tools.yml` | 0 | 0.80 | 100 min at the Windows rate instead of Linux 2-core | platform |
| Full-history checkout | payments-api `release.yml` | not measurable | not measurable | the run data has no checkout timing | ledger |

Waste is 106 minutes (62 superseded + 44 duplicate); the saving is 100. The 6 minutes that stay are two payments-api runs that were already cancelled and about a minute for each of the four growth-web runs that would now be cancelled.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| ci.total-minutes | CI minutes in the period | 485 | `ci.usage` | `python scripts/ci-usage.py --fact ci.total-minutes` |
| ci.total-cost | CI cost in the period ($) | 11.04 | `ci.usage` | `python scripts/ci-usage.py --fact ci.total-cost` |
| ci.waste-minutes | Superseded + duplicate minutes | 106 | `ci.usage` | `python scripts/ci-usage.py --fact ci.waste-minutes` |
| ci.superseded-minutes | Minutes of superseded runs | 62 | `ci.usage` | `python scripts/ci-usage.py --fact ci.superseded-minutes` |
| ci.duplicate-minutes | Minutes of duplicate runs | 44 | `ci.usage` | `python scripts/ci-usage.py --fact ci.duplicate-minutes` |
| ci.waste-cost | Cost of the waste minutes ($) | 1.33 | `ci.usage` | `python scripts/ci-usage.py --fact ci.waste-cost` |
| ci.minutes-saved | Estimated minutes saved | 100 | `ci.usage` | `python scripts/ci-usage.py --fact ci.minutes-saved` |
| ci.cost-saved | Estimated $ saved | 2.05 | `ci.usage` | `python scripts/ci-usage.py --fact ci.cost-saved` |
| ci.windows-premium | Windows premium over Linux 2-core ($) | 0.8 | `ci.usage` | `python scripts/ci-usage.py --fact ci.windows-premium` |
| ci.waste-left-after-fixes | Waste minutes that stay | 6 | `ci.usage` | `python scripts/ci-usage.py --fact ci.waste-left-after-fixes` |
| ci.os.macos.cost | macOS cost ($) | 6 | `ci.usage` | `python scripts/ci-usage.py --fact ci.os.macos.cost` |
