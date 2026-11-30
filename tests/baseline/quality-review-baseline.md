# Quality baseline — Sonar and mutation testing — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: shareable
Sources: `quality.sonar`

## Summary
- **Main finding:** new code meets its gate's coverage bar on 4 of 9 repos and falls below it on 4. The ninth, growth-web, has no real bar: its gate's coverage condition (`new_coverage lt 0`) can't fail. Mutation testing runs on 3 projects in two teams; Growth and Mobile don't measure it.
- **Headline numbers:** mean coverage — 68.8% (`quality.sonar`); new code meeting its bar — 4 of 9 (`quality.sonar`); blocker + critical issues — 23 (`quality.sonar`)
- **Decisions asked for:** set the quality key result against this baseline, and give growth-web a coverage condition that can fail (the Growth lead)
- **Open questions:** will Growth and Mobile start mutation testing this quarter? (their leads)

## Per repo

| Repo | Team | Coverage % | New code % | Gate's bar % | New code | Blocker + critical | Scanner |
|---|---|---|---|---|---|---|---|
| payments-api | ledger | 66 | 61 | 70 | below | 3 | 5.0.1 |
| settlement-engine | ledger | 68 | 64 | 70 | below | 3 | 5.0.1 |
| web-checkout | ledger | 67 | 70 | 70 | meets | 1 | 5.0.1 |
| auth-service | platform | 81 | 84 | 80 | meets | 1 | 5.0.1 |
| ci-pipeline | platform | 83 | 88 | 80 | meets | 0 | not reported |
| growth-web | growth | 55 | 48 | none | no real bar | 8 | 5.0.1 |
| experimentation | growth | 60 | 52 | 70 | below | 4 | 4.8.0 |
| data-pipelines | growth | 59 | 63 | 70 | below | 2 | 4.8.0 |
| mobile-app | mobile | 80 | 82 | 80 | meets | 1 | 5.0.1 |

## Mutation testing per team

| Team | Projects | Measured | Status | Mean score |
|---|---|---|---|---|
| ledger | 3 | 2 | 2 of 3 | 50 |
| platform | 2 | 1 | 1 of 2 | 74 |
| growth | 3 | 0 | not measured | n/a |
| mobile | 1 | 0 | not measured | n/a |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| sonar.projects | Projects in the baseline | 9 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.projects` |
| sonar.coverage-mean | Mean overall coverage (%) | 68.8 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.coverage-mean` |
| sonar.new-code-meets | Repos whose new code meets the gate's bar | 4 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.new-code-meets` |
| sonar.new-code-below | Repos whose new code is below the bar | 4 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.new-code-below` |
| sonar.no-real-bar | Repos whose coverage condition can't fail | growth-web | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.no-real-bar` |
| sonar.blocker-critical | Blocker + critical issues, all repos | 23 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.blocker-critical` |
| sonar.payments-api.new-coverage | payments-api new-code coverage (%) | 61 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.payments-api.new-coverage` |
| sonar.growth-web.new-coverage | growth-web new-code coverage (%) | 48 | `quality.sonar` | `python scripts/sonar-baseline.py --fact sonar.growth-web.new-coverage` |
| mutation.ledger.status | Ledger projects with mutation testing | 2 of 3 | `quality.sonar` | `python scripts/sonar-baseline.py --fact mutation.ledger.status` |
| mutation.platform.status | Platform projects with mutation testing | 1 of 2 | `quality.sonar` | `python scripts/sonar-baseline.py --fact mutation.platform.status` |
| mutation.growth.status | Growth projects with mutation testing | not measured | `quality.sonar` | `python scripts/sonar-baseline.py --fact mutation.growth.status` |
| mutation.mobile.status | Mobile projects with mutation testing | not measured | `quality.sonar` | `python scripts/sonar-baseline.py --fact mutation.mobile.status` |
