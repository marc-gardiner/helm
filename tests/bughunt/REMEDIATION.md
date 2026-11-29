# Bug-hunt remediation — bug loop 2026-11-29

This file is the instruction sheet for the fix sessions of the 2026-11-29 bug loop
(branch `fix/bug-loop-2026-11-29`). Each bug below has a failing repro test in
`tests/bughunt/test_hb_*.py`. The tests check for the **correct** behaviour, so they fail
until the bug is fixed. They are gated: they are skipped unless `HELM_BUGHUNT=1` is set, so
`python tests/run-tests.py` stays green. To fix a bug: run its test with the gate on and
watch it fail, make the fix, watch it pass, then remove the `@bughunt` line so it becomes a
permanent regression test (keep its `# HB-0xx:` comment). Batches are added below as the
loop runs.

```
HELM_BUGHUNT=1 python -m unittest discover -s tests/bughunt -p "test_hb_check_config_*.py" -v
python -m unittest discover -s tests/bughunt -p "test_hb_check_config_*.py"     # gate off: all skipped
```

---

## Batch 1 — `scripts/check-config.py`: privacy and read-only gates, validation false passes and crashes

Test files: `tests/bughunt/test_hb_check_config_gates.py` (HB-001 to HB-004) and
`tests/bughunt/test_hb_check_config_validation.py` (HB-005 to HB-012). Every test builds its
configs and skill folders in a temporary folder; HB-001 builds a small throwaway git repo
there with a copy of the checker, so it can commit a local config without touching this repo.

Line numbers are for `scripts/check-config.py` at commit `8954131`.

### Fix groups and order

| Order | Group | Bugs | Model | Why this order |
|---|---|---|---|---|
| 1 | Local config tracked by git | HB-001 | sonnet | Privacy false pass: real config gets committed while the checker says all is well |
| 2 | Read-only check (W1) | HB-002, HB-003, HB-004 | opus | One regex/tokeniser change shared by all three; needs judgement on which words count and on false alarms |
| 3 | Reading input safely | HB-005, HB-006, HB-007, HB-008, HB-011 | sonnet | All in `load()`, the skill/template readers and E5's message; small `try`/type checks |
| 4 | Printing safely | HB-009 | sonnet | One line in `main()`; do after group 3 so new messages are covered |
| 5 | Path checks | HB-010, HB-012 | sonnet | Both change how E2 decides a path has files; add one helper used by `check_sources` |

---

### HB-001 · E7 passes when `helm.config.local.toml` is in `.gitignore` but git already tracks it

- **Anchor:** `scripts/check-config.py:181` (`git_ignored` runs `git check-ignore --no-index`), used by `check_local_ignored` at `scripts/check-config.py:368-371`.
- **Failure scenario:** The `.gitignore` line `helm.config.local.toml` is present, but the file is tracked anyway — someone ran `git add -f helm.config.local.toml`, or committed it before the ignore line was added. `git check-ignore --no-index` only asks "does a pattern match this name?" and ignores whether git already tracks the file, so it answers "ignored" and E7 stays silent. The checker prints `0 error(s)` while every edit to the real config (real paths, real commands, real server names) goes into the next commit. Expected: `ERROR [E7]` and exit 1. Test: `TestHB001.test_tracked_local_config_fails_e7`.
- **Rule broken:** the docstring, `scripts/check-config.py:34` ("E7 helm.config.local.toml is not git-ignored") and the comment at `:367` ("the local config must never be committed"); `helm.config.example.toml:8-10` ("The local config, the data it points at, and the reports it produces never enter this repo"); `CLAUDE.md:47` ("a user's real sources, git-ignored").
- **Kind:** functional (privacy / repo boundary — a false pass).
- **Fix:** add a helper `git_tracked(path)` that runs `git ls-files --error-unmatch -- <path>` in `REPO` (exit 0 = tracked, 1 = not tracked, anything else or `FileNotFoundError` = can't tell, return `None`). In `check_local_ignored`, after the existing ignore check, add: if `git_tracked(LOCAL_CONFIG)` is `True`, report `E7` with a message like "helm.config.local.toml is tracked by git even though it is ignored - run `git rm --cached helm.config.local.toml`". Leave `--no-index` alone in `git_ignored` (E6 probes a file that never exists, so it does no harm there). Why it works: `ls-files` answers the question that matters — "will git commit this file?" — instead of "does a pattern match its name?". Update the E7 line in the docstring to "is not git-ignored, or git tracks it anyway".
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Status:** fixed. Added `git_tracked()` and the E7 tracked check as described; no ruling needed.
- **Greps run:** `check-ignore`, `no-index`, `tracked`, `git_ignored`, `E7`, `check_local_ignored` over CHANGELOG.md, ROADMAP.md, tests/RESULTS.md, plans/config-sources.md, ledger.md, debrief.md, the 2026-11 smoke-test summary; `git log feat/config-sources|main --oneline -i --grep` for each. No hits about this bug.

### HB-002 · W1 misses write words inside snake_case and camelCase names (`create_issue`, `updateCard`)

- **Anchor:** `scripts/check-config.py:74-76` (`WRITE_VERBS`), used at `:293-297`.
- **Failure scenario:** `run = "python jira.py create_issue --summary x"` or `run = "trello-cli updateCard --id 1 --list Done"`. The pattern wraps each verb in `\b` (a word boundary). Python counts `_` and letters as "word" characters, so there is no boundary between `create` and `_issue`, or between `update` and `Card`, and the verb is never found. The checker prints `0 error(s), 0 warning(s)` even with `--strict`. These are exactly the words W1 lists, in the way many CLIs and MCP tools spell them. Expected: `WARN  [W1] source 'hiring.pipeline' ...`, and exit 1 under `--strict`. Test: `TestHB002.test_write_word_inside_an_identifier_warns_w1`.
- **Rule broken:** docstring `:35` ("W1 a command source contains a write word (create, update, delete, ...)"); `CLAUDE.md:63` ("Sources are read-only, whatever the kind"); `plans/config-sources.md:93`.
- **Kind:** functional (read-only rule — a false pass).
- **Fix:** stop relying on `\b`. Split the `run` text into words first: split on anything that isn't a letter, then split camelCase humps (for example `re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", text)`), lower-case each piece, and warn if any piece is in a set of write words. Keep the separate `--confirm` check. Why it works: `create_issue` becomes `create`, `issue` and `updateCard` becomes `update`, `card`, so the listed verb is seen as a whole word. Do this together with HB-003 and HB-004 — they share the word set.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Status:** fixed. `WRITE_VERBS` regex replaced by `write_word()`: split on non-letters and camelCase humps, then look each lower-cased piece up in `WRITE_WORDS`; `--confirm` kept as its own check. Shared with HB-003 and HB-004.
- **Greps run:** `write word`, `write verb`, `WRITE_VERBS`, `W1`, `camel`, `snake`, `read-only` over the known sources and both branches' logs. Only the original feature descriptions hit; no known bug.

### HB-003 · W1's word list misses commands that obviously write (`curl -X POST`, `gh pr merge`, `rm -rf`, `git commit`, `kubectl apply`, `gh issue close`)

- **Anchor:** `scripts/check-config.py:74-76`.
- **Failure scenario:** each of these `run` values passes `--strict` with `0 error(s), 0 warning(s)`: `curl -X POST https://tickets.example.com/api/cards`, `gh pr merge 12 --auto`, `rm -rf ~/helm-data`, `git commit -am sync`, `kubectl apply -f deploy.yaml`, `gh issue close 4`. Every one changes a real system or deletes data, but none contains one of the seven listed words, so the read-only gate never fires. Expected: a W1 warning for each. Test: `TestHB003.test_common_write_commands_warn_w1` (one sub-test per command).
- **Rule broken:** `CLAUDE.md:53` and `:63` (`command`: "run it (read-only)"; "no config entry makes a skill change a real system"); `docs/SOURCES.md:10` and `:14`; `plans/config-sources.md:93` ("warns on `command` entries that contain obvious write verbs").
- **Kind:** functional (read-only rule — a false pass).
- **Fix:** grow the write-word set (after HB-002's word splitting) with the common ones: HTTP methods `post`, `put`, `patch` (`delete` is already there), and `merge`, `close`, `rm`, `del`, `remove`, `commit`, `apply`, `edit`, `move`, `archive`, `assign`, `comment`, `write`. Match whole words only, so `closed` or `--state=closed` don't fire. Keep W1 a warning, not an error — the comment at `:72-73` explains why (a person has to look). Update the docstring's W1 line to say "(create, update, delete, post, merge, rm, ...)".
- **Needs a ruling:** yes — which words go in the set. The rule ("obvious write verbs", `plans/config-sources.md:93`) is already stated; the fixer picks the list and records it here. **Needs an owner decision:** no.
- **Status:** fixed. **Ruling (word list):** `create update delete transition push send` (the original seven minus `--confirm`, which stays separate) plus `post put patch merge close rm del remove commit apply edit move archive assign`. Left out: `write` — curl's `--write-out` is a common read-only flag; `comment` — in notes it is nearly always the noun. `post-mortem`/`postmortem` is blanked before the scan so incident notes don't fire. `TestW1QuietOnReadOnly` proves `gh pr list --state=closed`, `git log`, a curl GET with `--write-out`, `aws ce get-cost-and-usage` and two read-only mcp notes stay quiet. W1 stays a warning.
- **Greps run:** as HB-002, plus `merge`, `POST`, `rm -rf` over the known sources. No hits.

### HB-004 · `mcp` sources get no read-only check at all

- **Anchor:** `scripts/check-config.py:293` (`if kind == "command" and "run" in src:` — the only read-only check).
- **Failure scenario:** `{ kind = "mcp", server = "trello", notes = "list the cards on the Hiring board, then update each card and delete the old comment" }`. For an `mcp` source, `notes` is the only place that tells the skill which operations to use, and here it tells it to write. `--strict` prints `0 error(s), 0 warning(s)`. Expected: a W1 warning, as a `command` with the same words would get. Test: `TestHB004.test_mcp_source_that_says_to_write_warns_w1`.
- **Rule broken:** `CLAUDE.md:53` ("`mcp`: read operations only") and `:63`; `docs/SOURCES.md:11` and `:14` ("Every kind is read-only").
- **Kind:** functional (read-only rule — a false pass).
- **Fix:** run the same write-word scan (HB-002/HB-003) over an `mcp` source's `server` and `notes` text, and report W1 with the field name in the message (for example `source 'x': mcp notes contain a write word 'update' - sources must be read-only`). Optional and cheap: scan a `command` source's `notes` too, since a skill follows those as instructions. Update the docstring's W1 line to "a command or mcp source contains a write word". False alarms (a note that says "never update anything") are acceptable for a warning.
- **Needs a ruling:** yes — whether to scan `notes` of `command` sources as well. The docs already say every kind is read-only, so warning on `mcp` is not a new rule. **Needs an owner decision:** no.
- **Status:** fixed. **Ruling:** scan an `mcp` source's `server` and `notes` with the same `write_word()` (no schema change — those are the only fields it has); one W1 per source, naming the field. A `command` source's `notes` are not scanned (kept to the stated bug; a note like "never delete" would false-alarm).
- **Greps run:** `mcp`, `read-only`, `read operations`, `W1`, `notes` over the known sources and both logs. Hits are only the feature descriptions; the backlog itself noted "`mcp` sources have no check at all". No known bug.

### HB-005 · `kind = ["file"]` (an array or table instead of a string) crashes with `TypeError: unhashable type`

- **Anchor:** `scripts/check-config.py:273-274` (`kind not in KINDS`, where `KINDS` is a dict).
- **Failure scenario:** `"org" = { kind = ["file"], path = "mock-data/org.json" }` or `kind = { name = "file" }`. Checking `kind not in KINDS` has to hash `kind`, and a list or dict can't be hashed, so Python raises `TypeError` and the run ends in a traceback with no error code. Expected: `ERROR [E1] source 'org': unknown kind ...` and exit 1. Test: `TestHB005.test_list_kind_is_e1_not_crash`. (Different from the plain-string source crash fixed in `73eea76`: there the whole source was a string; here the source is a table and only `kind` has the wrong type.)
- **Rule broken:** docstring `:24-27` ("Every message carries a code so tests can match it"; "E1 ... unknown field or kind").
- **Kind:** non-functional (operability — crash with no code).
- **Fix:** change the test to `if not isinstance(kind, str) or kind not in KINDS:`. Why it works: a non-string is never a known kind, and `isinstance` runs first so the dict lookup never sees an unhashable value.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `unhashable`, `kind not in`, `plain-string`, `crash` over the known sources and both logs. Only `73eea76` (plain-string source) hits — a different input.

### HB-006 · A config, skill or template that isn't UTF-8 crashes the checker with `UnicodeDecodeError`

- **Anchor:** `scripts/check-config.py:226-227` (`tomllib.load` decodes the bytes as UTF-8 and raises `UnicodeDecodeError`, which `load()` does not catch — it only catches `FileNotFoundError` and `TOMLDecodeError`); `:310` (`check_skills` reads each `SKILL.md`); `:347` (`check_no_mock_paths` reads skills and templates).
- **Failure scenario:** on Windows, PowerShell 5.1's `Set-Content` writes in the ANSI code page (cp1252) by default. A `helm.config.local.toml` written that way with one accented letter or an em dash in it (`name = "Café — test"`) makes the checker crash with a traceback. The same happens for a `SKILL.md` saved as cp1252 (tested via `--skills`). Expected: an `ERROR [E1]` line for the config (it can't be read as UTF-8), an `ERROR [E...]` line naming the `SKILL.md` for the skill, exit 1, no traceback. Tests: `TestHB006.test_non_utf8_config_is_e1_not_crash`, `TestHB006.test_non_utf8_skill_is_an_error_not_crash`.
- **Rule broken:** docstring `:24-27` (every message carries a code; E1 covers "config doesn't parse").
- **Kind:** non-functional (resilience — bad encoding; operability — crash with no code).
- **Fix:** in `load()`, read the bytes yourself, decode them (see HB-007 for `utf-8-sig`), and catch `UnicodeDecodeError` → `E1 "config is not UTF-8 text: <path>: <reason>"`; then `tomllib.loads(text)`. In `check_skills`, wrap the read: on `UnicodeDecodeError` report `E3 "skill '<name>': <path>/SKILL.md is not UTF-8 text"` and skip that skill. In `check_no_mock_paths`, do the same with `E5` for a template or skill it can't read (the file can't be checked for mock paths). Add both cases to the E1/E3/E5 lines of the docstring.
- **Needs a ruling:** which code for an unreadable skill/template (E3 and E5 suggested). **Needs an owner decision:** no.
- **Ruling (fixer):** E1 for the config, E3 for an unreadable skill, E5 for an unreadable template, as suggested. A skill that already got an E3 is skipped by the E5 pass, so one bad file gives one error line.
- **Greps run:** `UnicodeDecode`, `encoding`, `utf-8`, `cp1252`, `load(` over the known sources and both logs. No hits.

### HB-007 · A valid config saved with a UTF-8 byte-order mark is rejected as "does not parse"

- **Anchor:** `scripts/check-config.py:226-227`.
- **Failure scenario:** PowerShell 5.1's `Out-File -Encoding utf8` (and some editors) put three invisible bytes, the byte-order mark (BOM), at the start of a UTF-8 file. Take the example config, save it with a BOM, run `--strict`: the checker prints `ERROR [E1] config does not parse: ... Invalid statement (at line 1, column 1)`. Nothing is wrong with the config except those three bytes, and the message doesn't say so. Expected: `0 error(s), 0 warning(s)`, exit 0. Test: `TestHB007.test_utf8_bom_config_passes`.
- **Rule broken:** the runbook's "false fail on valid input"; the config's text is the same TOML a skill reads with no trouble.
- **Kind:** functional (false fail on valid input) — Windows-specific.
- **Fix:** decode the config bytes with `"utf-8-sig"` (which drops a leading BOM if there is one and is otherwise the same as UTF-8) and parse with `tomllib.loads`. Do this in the same change as HB-006.
- **Needs a ruling:** yes — the TOML spec doesn't say whether a BOM is allowed. Suggested ruling: accept it, because the owner's own shell writes it and no reader of the file is confused by it. **Needs an owner decision:** no.
- **Ruling (fixer):** accept a leading BOM, as suggested (`utf-8-sig`). Not a config-schema change: the file's fields are unchanged.
- **Greps run:** `BOM`, `utf-8`, `encoding`, `does not parse` over the known sources and both logs. No hits.

### HB-008 · `--config` (or `HELM_CONFIG`) naming a folder crashes with `PermissionError`

- **Anchor:** `scripts/check-config.py:226-230` (`open()` errors other than `FileNotFoundError` are not caught).
- **Failure scenario:** `python scripts/check-config.py --config tests/configs/` (a folder, for example from a typo or a half-typed path), or a config file the user can't read. On Windows `open()` of a folder raises `PermissionError` (on Linux, `IsADirectoryError`); neither is caught, so the run ends in a traceback. Expected: `ERROR [E1] config can't be read: <path>: <reason>`, exit 1. Test: `TestHB008.test_config_path_that_is_a_folder_is_e1_not_crash`.
- **Rule broken:** docstring `:24-27`.
- **Kind:** non-functional (operability — crash with no code; resilience — unreadable path).
- **Fix:** after the `FileNotFoundError` branch, add `except OSError as e: self.error("E1", f"config can't be read: {self.config_path}: {e.strerror or e}")` and `return False`. Why it works: `PermissionError` and `IsADirectoryError` are both kinds of `OSError`.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `permission`, `directory`, `config not found`, `--config`, `HELM_CONFIG` over the known sources and both logs. No hits about this.

### HB-009 · Printing a path or message with a character outside cp1252 crashes the checker when its output goes to a pipe on Windows

- **Anchor:** `scripts/check-config.py:408` (`print(f"Config: {shown} ...")`) and `:415-416` (`print(m)`).
- **Failure scenario:** when Python's output goes to a pipe or a file on Windows — which is how Claude Code's shell, CI, and `| more` run it — it writes in the ANSI code page, cp1252. cp1252 has no Cyrillic, Greek, CJK, `✓` or `→`. So (a) a perfectly valid config kept in a folder like `C:\Users\Отчёт ✓\` crashes on the very first line, `Config: <path>`; and (b) a `run` value containing `→` crashes while printing its W1 warning, so the user sees a traceback instead of the warning and the summary line. `tests/run-tests.py` sets `PYTHONIOENCODING=utf-8`, which hides this. The test pins `PYTHONIOENCODING=cp1252` so it means the same thing on every platform. Expected: the normal report, `0 error(s), 0 warning(s)` (a) / `0 error(s), 1 warning(s)` (b), exit 0. Tests: `TestHB009.test_valid_config_at_non_ascii_path_prints_on_a_cp1252_pipe`, `TestHB009.test_warning_text_with_arrow_prints_on_a_cp1252_pipe`.
- **Rule broken:** `CLAUDE.md:66-67` ("Check a config with `python scripts/check-config.py`" — the documented way to run it, which Claude does through a pipe); docstring `:24-25` (exit code and coded messages).
- **Kind:** non-functional (resilience — output encoding; operability — crash with no code). Case (a) is also a false fail on valid input.
- **Fix:** at the start of `main()`, make the output streams unable to crash on a character: `for s in (sys.stdout, sys.stderr): s.reconfigure(errors="backslashreplace")` (guard with `hasattr(s, "reconfigure")`). Why it works: a character the code page can't show is written as `\u2713` instead of raising. (Alternative: `reconfigure(encoding="utf-8")`; that shows the real characters but can look garbled in an old console. Either passes the test; record the choice.)
- **Needs a ruling:** which of the two options (backslashreplace suggested). **Needs an owner decision:** no.
- **Greps run:** `print`, `stdout`, `PYTHONIOENCODING`, `cp1252`, `encoding` over the known sources and both logs. The `print` hits are unrelated (sprint dates, a skill's printed table). No known bug.
- **Fixed (ruling):** `main()` calls `reconfigure(errors="backslashreplace")` on stdout and stderr. Chose escapes over forcing UTF-8: it never changes how normal text looks, and an old console can't garble it. A third test checks the HB-011 `shown()` path inside an E5 line (HB-006 messages go through the same `print`).

### HB-010 · A real file or folder whose name contains `[` is treated as a glob pattern and fails E2 ("does not exist")

- **Anchor:** `scripts/check-config.py:156` (`resolve_files` treats any path containing `*`, `?` or `[` as a pattern) and `:289` (the "kind 'file' takes one path, not a pattern" E1).
- **Failure scenario:** Windows folder names often hold square brackets: `D:\Org data [2026]\org.json`. With `"org" = { kind = "file", path = '.../Org data [2026]/org.json' }`, the path contains `[`, so `resolve_files` hands it to `glob`, which reads `[2026]` as "one character that is 2, 0 or 6". No file is named like that, so the result is empty and the checker reports `ERROR [E2] ... does not exist` — about a file that is right there. The same happens for a `docs` source pointing at the folder `Org data [2026]`. (If the glob ever did match, line 289 would then call the real file a pattern and give E1.) Expected: `0 error(s), 0 warning(s)`. Test: `TestHB010.test_file_and_docs_paths_with_brackets_exist` (sub-tests `file`, `docs folder`).
- **Rule broken:** docstring `:28` ("E2 a file/glob/docs path ... doesn't exist or matches nothing" — it exists); `docs/SOURCES.md:7-9` (`file`: one file; `docs`: "path (file, folder or glob)").
- **Kind:** functional (false fail on valid input) — Windows-specific.
- **Fix:** in `resolve_files`, check the literal path first: if `target.is_file()` return it; if it is a folder and the kind is `docs`, walk it. Only if the literal path doesn't exist and it contains `*?[`, treat it as a pattern. In `check_sources`, only raise the "takes one path, not a pattern" E1 when the literal path does not exist. Leave `glob` kind as pure pattern matching (a `glob` user who needs a literal `[` can write `[[]`). Why it works: a path that names a real file or folder is never second-guessed as a pattern.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Status:** fixed. Ruling: for `file` and `docs`, a path that exists (file, or folder for `docs`) wins over pattern reading; `glob` with a pattern stays a pure pattern (the hint and the fix text agree). The "takes one path, not a pattern" E1 now fires only when the literal file doesn't exist.
- **Greps run:** `bracket`, `pattern`, `resolve_files`, `glob` over the known sources and both logs. The `glob` hits are the kind's description and `73eea76`'s glob-key widening check (a different thing). No known bug.

### HB-011 · E5 crashes with `ValueError` when `--skills` points at a folder outside the repo

- **Anchor:** `scripts/check-config.py:349` (`f.relative_to(REPO)`).
- **Failure scenario:** `python scripts/check-config.py --skills C:\Temp\x` where a `SKILL.md` in that folder names `mock-data/org.json`. E5 builds its message with `f.relative_to(REPO)`, which raises `ValueError` for any file not inside the repo, so the run ends in a traceback instead of the E5 error it found. `--skills` exists for tests, and the bug-loop rule is that tests build their files in a temporary folder — which is always outside the repo, so no E5 test can be written that way until this is fixed. Expected: `ERROR [E5] ...SKILL.md:10 still names a mock-data/ path`, exit 1. Test: `TestHB011.test_mock_path_in_skill_outside_repo_is_e5_not_crash`.
- **Rule broken:** docstring `:22` (`--skills DIR`) and `:32` (E5); `:24-25` (coded messages).
- **Kind:** non-functional (operability — crash with no code).
- **Fix:** add a small helper `shown(path)` that returns the repo-relative POSIX path when the file is inside `REPO` and the plain path otherwise (the same try/except `main()` already uses at `:404-407`), and use it in the E5 message and in `main()`.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `relative_to`, `--skills`, `check_no_mock_paths`, `E5` over the known sources and both logs. Only `73eea76` (which added `--skills`) hits; nothing about this crash.

### HB-012 · The E2 check walks a whole `docs` folder tree just to learn that it isn't empty

- **Anchor:** `scripts/check-config.py:161-162` (`sorted(p.resolve() for p in target.rglob("*") if p.is_file())`), called from `check_sources` at `:286` only to test whether the list is empty.
- **Failure scenario:** a real `docs` source often points at a big folder — a synced drive, a wiki export, a home folder. To decide "does this folder hold at least one file?", the checker lists every sub-folder, checks and resolves every file, and sorts the full list, then throws it away. The work grows with the size of the tree with no limit, on every run. The test makes a `notes/` folder with `a.md` at the top and 20 sub-folders under `notes/archive/`, records every folder the checker opens, and expects none under `archive/`; today all 21 are opened. Test: `TestHB012.test_docs_folder_check_stops_at_the_first_file`.
- **Rule broken:** the runbook's non-functional class "unbounded work (e.g. walking a huge `docs` folder)"; docstring `:28` (E2 only needs "doesn't exist or matches nothing").
- **Kind:** non-functional (unbounded work).
- **Fix:** add `has_files(source)` that returns `True` at the first file it finds: for a `docs` folder, `any(p.is_file() for p in target.rglob("*"))` — `any` stops at the first hit — or an `os.walk` loop that returns as soon as a folder has a file; for a pattern, loop over `glob.iglob(..., recursive=True)` and return at the first file. Use it in `check_sources` at `:286`. Keep `resolve_files` as it is — `tests/test_equivalence.py` needs the full sorted list. Why it works: the check only ever asks "is there one?", so it stops as soon as it has one. Do this after HB-010 so both use the same literal-path-first rule.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Status:** fixed. `iter_files()` yields files one at a time (same literal-path-first rule as HB-010); `resolve_files` is `sorted(iter_files(...))` so it still returns every file; new `has_files` returns at the first file and E2 uses it.
- **Greps run:** `rglob`, `docs folder`, `unbounded`, `resolve_files` over the known sources and both logs. No hits.

---

### Batch 1 — areas swept, nothing found

- **E6 path handling.** `output_dir` given as `.untracked/../reports/`, with backslashes, with a lower-case drive letter, with upper-case folder names (`D:/HELM/...`), and as an absolute path that reaches the repo through a directory junction: all correctly give E6, because `inside_repo` resolves the path and git normalises the probe path. A junction path into `.untracked/` correctly passes.
- **`inside_repo` / W2** on paths with `*`, `?`, `<>`, device names (`CON`, `nul`) and UNC paths: no crash, correct answers.
- **Junction loops** inside a `docs` folder or under a `**` glob: no hang and no crash on Python 3.12.
- **Config selection order** (`--config` → `HELM_CONFIG` → local → example) matches `CLAUDE.md:46-48`.
- **TOML shapes:** `[sources."x"]` sub-tables behave the same as inline tables; unquoted dotted keys (`[sources.knowledge.ownership]`) give loud E1/E3/E4 errors, not a silent pass. A plain-string source is already handled (fixed in `73eea76`).
- **`today`:** `2026-02-30`, `""`, and non-padded dates all get E1 (but see the datetime lead in the backlog).
