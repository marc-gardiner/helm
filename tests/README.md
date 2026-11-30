# Tests

Everything here is fictional. It tests that skills read their data through the
config (see `CLAUDE.md` → Data, and `docs/SOURCES.md`) and still give the same
answers they gave when they read `mock-data/` paths directly.

## Mechanical tests — run any time

```
python tests/run-tests.py
```

| Check | What it proves |
|---|---|
| `scripts/check-fixtures.py` | The mock data's summary totals match its detail rows |
| `scripts/check-config.py --strict` on the example config | Every key is set, every path exists, no skill or template names a `mock-data/` path, reports land somewhere git ignores |
| Each file in `configs/` | The negative configs fail with the expected error, and only that error; the positive ones pass |
| `--skills tests/skills-bad` | Four broken skill files — an unknown key, no "Data it reads", an empty group in a `*` bullet, a Windows-style mock path — are each caught once (E3 x3, E5) |
| `test_equivalence.py` | Every skill reads exactly the files it read before the change (commit `49b3387`), resolved through the example config, and no old single-file read has silently become a whole multi-file key. The deliberate widenings (`security-posture`, `operating-rhythm`) are listed in the script |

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
| `command-confirm.toml` | a `command` source ending `--confirm` | warns W1; fails with `--strict` |
| `partial.toml` | `career.retention-signals = none` | passes; used by the `none` skill run |
| `docs-sample.toml` | `knowledge.ownership` from `docs-sample/system-ownership.md` | passes; used by the `docs` skill run |
| `outdir.toml` | `output_dir = "~/.helm-test-output/"` | passes; used by the output skill run |

E7 (local config not git-ignored, or tracked by git anyway) is a property of the repo, not of a config,
so no config file tests it; `tests/bughunt/test_hb_check_config_gates.py` (HB-001) does. The full list of codes is in `scripts/check-config.py`'s
docstring.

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
