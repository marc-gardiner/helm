# Repo standards — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `repos.settings`, `quality.sonar`, `ci.usage`

## Summary
- **Main finding:** 13 gaps across 8 of 9 repos; only mobile-app passes every check. The one to fix first: auth-service lets merges into `main` through without the quality gate.
- **Headline numbers:** failing checks — 13 (`repos.settings`, `quality.sonar`, `ci.usage`); Growth 7, Ledger 3, Platform 3, Mobile 0
- **Decisions asked for:** each team lead approves (or rejects) the fixes for their repos before next month's run
- **Open questions:** does the payments-api release workflow need full history for tags? (the Ledger lead)

## Scorecard

| Repo | Gate on protected | Release scanned | Gate can fail | Scanner | Dependabot | CODEOWNERS | PR template | Branches | Cancel in progress | Shallow checkout | Linux runners | No duplicate checks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| payments-api | pass | n.a. | pass | pass | pass | pass | pass | pass | pass | **fail** | pass | **fail** |
| settlement-engine | pass | **fail** | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass |
| web-checkout | pass | n.a. | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass |
| auth-service | **fail** | n.a. | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass |
| ci-pipeline | pass | n.a. | pass | n.a. | pass | **fail** | pass | pass | pass | pass | **fail** | pass |
| growth-web | pass | n.a. | **fail** | pass | pass | pass | pass | **fail** | **fail** | pass | pass | pass |
| experimentation | pass | n.a. | pass | **fail** | pass | pass | **fail** | pass | pass | pass | pass | pass |
| data-pipelines | pass | n.a. | pass | **fail** | **fail** | pass | pass | pass | pass | pass | pass | pass |
| mobile-app | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass |

## Changes since last run

First run: no earlier scorecard in the output folder. Next month's run diffs against `.untracked/repo-standards-2026-09-01.json`.

## Gaps by owning team

| Team | Repo | Check | Detail | Why it matters |
|---|---|---|---|---|
| growth | data-pipelines | dependabot | alerts off | vulnerable dependencies go unseen |
| growth | data-pipelines | scanner-current | 4.8.0 vs 5.0.1 | results not comparable with the other projects |
| growth | experimentation | pr-template | none | reviews start without the checklist |
| growth | experimentation | scanner-current | 4.8.0 vs 5.0.1 | as above |
| growth | growth-web | branch-count | 87 branches | stale work hides in old branches |
| growth | growth-web | cancel-in-progress | `ci.yml` | superseded runs burn minutes (see `finops-review`) |
| growth | growth-web | gate-can-fail | gate "Growth fast lane": `new_coverage lt 0` | the gate passes whatever the coverage |
| ledger | payments-api | no-duplicate-checks | `pr-checks.yml` (44 min) | the same checks run twice per commit |
| ledger | payments-api | shallow-checkout | `release.yml` | every release run clones the full history |
| ledger | settlement-engine | release-scanned | `release/*` | release lines ship unscanned |
| platform | auth-service | gate-required | `main` | merges skip the quality gate |
| platform | ci-pipeline | codeowners | none | no automatic reviewer for the pipeline |
| platform | ci-pipeline | linux-runners | `tools.yml` | Windows minutes cost twice the Linux rate |

## Proposed fixes for approval

| # | Repo | Change | Owning team | Approved? |
|---|---|---|---|---|
| 1 | auth-service | Add `sonar/quality-gate` to the required checks on `main` | platform | |
| 2 | growth-web | Replace the `new_coverage lt 0` condition so the gate can block a merge | growth | |
| 3 | settlement-engine | Add `release/*` to the sonar workflow's branches | ledger | |
| 4 | data-pipelines | Turn on Dependabot alerts | growth | |
| 5 | ci-pipeline | Add a CODEOWNERS file naming the owning team | platform | |
| 6 | experimentation | Add a PR template | growth | |
| 7 | growth-web | Set `cancel-in-progress: true` on `ci.yml`; delete merged and stale branches | growth | |
| 8 | payments-api | Drop or merge `pr-checks.yml`; shallow checkout on `release.yml` unless tags need history | ledger | |
| 9 | ci-pipeline | Move `tools.yml` to Linux if nothing in it needs Windows | platform | |
| 10 | experimentation, data-pipelines | Upgrade the scanner to 5.0.1 | growth | |

No data: merged / stale branch counts (the source has a total only); ci-pipeline doesn't report its scanner version.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| repo-standards.repos | Repos scored | 9 | `repos.settings` | `python scripts/repo-standards.py --fact repo-standards.repos` |
| repo-standards.fails | Failing repo x check cells | 13 | `repos.settings` | `python scripts/repo-standards.py --fact repo-standards.fails` |
| repo-standards.team.growth.fails | Gaps in Growth repos | 7 | `repos.settings` | `python scripts/repo-standards.py --fact repo-standards.team.growth.fails` |
| repo-standards.team.ledger.fails | Gaps in Ledger repos | 3 | `repos.settings` | `python scripts/repo-standards.py --fact repo-standards.team.ledger.fails` |
| repo-standards.team.platform.fails | Gaps in Platform repos | 3 | `repos.settings` | `python scripts/repo-standards.py --fact repo-standards.team.platform.fails` |
| repo-standards.scanner-current.failing | Projects behind the newest scanner | data-pipelines, experimentation | `quality.sonar` | `python scripts/repo-standards.py --fact repo-standards.scanner-current.failing` |
| repo-standards.newest-scanner | Newest scanner version in use | 5.0.1 | `quality.sonar` | `python scripts/repo-standards.py --fact repo-standards.newest-scanner` |
| repo-standards.no-duplicate-checks.failing | Repos running duplicate checks | payments-api | `ci.usage` | `python scripts/repo-standards.py --fact repo-standards.no-duplicate-checks.failing` |
