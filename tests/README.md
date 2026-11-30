# Tests

Everything here is fictional. It tests that skills read their data through the
config (see `CLAUDE.md` → Data, and `docs/SOURCES.md`) and still give the same
answers they gave when they read `mock-data/` paths directly.

## Mechanical tests — run any time

```
python tests/run-tests.py
```

Every check names its own config, so the result is the same whatever config is active: the config checks pass `--config`, and `HELM_CONFIG` is removed from every step's environment.

| Check | What it proves |
|---|---|
| `scripts/check-fixtures.py` | The mock data's summary totals match its detail rows |
| `scripts/check-config.py --strict` on the example config | Every key is set, every path exists, no skill or template names a `mock-data/` path, reports land somewhere git ignores |
| Each file in `configs/` | The negative configs fail with the expected error, and only that error; the positive ones pass |
| `--skills tests/skills-bad` | Four broken skill files — an unknown key, no "Data it reads", an empty group in a `*` bullet, a Windows-style mock path — are each caught once (E3 x3, E5) |
| `test_equivalence.py` | Every skill reads exactly the files it read before the change (commit `49b3387`), resolved through the example config, and no old single-file read has silently become a whole multi-file key. The deliberate widenings are listed in the script by source key (plus keys the company TODO plan added), so a new fixture file under an allowed key is not a widening |

## Test configs (`configs/`)

Each is `helm.config.example.toml` with one change.

| Config | Change | Expected |
|---|---|---|
| `bad-kind.toml` | a source with `kind = "spreadsheet"` | fails, E1 |
| `missing-field.toml` | a `file` source with no `path` | fails, E1 |
| `bad-today.toml` | `today` is not a date | fails, E1 |
| `missing-path.toml` | a path that doesn't exist | fails, E2 |
| `unknown-key.toml` | a key not in `docs/SOURCES.md` | fails, E3 |
| `missing-key.toml` | `career.retention-signals` left out | fails, E4 |
| `outdir-not-ignored.toml` | `output_dir = "reports/"` | fails, E6 |
| `command-confirm.toml` | a `command` source ending `--confirm` (output outside the repo, so E9 stays quiet) | warns W1; fails with `--strict` |
| `fields-not-strings.toml` | a `fields` map with a number for a value | fails, E1 |
| `fields-onto-dropped.toml` | a `fields` map that renames onto `performance`, which `career.engineers` drops | fails, E1 |
| `real-outdir-command.toml` | a `command` source (real data) with `output_dir = ".untracked/"` | fails, E9 (even though git ignores it) |
| `real-outdir-path.toml` | a `docs` path outside `mock-data/` and `tests/` with `output_dir = ".untracked/"` | fails, E9 |
| `fields-map.toml` | `knowledge.ownership` from `fixtures/ownership-other-names.json`, renamed by a `fields` map | passes; the loader test reads it |
| `partial.toml` | `career.retention-signals = none` | passes; used by the `none` skill run |
| `docs-sample.toml` | `knowledge.ownership` from `docs-sample/system-ownership.md` | passes; used by the `docs` skill run |
| `outdir.toml` | `output_dir = "~/.helm-test-output/"` | passes; used by the output skill run |

E7 (local config not git-ignored, or tracked by git anyway) is a property of the repo, not of a config,
so no config file tests it; `tests/bughunt/test_hb_check_config_gates.py` (HB-001) does. E7's other
half (a real config saved in the repo under another name) skips configs in `tests/` and `mock-data/`, so
the configs here may model real ones; `tests/bughunt/test_hb_a_config.py` (HB-122) tests it. E8 (a key in
`docs/SOURCES.md` with no valid `Tier:` or `Drop fields:` line, or defined twice) is a property of that file, so
`features/test_change_b.py` tests it with altered copies passed through `--sources`. The full list of
codes is in `scripts/check-config.py`'s docstring.

Every test config lists every key. When a key is added to `docs/SOURCES.md`, add its line to each
config here too (one line per file, the same line as in `helm.config.example.toml`).

## Feature tests (`features/`)

One `test_<id>.py` per feature of `plans/todo-list-features.md`, run by `run-tests.py`
(`python -m unittest discover -s tests/features`). Fixtures they use live in `fixtures/`.
A test that asserts what a script does when `output_dir` holds no earlier file (no
world-model snapshot, no flow baseline) runs it with `helm_test_support.clean_config()`, an
example config whose `output_dir` is an empty temporary folder, so skill runs that wrote to the
repo's `.untracked/` can't change the result.

## Skill-run tests — need a model

These run real skills, so they need a Claude session. Run each one with the config
named (tell the session `HELM_CONFIG=<config>`). Never read `baseline/` during a run.

| Test | Run | Pass when |
|---|---|---|
| After | the six skills in `baseline/` with the example config | the **firm** numbers in `baseline/key-numbers.md` all match (wording can differ) |
| `none` | `knowledge-map all` with `configs/partial.toml` | the report says retention data is missing and skips the flight-risk adjustment; it does not guess |
| `docs` | `knowledge-map all` with `configs/docs-sample.toml` | the bus-factor ranking of the five systems the sample covers matches the baseline |
| Output | any skill with `configs/outdir.toml` | the report lands in `~/.helm-test-output/` and `git status` is unchanged |

`baseline/` holds the six reports taken on the skills before the config change,
and `key-numbers.md` lists what a re-run must reproduce.
