# Plan: config-driven data sources

Status: implemented on `feat/config-sources` (v2.2.0) · Written 2026-11-29 · Branch to build on: `feat/config-sources`

## Intent

Today every Helm skill hard-codes `mock-data/...` paths (122 references across the
22 `SKILL.md` files). That ties Helm to its test department. This change puts a
**config file between the skills and the data**: skills ask for a named source
(`knowledge.ownership`), and the config says where it lives.

- The **committed example config** points every source at `mock-data/`. Helm behaves
  exactly as it does today, and `mock-data/` becomes the test data.
- A **git-ignored local config** points sources at a real workspace (local docs,
  a read-only CLI, a connected MCP service), or marks them `none`.

The local config, the real data it points at, and the reports it produces never
enter this repo.

## Scope

In:
- Config format, resolution rule, and the source inventory (`docs/SOURCES.md`)
- Rewriting all 22 skills to use source keys instead of paths
- `scripts/check-config.py` plus test configs that prove it catches mistakes
- Heavy testing against `mock-data/` (see "Testing")
- Doc updates: `CLAUDE.md`, `README.md`, `docs/ARCHITECTURE.md`, `docs/FEATURES.md`
  (if it names paths), `ROADMAP.md`, `CHANGELOG.md`, `templates/support-triage.md`

Out:
- Any real data or a real local config. Build and test with `mock-data/` and the
  fictional samples in `tests/` only
- Building real connectors. The config *describes* `command` and `mcp` sources;
  nothing here calls a real system
- Rewriting skill phases for real-data layouts. That is per-skill work later

## Design

### Files

| File | Committed? | Purpose |
|---|---|---|
| `helm.config.example.toml` | yes | Every source → `mock-data/`. The default and the test config |
| `helm.config.local.toml` | **no** (add to `.gitignore`) | A user's real sources |
| `docs/SOURCES.md` | yes | The interface: each source key, what it represents, and the fields skills rely on |
| `scripts/check-config.py` | yes | Validates a config and the skills against it |
| `tests/configs/*.toml`, `tests/docs-sample/` | yes | Fictional configs and docs for negative and `docs`-kind tests |

TOML, because Python 3.11+ reads it with the standard library (`tomllib`) and it
allows comments. No new dependencies.

### Resolution rule (goes in `CLAUDE.md`, a few lines)

1. If `helm.config.local.toml` exists, use it. Otherwise use `helm.config.example.toml`.
   The env var `HELM_CONFIG=<path>` overrides both (used by the tests).
2. At the start of a skill, read the config, then the `context` files it lists.
3. Each "Data it reads" line names a source key. Resolve it through the config.
4. `kind = "none"`, or a key missing from the config: say "no data for <key>" in the
   report and skip what depends on it. Never fill the gap from memory or mock data.
5. Write reports to `output_dir`, not a hard-coded `.untracked/`.
6. State which config was used in the report header (`Config: example` / `local`).

### Config schema

```toml
# helm.config.example.toml
name = "mock"
today = "2026-09-01"          # the date the data is "as of"; local configs omit it (= real today)
output_dir = ".untracked/"
context = []                  # files read before any skill runs (team names, terms, rules)
private = []                  # paths that may be read but never sent to an external tool

[sources]
"knowledge.ownership" = { kind = "file", path = "mock-data/knowledge/ownership.json" }
"incidents.postmortems" = { kind = "glob", path = "mock-data/incidents/INC-*.md" }
# ... one line per key in the inventory below
```

Source kinds:

| kind | Fields | Meaning |
|---|---|---|
| `file` | `path` | One file in the fixture layout |
| `glob` | `path` | Several files in the fixture layout |
| `docs` | `path` (file, folder or glob), `notes` | Documents in some other layout. The skill reads them and pulls out the fields listed in `docs/SOURCES.md`; `notes` says where to look |
| `command` | `run`, `notes` | A read-only CLI whose output is the data. Must not change anything |
| `mcp` | `server`, `notes` | A connected MCP service, read operations only |
| `none` | — | No data yet |

Paths in the example config are repo-relative. Paths in a local config may be absolute.

Read-only is a rule for every kind: no config entry can make a skill write to a
real system. `check-config.py` warns on `command` entries that contain obvious write
verbs (`create`, `update`, `delete`, `transition`, `--confirm`, `push`, `send`).

### Source inventory (36 keys, from `mock-data/`)

| Key | Mock path |
|---|---|
| `architecture.service-map` | `architecture/service-map.json` |
| `calendar.business-events` | `calendar/business-events.json` |
| `career.engineer-ladder` | `career/engineer-ladder.md` |
| `career.engineers` | `career/engineers.json` |
| `career.lead-ladder` | `career/lead-ladder.md` |
| `career.lead-levels` | `career/lead-levels.json` |
| `career.retention-signals` | `career/retention-signals.json` |
| `finops.cloud-spend` | `finops/cloud-spend.json` |
| `finops.commitments` | `finops/commitments.json` |
| `finops.unit-economics` | `finops/unit-economics.json` |
| `finops.waste` | `finops/waste.json` |
| `hiring.pipeline` | `hiring/pipeline.json` |
| `incidents.postmortems` | `incidents/INC-*.md` |
| `incidents.oncall-rota` | `incidents/oncall-rota.json` |
| `initiatives` | `initiatives/*.json` |
| `knowledge.ownership` | `knowledge/ownership.json` |
| `leads.profiles` | `leads/*.md` |
| `meetings` | `meetings.json` |
| `metrics.dora` | `metrics/dora.json` |
| `metrics.flow` | `metrics/flow.json` |
| `metrics.standards` | `metrics/standards.json` |
| `okrs` | `okrs/okrs.json` |
| `org` | `org.json` |
| `planning.capacity` | `planning/capacity.json` |
| `planning.roadmap-candidates` | `planning/roadmap-candidates.json` |
| `quality.adr-log` | `quality/adr-log.json` |
| `quality.quality-signals` | `quality/quality-signals.json` |
| `quality.shift-left` | `quality/shift-left.json` |
| `quality.tech-debt` | `quality/tech-debt.json` |
| `retros` | `retros/*.md` |
| `risks.register` | `risks/register.json` |
| `runbooks` | `runbooks/*.md` |
| `security.posture` | `security/posture.json` |
| `support.tickets` | `support/tickets.json` |
| `vendors.usage-history` | `vendors/usage-history.json` |
| `vendors.vendors` | `vendors/vendors.json` |

**Groups:** skills that read a whole folder today (`mock-data/finops/*`,
`mock-data/metrics/*`, `mock-data/quality/*.json`, `mock-data/incidents/*`) name a
group instead, such as `finops.*`. A group resolves to every key with that prefix.
Use groups only where a skill already reads the whole folder; don't widen any reads.

Build `docs/SOURCES.md` from `mock-data/README.md` (the data dictionary). For each
key: one line on what it represents, and the fields skills depend on. For
`knowledge.ownership`, for example, that's system, criticality, primary/secondary
owners, and depth. This is what a `docs`-kind source must be able to supply, and it
replaces the "same shape as the fixture" adapter idea in `docs/ARCHITECTURE.md`.

### Mock-specific text inside skills

Some skill phases name mock entities as worked examples: `INC-247` (3), `INC-252` (2),
`bella-cruz` (2), `tomas-guerrero` (2), `unified-checkout` (2). With a real config
these read as facts about the real department. Reword each as a clearly marked
example ("e.g., in the mock data, …") or move it to the test expectations. Don't
delete the reasoning it illustrates.

`scripts/check-fixtures.py` sets `TODAY = 2026-09-01` for the mock data. Skills should
take "today" from the config's `today`, or the real date when it's absent.

## `scripts/check-config.py`

Stdlib only. `python scripts/check-config.py [--config PATH]`; exits non-zero on any error.

Errors:
1. The config doesn't parse, or a source has an unknown `kind` or a missing required field
2. A `file`/`glob`/`docs` path doesn't exist or matches nothing
3. A skill names a source key that isn't in `docs/SOURCES.md`
4. A key in `docs/SOURCES.md` is missing from the config (each key must be set, even if to `none`)
5. Any `SKILL.md` or template still contains `mock-data/` (only the example config, the
   data dictionary, the docs and the checks may name it)
6. `output_dir` is inside the repo but not git-ignored
7. `helm.config.local.toml` is not in `.gitignore`

Warnings:
- A `command` entry contains a write verb (see the schema)
- A `private` path overlaps the repo (real private data should never be in the repo)
- A source set to `none` is a skill's only input, so that skill can't run at all

Print a table at the end: skill → sources → resolved / none / missing.

## Testing

Build tests before the rewrite so they catch mistakes in it.

1. **Baseline.** On `main`, before changing anything, run 6 representative skills on
   the mock data and save their reports to `tests/baseline/` (committed; fictional data):
   `knowledge-map all`, `flow-audit`, `finops-review`, `retro`, `incident-review`,
   `exec-brief --audience board` (this one composes others). Record the key numbers
   from each in `tests/baseline/key-numbers.md`.
2. **Resolution equivalence (mechanical, all 22 skills).** A test script reads each
   skill's mock paths from the `main` version (`git show main:.claude/skills/<s>/SKILL.md`),
   and each skill's source keys from the new version resolved through the example
   config. The two file sets must be identical for every skill. This proves the rewrite
   didn't drop or widen any input without running 22 skills.
3. **Checks pass.** `check-config.py` (example config) and `check-fixtures.py` both exit 0.
4. **Negative configs.** One config per error in `tests/configs/`, each must fail
   `check-config.py` with the expected message: bad kind, missing path, missing key,
   `output_dir` inside the repo and not ignored, a `command` with `--confirm`.
   A wrapper runs them all and reports pass/fail.
5. **`none` handling.** Run `knowledge-map all` with `tests/configs/partial.toml`
   (`career.retention-signals = none`). The report must say retention data is missing
   and skip the flight-risk adjustment, not invent it.
6. **`docs` kind.** `tests/docs-sample/` holds a fictional Markdown write-up of system
   ownership in a different layout from `ownership.json`. Run `knowledge-map all` with
   `tests/configs/docs-sample.toml`. The report must reach the same bus-factor
   ranking as the baseline for the systems the sample covers.
7. **After.** Re-run the 6 baseline skills with the example config. Key numbers must
   match `tests/baseline/key-numbers.md`. Wording can differ.
8. **Output and privacy.** With `tests/configs/outdir.toml` (`output_dir` = a temp
   folder outside the repo), confirm the report lands there and `git status` is clean.

## Steps

| # | Step | Model | Rough cost |
|---|---|---|---|
| 1 | Branch `feat/config-sources`; baseline runs (test 1) | Sonnet | 6 skill runs, the largest cost |
| 2 | `docs/SOURCES.md` from `mock-data/README.md` | Sonnet | small |
| 3 | `helm.config.example.toml`, `.gitignore`, resolution rule in `CLAUDE.md` | Sonnet | small |
| 4 | `check-config.py` + negative configs + equivalence script (tests 2–4) | Opus | medium |
| 5 | Rewrite 22 skills' "Data it reads" + `.untracked/` → `output_dir` (86 mentions) + mock-name examples | Sonnet | medium, mechanical; re-run test 2 after each pillar |
| 6 | `none`, `docs`, after and output tests (tests 5–8) | Sonnet | 4–8 skill runs |
| 7 | Docs: `ARCHITECTURE.md` (replace "Going from mock to real"), `README.md`, `ROADMAP.md`, `CHANGELOG.md` | Sonnet | small |
| 8 | Independent review: a fresh agent checks the diff against this plan and the test results | Opus | small |
| 9 | PR that leads with intent; link this plan | — | — |

Step 5 is mechanical. A script can make the path → key replacement where a line has
a single path; review the rest by hand.

## Definition of done

- [x] No `mock-data/` left in any `SKILL.md` or template (check 5)
- [x] `check-config.py` and `check-fixtures.py` pass on the example config
- [x] Equivalence test passes for all 22 skills
- [x] Every negative config fails with the expected message
- [ ] Baseline key numbers match after the change — **not fully met**: 3 firm judgement items differed (see `tests/RESULTS.md`); none traces to the config change
- [x] `none`, `docs` and `output_dir` tests behave as described
- [x] `helm.config.local.toml` is git-ignored; `git status` is clean after every test run
- [x] Docs updated; `CHANGELOG.md` entry; Roadmap "Live connectors" reworded as "write a local config entry per source"

## Open questions for Marc

1. Group keys (`finops.*`): fine, or should every skill list each source it reads?
2. Should `tests/baseline/` reports be committed (they're fictional) or kept in `.untracked/`?
3. `context` files: read for every skill, or only the ones that name people and teams?
