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

---

## Batch 2 — the regression suite (`tests/test_equivalence.py`, `tests/run-tests.py`) and `scripts/check-fixtures.py`

Test files: `tests/bughunt/test_hb_regression_suite.py` (HB-013 to HB-017),
`tests/bughunt/test_hb_check_fixtures.py` (HB-018, HB-019) and
`tests/bughunt/test_hb_check_config_readonly.py` (HB-020, from the read-only leads in the backlog).
The run-tests tests either build a throwaway copy of `run-tests.py` with stand-in scripts, or run
the real one with `HELM_BUGHUNT` removed from the child's environment so it can't call itself.
HB-017 runs `test_equivalence.main()` on a copy of `mock-data/` and the skills, reading the base
commit from this repo's git. The check-fixtures tests edit a copy of `mock-data/` and pass it
with `--data`.

```
HELM_BUGHUNT=1 python -m unittest discover -s tests/bughunt -p "test_hb_regression_suite.py" -v
HELM_BUGHUNT=1 python -m unittest discover -s tests/bughunt -p "test_hb_check_fixtures.py" -v
HELM_BUGHUNT=1 python -m unittest discover -s tests/bughunt -p "test_hb_check_config_readonly.py" -v
```

Line numbers are for commit `dbfc105`.

### Fix groups and order

| Order | Group | Bugs | Model | Why this order |
|---|---|---|---|---|
| 1 | okr-review's dropped capacity input | HB-013, HB-014 | opus | **Fix both in one commit.** Fixing HB-013 alone makes `test_equivalence.py` report okr-review as "dropped" (red suite); fixing HB-014 alone makes it report "widened". Needs a judgement on how `before_paths` reads short paths |
| 2 | run-tests checks | HB-015, HB-016 | sonnet | Both in `tests/run-tests.py`; small, independent of the rest |
| 3 | Equivalence allowances | HB-017 | opus | Changes how `test_equivalence.py` decides a widening is allowed; do after group 1 so the okr-review fix is already green |
| 4 | check-fixtures | HB-018, HB-019 | sonnet | Two separate small changes in `scripts/check-fixtures.py` |
| 5 | Read-only check (W1) | HB-020 | opus | Grows W1 again (after HB-002/003); needs judgement on false alarms |

---

### HB-013 · The equivalence test can't see an input the old skill named by a short path on a line without `mock-data/`

- **Anchor:** `tests/test_equivalence.py:93-107` (`before_paths`; the skip is at `:98`, `if "mock-data/" not in line: continue`).
- **Failure scenario:** the equivalence test builds the "before" set (the files a skill read at commit `49b3387`) only from lines that contain the text `mock-data/`. At that commit, okr-review's draft mode said "`roadmap-candidates.json` covers the `planning_horizon` in `planning/capacity.json` (FY27 Q1)". That line has no `mock-data/`, so `planning/capacity.json` never enters okr-review's "before" set. Today okr-review's "Data it reads" doesn't list `planning.capacity` either (HB-014), so the file *was dropped* — and the test still prints `okr-review 9 9 ok` and `22/22 skills match`. A scan of every base skill finds this is the only such file today (the other short names on such lines are already in the "before" set from another line). Expected: `mock-data/planning/capacity.json` is in okr-review's "before" set. Test: `TestHB013.test_old_okr_review_capacity_read_is_in_the_before_set`.
- **Rule broken:** `tests/test_equivalence.py:6-8` ("before — the mock-data paths the skill named before the config change") and `tests/README.md:19` ("Every skill reads exactly the files it read before the change").
- **Kind:** functional (false pass — a dropped input passes the guard).
- **Fix:** in `before_paths`, also accept a backticked token on any line when it looks like a fixture path with a folder — `dir/name.json` or `dir/name.md` — and `mock-data/<token>` is a real file (check `(REPO / "mock-data" / tok).is_file()`, so `templates/okr-scorecard.md` and other non-fixture paths are skipped). Keep the current rule for bare names (`flow.json`): those still need a full path earlier on the same line to know their folder. Why it works: the old text named the file by folder and name, which is enough to find it; the test just wasn't looking on that line. (A `BEFORE_EXTRA` entry for okr-review would also pass the test, but would miss the next case.) Fix together with HB-014, or the suite goes red.
- **Needs a ruling:** yes — the exact pattern for "looks like a fixture path". **Needs an owner decision:** no.
- **Status:** fixed. **Ruling (pattern):** on a line with no `mock-data/`, `before_paths` now also takes a backticked token that fullmatches `SHORT_PATH` (`folder/.../name.json|md`, at least one `/`) **and** names a real file under `mock-data/`, so `templates/okr-scorecard.md` and other non-fixture paths stay out. Bare names (`flow.json`) still need a full path earlier on the line. With this alone okr-review showed `dropped: mock-data/planning/capacity.json`, which HB-014 closes in the same commit. The repro is ungated and stays as the guard.
- **Greps run:** `before_paths`, `BEFORE_EXTRA`, `planning/capacity`, `planning.capacity`, `okr-review` over CHANGELOG.md, ROADMAP.md, tests/RESULTS.md, plans/config-sources.md, ledger.md, debrief.md, batch 1 of this file and the 2026-11 smoke-test summary; `git log feat/config-sources|main --oneline -i --grep` for `equivalence`, `widening`, `okr-review`. Only hits: `plans/config-sources.md:123` (the key table) and commits `73eea76`, `ac9ed7c`, `fab7742`, none about this.

### HB-014 · okr-review's draft mode uses `planning.capacity`, but its "Data it reads" doesn't list it

- **Anchor:** `.claude/skills/okr-review/SKILL.md:39-45` ("Data it reads") and `:59-60` (draft mode: "`planning.roadmap-candidates` covers the `planning_horizon` in `planning.capacity`").
- **Failure scenario:** `okr-review draft` reads `planning_horizon` from `planning.capacity` to decide whether the draft quarter comes before the roadmap's horizon. The resolution rule only resolves the keys in "Data it reads", and that list doesn't include `planning.capacity`. Under a real config nothing tells the skill to load that source, so the horizon check silently has no data (or the model takes "FY27 Q1" from the "(in the mock data, FY27 Q1)" hint — a mock fact used as a real one). No checker notices: check-config only checks that a key named in the body *exists* (`scripts/check-config.py:416-421`), not that it is declared, and the equivalence test misses it because of HB-013. The test scans every skill; `okr-review: ['planning.capacity']` is the only case. Expected: every source key a skill's phases name is in its "Data it reads". Test: `TestHB014.test_every_key_a_skill_uses_is_declared_in_data_it_reads`.
- **Rule broken:** `CLAUDE.md:50` ("Resolve each key in the skill's "Data it reads" through `[sources]`"); the runbook's broken-contract class ("a skill phase that uses a source its "Data it reads" doesn't declare").
- **Kind:** functional (broken contract).
- **Fix:** add `planning.capacity` to okr-review's draft-mode bullet: ``- `planning.roadmap-candidates` + `planning.capacity` + `risks.register` + `metrics.standards` — inputs for **draft** mode``. Do it in the same commit as HB-013 (with HB-013 fixed the "before" set has `capacity.json`, so adding it here makes the two sets match again). Optional, and a ruling: also make check-config report this — in `check_skills`, after the body scan, report `E3 skill '<name>': a phase names source key '<k>' that "Data it reads" doesn't list` when a body key isn't in `resolved`. If you add it, update the E3 line in the docstring; the test passes either way.
- **Needs a ruling:** yes — whether to add the check-config rule as well. **Needs an owner decision:** no (it declares an input the skill already uses; no rubric changes).
- **Status:** fixed (same commit as HB-013). Added `planning.capacity` to the draft-mode bullet of okr-review's "Data it reads". **Ruling:** the optional check-config E3 rule is not added: the ungated repro (`TestHB014`) already scans every skill on each suite run, and a new E3 would also change the expected skills-bad output in `run-tests.py`. Smallest fix kept.
- **Greps run:** `planning.capacity`, `planning_horizon`, `draft mode`, `undeclared`, `Data it reads` over the known sources and both logs. No hits about okr-review's inputs.

### HB-015 · `run-tests.py`'s skills-bad case checks against whatever config is active, so a set `HELM_CONFIG` or a real local config fails it

- **Anchor:** `tests/run-tests.py:73` (`run(["scripts/check-config.py", "--quiet", "--skills", "tests/skills-bad"])` — no `--config`) and `:43` (`run()` passes the whole environment on).
- **Failure scenario:** every other check-config call in `run-tests.py` passes `--config`, but the skills-bad one doesn't, so check-config picks the config the normal way: `HELM_CONFIG`, else `helm.config.local.toml`, else the example. `tests/README.md:46` tells a session to set `HELM_CONFIG=<config>` for the skill-run tests, and a real user has a `helm.config.local.toml`. Run `HELM_CONFIG=tests/configs/missing-key.toml python tests/run-tests.py`: the skills-bad case picks up that config's own `ERROR [E4]` as a fifth error, fails "4 expected skill errors", and the suite prints `15/16 passed` — though nothing is wrong with the skills or the checker. With a real local config, any error in it (a key added to `docs/SOURCES.md` but not yet to the local config, a drive not mounted) does the same. Expected: `16/16 passed` whatever config is active. Test: `TestHB015.test_suite_result_does_not_depend_on_the_active_config`.
- **Rule broken:** `tests/README.md:7` ("Mechanical tests — run any time"); the `tests/run-tests.py` docstring (each check is fixed: the example config, the test configs, the skills-bad files).
- **Kind:** functional (false fail on valid input).
- **Fix:** add `"--config", "helm.config.example.toml"` to the skills-bad call at `:73`. Also drop `HELM_CONFIG` from the child environment in `run()` (`env.pop("HELM_CONFIG", None)`) so no future call can pick it up by accident. Why it works: the skills-bad case is about the skill files; pinning the config leaves only the four planted errors.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Status:** fixed. The skills-bad call now passes `--config helm.config.example.toml`, and `run()` drops `HELM_CONFIG` from the child environment. The repro was reworked (same assertion): it loads the real `run-tests.py`, sets `HELM_CONFIG`, and runs `main()` with its real check-config calls but the other steps stubbed — running the whole suite from inside the suite would re-run this test inside itself without end once ungated. Without the fix it fails with the fifth `ERROR [E4]`; with it, `PASS  tests/skills-bad/`. `tests/README.md` says the result no longer depends on the active config.
- **Greps run:** `HELM_CONFIG`, `skills-bad`, `run-tests`, `choose_config` over the known sources and both logs. Hits: HB-008 (a different bug, `--config` naming a folder), batch 1's note that the config order is right, and `73eea76` (which added skills-bad). Nothing about this.

### HB-016 · `run-tests.py` passes `command-confirm.toml` even when that config also has an error

- **Anchor:** `tests/run-tests.py:35` (the case runs only with `--strict` and only checks exit 1 and the W1 text) and `:66` (the "exactly one ERROR" rule is skipped for any case with extra args).
- **Failure scenario:** `command-confirm.toml` is meant to prove two things (`tests/README.md:34`): W1 only *warns* (the config passes without `--strict`), and `--strict` turns the warning into a failure. run-tests checks only the second, so it can't tell a warning from an error. If check-config started treating W1 as an error, or the config picked up a second fault, the strict run still exits 1 and still prints the W1 line, and the case passes. The test copies `run-tests.py` into a temporary folder with a stand-in checker. With the stand-in giving correct output, the copy passes (the control). With the stand-in also printing `ERROR [E2] ...` for command-confirm — so it fails even without `--strict` — run-tests still prints `PASS  tests/configs/command-confirm.toml -> exit 1` and `15/15 passed`. Expected: `FAIL  tests/configs/command-confirm.toml`, exit 1. Test: `TestHB016.test_command_confirm_case_fails_when_the_config_has_an_error`.
- **Rule broken:** `tests/README.md:34` ("warns W1; fails with `--strict`") and `:23` ("Each is `helm.config.example.toml` with one change"); `scripts/check-config.py:24-25` (warnings fail only with `--strict`).
- **Kind:** functional (false pass).
- **Fix:** run command-confirm twice. Without `--strict`: expect exit 0, the W1 text, and no `ERROR` lines. With `--strict`: expect exit 1, the W1 text, and still no `ERROR` lines. The simplest way: apply the "no other errors" rule to every case (`len(errors) == 0` for a case whose expected text is a `WARN`, `== 1` for an `ERROR` case), and add the non-strict run for any `WARN` case. Why it works: the case then proves the planted fault is a warning and is the only fault.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Status:** fixed. Every config case now checks the error count: exactly one `ERROR` for an `ERROR` case, none for a `WARN` or a passing case. A `WARN` case run with `--strict` is also run without it, and must exit 0 with the warning text and no `ERROR`. The `run-tests.py` docstring says so. With the stand-in checker that adds an `ERROR` to command-confirm, the copy now prints `FAIL  tests/configs/command-confirm.toml` and exits 1; the correct stand-in still passes.
- **Greps run:** `command-confirm`, `--strict`, `extra`, `run-tests` over the known sources and both logs. No hits about this.

### HB-017 · Adding a fixture file fails the equivalence test, because the allowed widening lists today's files

- **Anchor:** `tests/test_equivalence.py:43-48` (`ALLOWED_WIDENING` names `INC-241.md` and `INC-252.md`) and `:168-171` (anything outside that list counts as "widened").
- **Failure scenario:** security-posture's deliberate widening is at the *key* level — it now reads all of `incidents.postmortems` and `initiatives` (`ALLOWED_KEY_WIDENING`, `:54-57`). But the file-level allowance is a fixed list of the files those keys hold today. Add a valid fourth post-mortem `mock-data/incidents/INC-260.md`, or a second initiative `mock-data/initiatives/pricing-revamp.json`, change no skill, and the test fails: `security-posture ... FAIL  widened: mock-data/incidents/INC-260.md` (for the initiative, operating-rhythm fails too — it has a key allowance but no file allowance at all). The test copies `mock-data/` and the skills to a temporary folder, checks the unchanged copy passes (the control), then adds each file. The usual way out is to add the new file to the list, which is how an allow list turns into a rubber stamp. ROADMAP.md plans a fixture generator, so new fixture files are expected. Expected: `22/22 skills match` both times. Test: `TestHB017.test_adding_a_fixture_file_is_not_a_skill_widening` (sub-tests `a fourth post-mortem`, `a second initiative`).
- **Rule broken:** `tests/test_equivalence.py:12-13` ("apart from the deliberate changes listed in ALLOWED_WIDENING ... so the list can't rot") and `:41-42` (the deliberate change is that the new skill "names the whole source").
- **Kind:** functional (false fail on valid input).
- **Fix:** derive the allowed files from the allowed keys instead of listing files: for each skill, `allowed = (files of every key in ALLOWED_KEY_WIDENING[skill], resolved through the config) - before`, then delete `ALLOWED_WIDENING`. Subtract `before`, or the "allowance not used" check (`:171`) fires for files the old text already read (INC-247). Keep the key-level "allowance not used" check (`:178`) so the list still can't rot. Update the docstring's `ALLOWED_WIDENING` sentence (and `tests/README.md:19` if the wording changes). Why it works: the allowance then means "this skill may read all of this key", which is the deliberate change, so a new file under that key is covered and a new file under any other key still fails.
- **Needs a ruling:** yes — confirm the key-level reading is the intended meaning (the comment at `:41-42` says it is). **Needs an owner decision:** no.
- **Status:** fixed. **Ruling:** the key-level reading is the intended one (the old comment said the new skill "names the whole source"). `ALLOWED_WIDENING` now maps each skill to source **keys**, and `ALLOWED_KEY_WIDENING` is folded into it, so there is one allowance mechanism: the skill may read every file of a listed key or of a plan key (`plan_keys`, computed from git), through one helper `key_files`. The 13 file entries became their keys (`incidents.postmortems`, `career.engineers`, `org`, `support.tickets`, `incidents.oncall-rota`); `initiatives` stays for security-posture and operating-rhythm. An entry is "allowance not used" unless the skill reads the key **and** it adds files beyond the old "before" set or is a key-level widening, so the list still can't rot. Checked by hand: dropping `org` from knowledge-map fails `widened: mock-data/org.json`; adding an unread key fails `allowance not used`; dropping `initiatives` from security-posture fails the whole-key check. Docstring and `tests/README.md` updated.
- **Greps run:** `ALLOWED_WIDENING`, `allowance`, `INC-241`, `widening` over the known sources and both logs. Hits: `73eea76` (added the key-level check) and the CHANGELOG lines naming the two widenings. Nothing about new fixture files.

### HB-018 · check-fixtures accepts an annualised attrition rate one point away from what the rows give

- **Anchor:** `scripts/check-fixtures.py:232-235` (`c.check(..., a["annualised_rate_pct"], rnd(annualised), tol=1)`).
- **Failure scenario:** 3 leavers over 8 months in a department of 27 is 3 × 12 ÷ 8 ÷ 27 = 16.7%, which the script already rounds to 17 with `rnd`. It then allows ±1 more, so a fixture that says `"annualised_rate_pct": 18` or `16` passes with `0 failed`, and every skill that quotes attrition (attrition-watch, exec-brief) reports 18% to the board. This is the exact field the 2026-11 smoke test found wrong (11 → 17, `CHANGELOG.md:105`); the checker exists to stop that coming back. `annualised_rate_pct` is a plain number, not a "~" claim like the notes that use `tol` elsewhere. Expected: exit 1 with `FAIL  career/retention-signals.json: attrition_ytd.annualised_rate_pct ...` for 16 and for 18. Test: `TestHB018.test_annualised_attrition_one_point_off_fails` (sub-tests 16 and 18; the unchanged copy passing is the control).
- **Rule broken:** `scripts/check-fixtures.py:3-7` ("recomputes each summary from its rows and reports any mismatch"); `CHANGELOG.md:105`.
- **Kind:** functional (false pass — wrong number).
- **Fix:** drop `tol=1` at `:235`; the default `tol=0` compares the rounded whole numbers exactly. Leave `tol` on the two "~" note checks (`:348`, the Jan-Apr "~5% under", and the "~7.5 hours/week" meeting load) — those are approximate by design. Why it works: `rnd` already absorbs the rounding; the extra point only let wrong values through.
- **Needs a ruling:** no. **Needs an owner decision:** no (it is the checker's tolerance, not a skill's threshold).
- **Status:** fixed. Dropped `tol=1` from the `annualised_rate_pct` check, so the rounded whole number must match exactly (`rnd` already absorbs rounding). The two "~" note checks keep their tolerance.
- **Greps run:** `annualised`, `tol`, `tolerance`, `attrition` over the known sources and both logs. Hits: `CHANGELOG.md:105` (the 17% fix) and `fab7742`; nothing about the tolerance.

### HB-019 · check-fixtures can't read valid meeting cadences: a quarterly meeting is "not as expected", a 1:1 in hours crashes, a monthly 1:1 counts as weekly

- **Anchor:** `scripts/check-fixtures.py:538-560` (`check_meetings`): `:550` (any 1:1 cadence not starting `fortnightly` counts as weekly), `:551` (`re.search(r"(\d+)\s*min", cad).group(1)`), `:553-554` (`per_week[cadence]` knows only daily/weekly/fortnightly/monthly).
- **Failure scenario:** the function rebuilds Marc's weekly meeting hours to check the "~7.5 hours/week" claim. `cadence` and `one_on_one_cadence` are free text (`docs/SOURCES.md:261`, `:275`), and three valid values break it:
  1. Add a quarterly meeting Marc attends (`"cadence": "quarterly"`, a QBR prep): `per_week["quarterly"]` raises `KeyError`, and the script exits 2 with `ERROR fixture shape not as expected in check_meetings: KeyError('quarterly')`, telling the user a valid file is broken. Expected: exit 0 (the meeting adds ~0.08 h/week). Test: `TestHB019.test_quarterly_meeting_is_valid`.
  2. Write Tomás's 1:1 as `weekly, Thursdays 1 hour`: the `min` search finds nothing, `.group` is called on `None`, and the run ends in an `AttributeError` traceback with exit 1 — the code for "a check failed", not 2. Expected: exit 0 (~7.9 h/week, inside the claim's tolerance) and no traceback. Test: `TestHB019.test_one_on_one_cadence_in_hours_is_valid`.
  3. Make Dana's, Priya's and Tomás's 1:1s `monthly, ... 30/30/45 min`: they are counted as weekly, so the script computes ~7.6 h/week and passes. The real load is ~6.3 h/week, so "~7.5" is now 1.2 h too high and slips through. Expected: exit 1 with `FAIL  meetings.json: observations: Marc's recurring hours/week`. Test: `TestHB019.test_monthly_one_on_ones_are_not_counted_as_weekly`.
- **Rule broken:** `scripts/check-fixtures.py:3-7` (recompute and report mismatches) and `:15-16` (exit 2 only "if a fixture file is missing or is not valid JSON"); `docs/SOURCES.md:261`, `:275` (cadence is free text).
- **Kind:** functional (false fail and false pass) and non-functional (crash with no code).
- **Fix:** write one helper, `per_week_of(text)`, for both meeting cadences and lead 1:1 cadences: find the first known word anywhere in the text — `daily` 5, `weekly` 1, `fortnightly`/`biweekly`/`bi-weekly` 0.5, `monthly` 12/52, `quarterly` 4/52 — and raise a `ValueError` naming the meeting or lead when none is found (`main` already turns `ValueError` into exit 2). Do the same for the length: accept `N min` and `N hour`/`N hours`/`N h` (× 60), and raise `ValueError` when neither is there. Why it works: every valid cadence gets the right weight, and anything the script truly can't read becomes the coded exit 2 instead of a traceback or a silent "weekly" guess. The `weekly-1-1s` meeting's own `cadence` is `"weekly (Kai fortnightly)"`; it is skipped before the helper runs, so keep that `continue`.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Status:** fixed. New helpers `per_week_of(text, who)` (the first cadence word anywhere in the text, whole-word: daily 5, weekly 1, fortnightly/biweekly/bi-weekly 0.5, monthly 12/52, quarterly 4/52) and `minutes_of(text, who)` (`N min`/`minutes` or `N hour(s)`/`hr(s)`/`h` x 60), used for both meeting cadences and lead 1:1 cadences. Text with no cadence word or no length raises `ValueError` naming the meeting or lead, which `main` turns into exit 2. The `weekly-1-1s` skip stays. The real fixtures still give 7.6 h/week. `docs/SOURCES.md` (`meetings`) now says which cadence words and lengths are understood.
- **Greps run:** `check_meetings`, `cadence`, `one_on_one_cadence`, `quarterly`, `hours/week` over the known sources and both logs. Hits: `ROADMAP.md:38` ("quarterly pack", unrelated) and the CHANGELOG/smoke-test lines about the 7.5 h figure. Nothing about cadence parsing.

### HB-020 · W1 still passes commands that obviously write: SQL `DROP`/`INSERT`/`TRUNCATE`, curl with a request body, `gh api -f`, `gh issue comment`, `gh secret set`

- **Anchor:** `scripts/check-config.py:82-101` (`WRITE_WORDS`, `write_word`), used for `command` sources at `:372-376`.
- **Failure scenario:** each of these `run` values on `hiring.pipeline` passes `--strict` with `0 error(s), 0 warning(s)`:
  - `psql "$HIRING_DB" -c "DROP TABLE open_reqs"`, `... "INSERT INTO audit_log VALUES (1)"`, `... "TRUNCATE open_reqs"` — SQL that destroys or changes data; none of `drop`, `insert`, `truncate` is in the word list.
  - `curl -s -d '{"state":"closed"}' https://...`, `curl -s --data @reqs.json ...`, `curl -s -F file=@reqs.csv ...`, `curl -s -T reqs.csv ...` — curl sends a POST when given `-d`/`--data*`/`-F`/`--form`/`--json`, and a PUT with `-T`/`--upload-file`, with no `-X` and no write word in sight. HB-003 only covered the spelled-out `-X POST`.
  - `gh api repos/acme/hiring/issues/4 -f state=closed` — `gh api` switches to POST when given a field (`-f`/`-F`/`--field`/`--raw-field`/`--input`).
  - `gh issue comment 12 --body "..."` and `gh secret set HIRING_TOKEN --body x` — `comment` and `set` used as verbs.

  Expected: a W1 warning and exit 1 under `--strict` for each, while `psql ... "SELECT ..."`, a curl GET with `--write-out` and `gh pr list --state=closed` stay quiet (they already do; they are in the test as guards against false alarms). Test: `TestHB020.test_obvious_write_commands_warn_w1` (one sub-test per command).
- **Rule broken:** `CLAUDE.md:53` and `:63` (`command`: "run it (read-only)"; "no config entry makes a skill change a real system"); `docs/SOURCES.md:10`, `:16`; `plans/config-sources.md:93` ("warns on `command` entries that contain obvious write verbs").
- **Kind:** functional (read-only rule — a false pass).
- **Fix:** (1) add `drop`, `insert`, `truncate`, `upsert`, `set` and — **for `run` only** — `comment` to the words W1 looks for. HB-003's ruling left `comment` out because in *notes* it is nearly always the noun; in a command it is the verb, so keep notes as they are. (2) Add a flag rule for `command` runs: when the command is `curl`, warn on `-d`, `--data`, `--data-*`, `--json`, `-F`, `--form`, `-T`, `--upload-file` unless `-G`/`--get` is also there (curl then sends the data as a query string, a GET); when it is `gh api`, warn on `-f`, `-F`, `--field`, `--raw-field`, `--input` unless `--method GET`/`-X GET` is given. Report the flag as the write word, e.g. `command contains a write word '-d'`. Keep W1 a warning and update its docstring line. Why it works: the new words cover SQL and CLI verbs that mean "change"; the flag rule covers the two common tools that write without any verb. (Optional, same ruling: `write` as a whole word, still skipping `--write-out`, would also catch `vault write`.)
- **Needs a ruling:** yes — the final word and flag list, weighed against false alarms (whole-word matching already keeps `--settings`, `dataset`, `closed` quiet). **Needs an owner decision:** no.
- **Status:** fixed. **Ruling (words and flags):** `drop`, `insert`, `truncate`, `upsert` join `WRITE_WORDS` (scanned in a `run` and in mcp `server`/`notes`). `comment` and `set` are checked in a `run` only (`COMMAND_WRITE_WORDS`, whole words, so `--settings` and `dataset` stay quiet); in notes both are nearly always nouns, which keeps HB-003's ruling for notes. New `command_write_word(run)` adds a flag rule per pipeline segment: curl warns on `-d`, `--data`, `--data-*`, `--json`, `-F`, `--form`, `--form-string`, `-T`, `--upload-file` (also inside a short cluster such as `-sd`) unless `-G`/`--get` is there; `gh api` warns on `-f`, `-F`, `--field`, `--raw-field`, `--input` unless the method is GET (`-X GET`, `--method GET`) or it is `gh api graphql` with no `mutation` in the text (a GraphQL query is a POST that only reads). The flag is reported as the write word (`'-d'`). `write` was not added (curl `--write-out`). W1 stays a warning. `scripts/load-source.py` now refuses with the same `command_write_word`, so the loader and W1 still agree (its docstring already says "as check-config W1 sees it"). check-config docstring W1 line updated.
- **Greps run:** `DROP`, `INSERT`, `TRUNCATE`, `curl -d`, `--data`, `comment`, `secret set`, `write_word`, `WRITE_WORDS` over the known sources and both logs. Hits: HB-003's ruling (which left out `comment` and `write` on purpose; this bug keeps that for notes) and the backlog lead from the HB-002..004 fixer. Not a duplicate: none of these commands was in HB-003's list.

---

### Batch 2 — areas swept, nothing found

- **`test_equivalence.py` base handling.** A bad or missing `--base` ref prints `no skills found` and exits 1; `--base HEAD` fails every skill as "widened" (loud and correct); a skill removed since the base fails as "skill removed". A skill added since the base isn't compared (it has no "before"), which matches the test's stated purpose; check-config still covers it.
- **Equivalence key resolution.** No two keys in the example config share a file, so a dropped key can't hide behind another key's files. Group refs (`finops.*`) and `none`/non-file kinds behave correctly (a `none` key shows as "dropped").
- **`BEFORE_EXTRA` / `ALLOWED_KEY_WIDENING` rot.** Both are in use; the key allowance has an "allowance not used" check, and an unused `BEFORE_EXTRA` entry would show as "dropped", so neither can hide a change.
- **run-tests crash handling.** A crash in any script exits 1 without the expected text, so its case fails as it should; `0 error(s)` can't be matched by `10 error(s)` because the exit code is checked too; a missing or unlisted config file fails; a bughunt folder of only skipped tests exits 0 on Python 3.12, so the gate doesn't break the suite.
- **check-fixtures numbers re-derived by hand** from the JSON: org totals; engineer levels and lists; tenure bands; attrition; capacity gross/draws/net, the debt-adjusted 67 and the 1.2x; demand tiers; the debt ratio (289/23 = 12.6 → 13); each month's spend sums and variance, YTD and the Jan-Apr "~5% under"; unit economics and the "−9.5% / +17% / +29%" read lines; the waste total, recoverable and the "~7%" note; the OKR `current` values (say/do 83.3, CFR 17.6, lead time 58.4); support counts; risk exposures; bus factors; vendor notice dates and utilisation; on-call pools; the hiring funnel and ask; Marc's 7.6 h/week. All agree; nothing new beyond ROADMAP's listed judgement calls.
- **check-fixtures rounding and tolerances.** `rnd` rounds half away from zero, as the fixtures do, negatives included; the unit-economics tolerances only absorb float error. Only the attrition tolerance (HB-018) lets a wrong value through.
- **Backlog read-only leads.** `curl -d` and the missing `comment` verb are filed as HB-020. `command` sources' `notes` not being scanned stays a lead: for a `command` the skill runs `run`, and the notes only describe its output (`docs/SOURCES.md:10`), so no reachable path makes notes cause a write today.
