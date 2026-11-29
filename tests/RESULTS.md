# Test results — 2026-11-29 (v2.2.0, `feat/config-sources`)

## Mechanical — `python tests/run-tests.py`: 14/14 pass

check-fixtures, check-config (example config, strict), all 11 test configs (8 fail
with exactly the expected error, 3 pass), and the equivalence test (22/22 skills
read the same files as at `49b3387`; one allowed widening in `security-posture`).

## Skill runs

Each run was a fresh session that followed `CLAUDE.md`'s resolution rule and did
not see `tests/`. Reports went to `.untracked/config-test/` (inside the git-ignored
`output_dir`, so older reports with the same names weren't overwritten).

| Test | Result |
|---|---|
| After: `knowledge-map all` | **Pass, one tie-break miss.** All effective bus factors, the top 3, every transfer candidate, and the single flight-risk discount (Bella Cruz) match. Among the four systems tied at 1.5, the re-run put experimentation-platform (high) before settlement-engine (critical); the baseline put critical first |
| After: `flow-audit` | **Pass.** All DORA, WIP, say/do figures, Growth as furthest from healthy, and the auth-service-v2 slip (+28 days, 6 working days of buffer) match. Top intervention still targets auth-service-v2 with Tomás as owner (merges baseline #1 and #2 — the ranking the baseline marked soft) |
| After: `finops-review` | **Pass.** Every firm number matches |
| After: `retro sprint 2026-S18` | **Pass on numbers; two judgement differences.** All metrics and "0 of 4 landed" match. The re-run calls A3 (CI runner spike) *partial* where the baseline said *not landed*, and names "missing operational safety nets" as the third root cause where the baseline named Platform's release batching |
| After: `incident-review` | **One firm miss.** INC-247 scored 4/12 vs the baseline's 2/12 (both "deficient"); the runs disagree on two rubric dimensions (blameless 1 vs 0, customer impact 2 vs 1). The rubric text didn't change and both runs read the same files, so this is run-to-run judgement on an under-specified rubric, not a config effect. Everything else matches |
| After: `exec-brief --audience board` | **Pass.** Every firm number matches |
| `none`: `knowledge-map all`, `partial.toml` | **Pass.** Report says "No data for career.retention-signals: the flight-risk adjustment was skipped … no one was assumed to be a flight risk", and experimentation-platform stays at 2.0 instead of 1.5 |
| `docs`: `knowledge-map all`, `docs-sample.toml` | **Pass.** The five systems in the wiki-style sample rank exactly as in the baseline (payment-intents-api, ci-cd-pipeline, data-warehouse-and-pipelines, auth-service, experimentation-platform), with the same effective bus factors; the report lists the fields the doc couldn't supply |
| Output: `support-triage`, `outdir.toml` | **Pass.** Report written to `~/.helm-test-output/support-triage-2026-09-01.md`, first line `Config: tests/configs/outdir.toml`; `git status` unchanged by the runs |

Every report started with the right `Config:` line.

## Open from these results

- `incident-review`'s rubric doesn't pin down when a single person-focused line makes
  "blameless" 0 vs 1, or what "solid" customer impact needs for an internal incident.
  Two runs on identical input gave 2/12 and 4/12.
- `knowledge-map` doesn't state the tie-break inside an effective-bus-factor tier.
