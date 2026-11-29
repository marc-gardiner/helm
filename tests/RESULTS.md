# Test results — 2026-11-29 (v2.2.0, `feat/config-sources`)

## Mechanical — `python tests/run-tests.py`: 15/15 pass

check-fixtures, check-config (example config, strict), all 11 test configs (8 fail
with exactly the expected error, 3 pass), the 4 broken skill files (each caught
once), and the equivalence test (22/22 skills read the same files and keys as at
`49b3387`, apart from the listed widenings in `security-posture` and
`operating-rhythm`).

## Skill runs

Each run was a fresh session that followed `CLAUDE.md`'s resolution rule and did
not see `tests/`. The six "after" runs and the `none`/`docs` runs were told to write
to `.untracked/config-test/` (inside the git-ignored `output_dir`) so older reports
with the same names weren't overwritten — so they did not exercise rule 6 (write to
`output_dir`); only the output test did.

**Summary: 3 of 6 "after" runs reproduce every firm number; 3 firm items missed
across the other three (below). None traces to the config change** — the equivalence
test shows each skill reads the same data as before, and the missed items are
judgement calls the skill text doesn't pin down. The Definition-of-done line
"baseline key numbers match" is therefore **not fully met**.

| Test | Result |
|---|---|
| After: `knowledge-map all` | **Fail — one firm miss (tie-break).** All effective bus factors, the top 3, every transfer candidate, and the single flight-risk discount (Bella Cruz) match. Among the four systems tied at 1.5, the re-run put experimentation-platform (high) before settlement-engine (critical); the baseline (and `key-numbers.md`) put critical first. The skill doesn't state the tie-break inside a tier |
| After: `flow-audit` | **Pass.** All DORA, WIP, say/do figures, Growth as furthest from healthy, and the auth-service-v2 slip (+28 days, 6 working days of buffer) match. Top intervention still targets auth-service-v2 with Tomás as owner (merges baseline #1 and #2 — the ranking the baseline marked soft) |
| After: `finops-review` | **Pass.** Every firm number matches |
| After: `retro sprint 2026-S18` | **Fail — one firm miss (third root cause).** All metrics and "0 of 4 landed" match. The re-run calls A3 (CI runner spike) *partial* where the baseline said *not landed*, and names "missing operational safety nets" as the third root cause where the baseline named Platform's release batching (firm in `key-numbers.md`) |
| After: `incident-review` | **Fail — one firm miss (INC-247 score).** INC-247 scored 4/12 vs the baseline's 2/12 (both "deficient"); the runs disagree on two rubric dimensions (blameless 1 vs 0, customer impact 2 vs 1). The rubric text didn't change and both runs read the same files, so this is run-to-run judgement on an under-specified rubric, not a config effect. Everything else matches |
| After: `exec-brief --audience board` | **Pass.** Every firm number matches |
| `none`: `knowledge-map all`, `partial.toml` | **Pass.** Report says "No data for career.retention-signals: the flight-risk adjustment was skipped … no one was assumed to be a flight risk", and experimentation-platform stays at 2.0 instead of 1.5 |
| `docs`: `knowledge-map all`, `docs-sample.toml` | **Pass.** The five systems in the wiki-style sample rank exactly as in the baseline (payment-intents-api, ci-cd-pipeline, data-warehouse-and-pipelines, auth-service, experimentation-platform), with the same effective bus factors; the report lists the fields the doc couldn't supply |
| Output: `support-triage`, `outdir.toml` | **Pass.** Report written to `~/.helm-test-output/support-triage-2026-09-01.md`, first line `Config: tests/configs/outdir.toml`; `git status` unchanged by the runs |

Every report carried the right `Config:` line (most as line 1; the retro run put it under the title, as the template does — `CLAUDE.md` rule 7 now says "directly under the report's title").

## Open from these results

- `incident-review`'s rubric doesn't pin down when a single person-focused line makes
  "blameless" 0 vs 1, or what "solid" customer impact needs for an internal incident.
  Two runs on identical input gave 2/12 and 4/12.
- `knowledge-map` doesn't state the tie-break inside an effective-bus-factor tier.
- `retro` lets two runs name a different third root cause from the same data; the
  skill doesn't say how many root causes to name or how to pick them.
