# Quality review — flaky tests — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `quality.flaky-tests`, `quality.quality-signals`, `quality.shift-left`

## Summary
- **Main finding:** 15 tests flaked 221 times in 30 days. Growth carries 143 of them, at a 5.6% flake rate, the only team above 5%; its two worst tests in growth-web account for 99. Four tests are quarantined, and three of those were first seen more than 90 days ago, so quarantine has become where tests go to stay broken.
- **Headline numbers:** department flake rate 3.8% (`quality.flaky-tests`); Growth 5.6%, Ledger 2.9%, Mobile 2.5%, Platform 1.2% (`quality.flaky-tests`); quarantined 4 (`quality.flaky-tests`); first seen 90+ days ago 4 (`quality.flaky-tests`)
- **Decisions asked for:** fix or delete FT-01 and FT-02 in growth-web in the next sprint (Growth lead, at the next sprint planning); give FT-05 an owner (Growth lead, this week)
- **Open questions:** who owns FT-13, the analytics SDK test that runs in mobile-app but is owned by Growth? (Mobile and Growth leads)

The rate here is flaky failures ÷ runs, per test run. The squad rate in `quality.quality-signals` counts CI runs with a flaky failure, so its values are higher; the four teams rank the same way in both.

## Per team

| Team | Tests | Runs | Flaky failures | Rate % | Quarantined | Interest (tech-debt) |
|---|---|---|---|---|---|---|
| growth | 6 | 2575 | 143 | 5.6 | 2 | 4 |
| ledger | 4 | 1560 | 46 | 2.9 | 1 | 3 |
| mobile | 3 | 915 | 23 | 2.5 | 1 | 3 |
| platform | 2 | 780 | 9 | 1.2 | 0 | 2 |

## Per repo

| Repo | Tests | Runs | Flaky failures | Rate % |
|---|---|---|---|---|
| growth-web | 3 | 1845 | 105 | 5.7 |
| experimentation | 2 | 670 | 31 | 4.6 |
| data-pipelines | 1 | 60 | 7 | 11.7 |
| payments-api | 2 | 950 | 27 | 2.8 |
| settlement-engine | 1 | 210 | 11 | 5.2 |
| web-checkout | 1 | 400 | 8 | 2 |
| mobile-app | 3 | 915 | 23 | 2.5 |
| auth-service | 1 | 520 | 5 | 1 |
| ci-pipeline | 1 | 260 | 4 | 1.5 |

data-pipelines has the highest rate but runs its one test 60 times; growth-web is where the retries pile up.

## Worst tests

| Test | Repo | What it tests | Flaky failures | Rate % | Owner team | Quarantined | First seen |
|---|---|---|---|---|---|---|---|
| FT-01 | growth-web | activity feed renders paginated items | 58 | 9.4 | growth | no | 2026-04-14 |
| FT-02 | growth-web | checkout banner experiment end to end | 41 | 6.7 | growth | yes | 2026-05-20 |
| FT-07 | payments-api | webhook retries are idempotent | 24 | 5 | ledger | no | 2026-06-22 |
| FT-03 | experimentation | assignment is sticky across sessions | 22 | 6.5 | growth | no | 2026-06-08 |
| FT-11 | mobile-app | ios cold start under 2 seconds | 12 | 4 | mobile | yes | 2026-05-11 |

FT-07 first flaked in late June, after Ledger's embedded QA engineer left, and it guards payments-api's webhook retries.

## Quarantine and ownership

- **Quarantined:** FT-02, FT-05, FT-08, FT-11. They still run but no longer block a merge. FT-02, FT-05 and FT-11 were first seen more than 90 days ago: that is lost coverage, not a pause.
- **No owner team:** FT-05 (data-pipelines nightly export). Nobody will fix it until someone owns it.
- **Owned by another team:** FT-06 (runs in growth-web, owned by Platform) and FT-13 (runs in mobile-app, owned by Growth). Each fix waits on the other team's backlog.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| flaky.tests | Flaky tests in the window | 15 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.tests` |
| flaky.window-days | Window (days) | 30 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.window-days` |
| flaky.failures | Flaky failures, all tests | 221 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.failures` |
| flaky.runs | Runs, all tests | 5830 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.runs` |
| flaky.rate-pct | Department flake rate (%) | 3.8 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.rate-pct` |
| flaky.team.growth.failures | Growth flaky failures | 143 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.growth.failures` |
| flaky.team.growth.rate-pct | Growth flake rate (%) | 5.6 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.growth.rate-pct` |
| flaky.team.ledger.rate-pct | Ledger flake rate (%) | 2.9 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.ledger.rate-pct` |
| flaky.team.mobile.rate-pct | Mobile flake rate (%) | 2.5 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.mobile.rate-pct` |
| flaky.team.platform.rate-pct | Platform flake rate (%) | 1.2 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.platform.rate-pct` |
| flaky.team.growth.interest | Growth flaky-test interest score | 4 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.growth.interest` |
| flaky.team.ledger.interest | Ledger flaky-test interest score | 3 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.ledger.interest` |
| flaky.team.mobile.interest | Mobile flaky-test interest score | 3 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.mobile.interest` |
| flaky.team.platform.interest | Platform flaky-test interest score | 2 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.team.platform.interest` |
| flaky.repo.growth-web.failures | growth-web flaky failures | 105 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.repo.growth-web.failures` |
| flaky.repo.data-pipelines.rate-pct | data-pipelines flake rate (%) | 11.7 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.repo.data-pipelines.rate-pct` |
| flaky.worst-ids | The 5 worst tests | FT-01, FT-02, FT-07, FT-03, FT-11 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.worst-ids` |
| flaky.test.FT-01.failures | FT-01 flaky failures | 58 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.test.FT-01.failures` |
| flaky.test.FT-02.failures | FT-02 flaky failures | 41 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.test.FT-02.failures` |
| flaky.quarantined | Quarantined tests | 4 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.quarantined` |
| flaky.quarantined-ids | Which | FT-02, FT-05, FT-08, FT-11 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.quarantined-ids` |
| flaky.chronic | First seen 90+ days ago | 4 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.chronic` |
| flaky.chronic-ids | Which | FT-01, FT-02, FT-05, FT-11 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.chronic-ids` |
| flaky.no-owner-ids | No owner team | FT-05 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.no-owner-ids` |
| flaky.owner-elsewhere-ids | Owned by another team | FT-06, FT-13 | `quality.flaky-tests` | `python scripts/flaky-tests.py --fact flaky.owner-elsewhere-ids` |
