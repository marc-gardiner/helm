# Bug-hunt remediation — lane A, round 2 (HB-100 onward)

Lane A's new bugs from the round-2 bug loop (runbook: `D:/helm/.untracked/bug-loop-2/RUNBOOK.md`).
Each bug has a gated repro in `tests/bughunt/test_hb_a_<area>.py` that asserts the correct
behaviour, so it fails until the bug is fixed (`HELM_BUGHUNT=1 python -m unittest discover -s
tests/bughunt -p "test_hb_a_*.py" -v`). HB-013..020 (round 1) keep their status in
`tests/bughunt/REMEDIATION.md`. Each section says what the code does, the input that breaks it,
what happens, what should happen, and why the fix works.

## Batch 1 — the sharing gate, then the loader (HB-100..HB-107)

Area: `scripts/share-check.py`, `scripts/leak-check.py`, `scripts/report_parts.py` (area 1), then
`scripts/load-source.py` (area 2). Repros: `tests/bughunt/test_hb_a_sharing.py`,
`tests/bughunt/test_hb_a_loader.py`. 8 bugs, all proven by a failing test; 6 of them let a
report that should be refused pass the share step, or let data the rules keep out reach a skill.

### Fix order

| Order | Group | Ids | Model | Why together |
|---|---|---|---|---|
| 1 | Header sources | HB-100, HB-104 | sonnet | Both widen the set of keys `tier_problems` checks; HB-100 in `report_parts.parse_report`, HB-104 in `share-check.py` |
| 2 | Name matching | HB-101, HB-102 | opus | One rewrite of `find_leaks`: match across lines and on normalised text, keep line numbers right; needs care to avoid false hits |
| 3 | Names shape | HB-103 | sonnet | One shape check in `leak-check.py` before matching |
| 4 | Unreadable report | HB-105 | sonnet | One error in `report_parts.read_report`, caught in three scripts |
| 5 | Loader | HB-106, HB-107 | sonnet | Two small, separate changes in `load-source.py` |

### HB-100 · A private key on a wrapped or second `Sources:` line is never read, so the share passes

- **Status:** fixed. `parse_report` now reads every `Sources:` line and the lines a long one wraps onto (non-blank, not a heading, not another header field), keeping order and dropping repeats.
- **Anchor:** `scripts/report_parts.py:66` (`if line.strip().startswith("Sources:") and not out["sources"]`).
- **What the code does:** `parse_report` takes the source keys from the first header line that starts with `Sources:`, and only from that line. Any later line is ignored.
- **Failure scenario:** the header's Sources line is long (the sample `leads-note` lists 11 keys, `ops-calendar` 12), so an editor or a writer wraps it:
  ```
  Sources: `okrs`, `metrics.dora`,
    `people.one-on-ones`
  ```
  `parse_report` returns `["okrs", "metrics.dora"]`. `share-check.py --share leads` checks only those two, finds no private key, and prints `safe to share with the leads` (exit 0) — for a report built from `people.one-on-ones`, which is private. The same happens with a second `Sources:` line (`Sources: `okrs`` then `Sources: `people.one-on-ones``). Expected: exit 1 with `FAIL  source `people.one-on-ones` is private`. Tests: `TestHB100.test_private_key_on_a_wrapped_sources_line_fails_the_share`, `TestHB100.test_private_key_on_a_second_sources_line_fails_the_share`.
- **Rule broken:** `plans/riva-todo-features.md:80` (F2 Done when: "A report built from a private source fails the share step"); `templates/_header.md:11` ("Sources: every key the report read"); `share-check.py` docstring ("a listed key's tier ... is private").
- **Kind:** functional — privacy (false pass of the share gate).
- **Fix:** in `parse_report`, after a `Sources:` line, keep reading the header: every following non-blank line that is not a new header field (`Config:`, `As of`, `Tier:`) and not a heading adds its backticked keys too (a continuation line). Also collect keys from every `Sources:` line in the header, not only the first (drop the `and not out["sources"]` guard and extend the list). Keep the order and drop repeats. Why it works: every key the header names, on however many lines, reaches `tier_problems`, so a private one is seen.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `continuation`, `wrapped`, `second line`, `Sources:`, `parse_report`, `report_parts`, `tier_problems` over the known sources (CHANGELOG, ROADMAP, tests/RESULTS.md, tests/bughunt/REMEDIATION.md, round-1 backlog, all three ledgers and backlogs); `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep` for `Sources`, `report_parts`, `share`, `wrap`. Only hit: round-1 backlog line 12, a wrapped "Data it reads" bullet in `check-config.py` — a different file and parser. Not known.

### HB-101 · A name split across a line break passes the leak check

- **Status:** fixed. `find_leaks` matches each pattern over the whole (folded) text, so the `\s+` between words spans the line break; the line number is counted from the match start in the original text. The returned matched text is the report's own (so `test_f2_sharing`'s `"bella  cruz"` still holds); the printed hit collapses whitespace to one space.
- **Anchor:** `scripts/leak-check.py:62-65` (`for n, line in enumerate(text.splitlines(), 1): ... pat.finditer(line)`).
- **What the code does:** `find_leaks` runs each name pattern on one line at a time. The pattern allows any run of whitespace between first and last name (`\s+`), but a line never contains the line break, so a name broken over two lines can't match.
- **Failure scenario:** Markdown is often hard-wrapped at 80–100 columns. A report line `- The contract freeze is with Priya` followed by `  Raman, due Friday.` names Priya Raman. `leak-check.py` prints `0 name(s) found` (exit 0) and `share-check.py --share leads` says `safe to share with the leads`. Markdown renders the two lines as one paragraph, so the shared page shows "Priya Raman". Expected: a hit `line 4: Priya\n  Raman (person priya-raman)` (or similar), exit 1, and the share refused. Test: `TestHB101.test_name_split_across_a_line_break_is_caught`.
- **Rule broken:** `leak-check.py` docstring ("A hit is ... a person's full name"); `plans/riva-todo-features.md:80` (F2: "a test fixture with a planted name is caught").
- **Kind:** functional — privacy.
- **Fix:** run each pattern over the whole text, not line by line (the `\s+` between words already spans `\n` and indentation), and work out the line number from the match start: `text.count("\n", 0, m.start()) + 1`. Print the matched text with its whitespace collapsed to one space so the output stays one line per hit. Why it works: the break between the two words is whitespace like any other, so the full name matches wherever it wraps.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `split across`, `line break`, `newline`, `find_leaks`, `name_pattern`, `leak-check` over the known sources; `git log ... --grep` for `leak`, `names`. Only hit: lane A's own backlog entry naming the area ("names split across lines") as something to try. Not known.

### HB-102 · A name in another Unicode form (decomposed accent, accent dropped, curly apostrophe) passes the leak check

- **Status:** fixed with HB-101. New `fold()`: NFKD, drop combining marks, map look-alike apostrophes (`’ ‘ ʼ ′ ＇ ´`) and dashes (`‐ ‑ ‒ – — −`) to `'` and `-`, casefold, then strip again. Names and ids are folded into the patterns; the report is folded one character at a time with an index map back to the original, so line numbers and the printed text stay the report's. Word boundaries (`(?<!\w)…(?!\w)`) are applied to the folded text, so `Priyanka`, `Tomasz` and `priya-ramanx` still do not hit. Ruling as written: an accent-less spelling counts as the name.
- **Anchor:** `scripts/leak-check.py:30-32` (`name_pattern` escapes the name exactly as `people.names` spells it) and `:62-65` (the text is matched as it is).
- **What the code does:** each name becomes a regex of its exact characters, compared case-insensitively. Nothing makes the report text and the name the same Unicode form first.
- **Failure scenario:** `people.names` has `"tomas-guerrero": "Tomás Guerrero"` (the `á` is one character, NFC). Three ways the same name reaches a report and is missed (`0 name(s) found`, exit 0):
  1. **Decomposed:** `Tomás` written as `a` + a combining accent (NFD), which macOS file names, some PDF and web copy-paste give. It looks identical.
  2. **Accent dropped:** `Tomas Guerrero`, as in a Jira user name, an email display name or plain-text export.
  3. **Curly apostrophe:** a name stored as `Sean O'Neill` written `Sean O’Neill` — Markdown tools and Claude's own prose often turn `'` into `’`.
  Expected: each is a hit for the person (exit 1). Tests: `TestHB102.test_decomposed_accent_is_caught`, `test_name_without_its_accent_is_caught`, `test_curly_apostrophe_is_caught`.
- **Rule broken:** `leak-check.py` docstring ("A hit is, case-insensitive ... a person's full name"); `docs/SOURCES.md` `people.names` ("the customer names that must never reach a shared report").
- **Kind:** functional — privacy.
- **Fix:** add `fold(s)`: `unicodedata.normalize("NFKD", s)`, drop combining marks (`unicodedata.combining(ch)`), map the apostrophe and dash look-alikes (`’ ‘ ʼ ′` → `'`, `‐ ‑ – —` → `-`), then `casefold()`. Build each pattern from `fold(name)` and match it against `fold(text)`. Keep the line number right: folding can change string length, so fold line by line (or keep an index map) and, with HB-101, fold the whole text once and count `\n` in the folded text (folding never adds or removes a `\n`). Print the original text of the hit where you can, else the folded form. Why it works: both sides are reduced to the same plain form, so every spelling of the same name compares equal.
- **Needs a ruling:** yes (ordinary) — whether an accent-less spelling counts as the name. Ruling: yes; the docstring promises the person's name is caught, and "Tomas Guerrero" names the same person. **Owner decision:** no.
- **Greps run:** `accent`, `NFC`, `NFD`, `normali`, `diacritic`, `apostrophe`, `unicode` over the known sources; `git log ... --grep` for `accent`, `unicode`. Hits only in REMEDIATION.md HB-006 (a non-UTF-8 config in `check-config.py`) — different. Not known.

### HB-103 · `people.names` entries it can't read are skipped, so the leak check passes (or crashes on a list)

- **Status:** fixed. New `unreadable(names)` in `leak-check.py`, checked in `main` before matching (and `isinstance` before any `.get`): a non-object top level, `people` that is neither a map nor a list, any person entry without a non-empty string name (or list entry without an `id`), any customer that isn't a non-empty string, or no people and no customers at all, prints `leak-check: can't read people.names: <why>` and exits 2. The `{id: {"name": ...}}` shape is not accepted (still exit 2): `docs/SOURCES.md` says `people` is id -> display name, and a real export with another shape goes through `fields`. `docs/SOURCES.md` `checks.leak` now says a checker that can't check exits non-zero.
- **Anchor:** `scripts/leak-check.py:41-43` (`if not isinstance(name, str) ...: continue` — skips the person, and the id check below it); `:52-54` (the same for a customer that isn't a string); `:88` (`names.get("none")` before `isinstance(names, dict)`).
- **What the code does:** `patterns` makes a pattern only for a person whose value is a string, and silently skips the rest — including the hyphenated-id pattern for that person. The "can't read the names" guard at line 88 only asks whether `people` or `customers` is non-empty, not whether any name was read. And it calls `names.get` before checking `names` is a dict.
- **Failure scenario:** a real HR export is read through the config:
  1. `{"people": {"priya-raman": {"name": "Priya Raman", "team": "ledger"}}, "customers": ["Northwind Traders"]}` (id → record), or
  2. `{"people": [{"id": "priya-raman", "display_name": "Priya Raman"}], ...}` (a list with another field name and no `fields` map).
  A report saying `Priya Raman (priya-raman) owns it.` gets `0 name(s) found`, exit 0, and `share-check.py` passes it: not one person was checked, but nothing says so.
  3. `[{"id": "priya-raman", "name": "Priya Raman"}]` (a top-level list, the natural shape of an export): `AttributeError: 'list' object has no attribute 'get'`, a traceback, exit 1 — which the docstring says means "a hit".
  Expected: exit 2 with a `leak-check: can't read people.names: ...` message saying which entries have no readable name (fail closed), never exit 0 and never a traceback. Tests: `TestHB103.test_names_it_cannot_read_never_pass`, `test_a_list_of_names_is_a_message_not_a_traceback`.
- **Rule broken:** `leak-check.py` docstring ("2 when the names can't be read ... so a share step fails closed"); `docs/SOURCES.md` `people.names` (`people`: person id -> display name).
- **Kind:** functional (privacy, fail-open) + non-functional (operability: traceback, wrong exit code).
- **Fix:** in `main`, check `isinstance(names, dict)` first. Then validate the shape before matching: count the people entries whose name is not a non-empty string and the customers that are not non-empty strings. If any entry can't be read, print `leak-check: can't read people.names: <n> entries have no display name (e.g. priya-raman)` and return 2. (Accepting `{id: {"name": ...}}` as well is fine, as long as anything still unreadable exits 2.) Why it works: the check only says "clean" when every name it was given was actually looked for.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `people.names`, `patterns(`, `isinstance`, `names can't be read`, `fail closed` over the known sources; `git log ... --grep` for `names`. Hits: lane B HB-207/HB-208 (`escalation-stats.py` when `people.names` is none) — a different script and failure. Not known.

### HB-104 · A private key in the Figures table's Source column doesn't fail the share

- **Status:** fixed. `tier_problems` checks the header keys plus every key a Figures row cites (`rp.figure_keys`: the backticked keys, else the bare cell split on commas), and fails a Figures key the header doesn't list. Ruling as written: the template says Sources lists every key read, so a Figures key outside it fails closed. No sample report changes result (every Figures key in `tests/baseline/` is already in its header, except `ops-calendar.md`'s "all sources", which is a private report anyway).
- **Anchor:** `scripts/share-check.py:51-61` (`tier_problems` reads only `parsed["sources"]`, the header line).
- **What the code does:** the share check decides the report's sources from the header's `Sources:` line alone. `parse_report` also returns the Figures rows, each with a `source` cell naming the key the number came from, but `tier_problems` never looks at them.
- **Failure scenario:** a report's header says `Tier: internal` and `Sources: `okrs``, and its Figures table has `| oneonone.topics | open 1:1 topics | 4 | `people.one-on-ones` | |`. The report itself says it used a private key, yet `share-check.py --share leads` prints `safe to share with the leads`. Expected: exit 1, `FAIL  source `people.one-on-ones` is private` (and the understated-tier line). Test: `TestHB104.test_private_key_in_the_figures_source_column_fails_the_share`.
- **Rule broken:** `templates/_header.md:9-11` (Tier is the strictest of the keys read; Sources lists every key read); `CLAUDE.md` resolution rule 8 ("no private source"); `plans/riva-todo-features.md:80` (F2 Done when).
- **Kind:** functional — privacy (an understated tier passes).
- **Fix:** in `tier_problems`, check the union of the header keys and every backticked key in each Figures row's `source` cell (`rp.BACKTICK.findall(row.get("source", ""))`, or the bare cell if it has no backticks). Add a problem for each Figures key not listed in the header: `the Figures table cites `<key>`, which the header's Sources line doesn't list`. Then apply the private / unknown / strictest-tier rules to the union. Why it works: a number in the report is evidence of the key it came from, so a private key can't hide behind a short header.
- **Needs a ruling:** yes (ordinary) — whether the gate should read the Figures sources, given the docstring speaks of "listed" keys. Ruling: yes; the template says Sources lists every key read, so a Figures key missing from it is a header error the gate must not pass. **Owner decision:** no.
- **Greps run:** `Figures table`, `Source column`, `tier_problems`, `understated`, `share-check` over the known sources; `git log ... --grep` for `share`, `figures`, `tier`. Hits: CHANGELOG's F2/F3 "Added" lines only. Not known.

### HB-105 · A report that isn't UTF-8 crashes share-check, claims-check and drift-check with a traceback

- **Status:** fixed. `report_parts.read_report` raises `ReportError` (`can't read <path>: not UTF-8 text (<reason> at byte <n>); save it as UTF-8`, or the OS error) instead of letting `UnicodeDecodeError`/`OSError` escape. `share-check.py` prints it plus `NOT SAFE to share`, `claims-check.py` and `drift-check.py` print it; all three exit 1. drift-check still skips an unreadable *earlier* report, now by catching `ReportError`.
- **Anchor:** `scripts/report_parts.py:93-94` (`read_report` → `read_text(encoding="utf-8-sig")` raises `UnicodeDecodeError`); callers `scripts/share-check.py:102`, `scripts/claims-check.py:50`, `scripts/drift-check.py:36` catch nothing.
- **What the code does:** `read_report` decodes the file as UTF-8 and lets the error escape. `leak-check.py` (run by the same share step) handles exactly this case with a message and exit 2; the three report checkers don't.
- **Failure scenario:** a report saved as cp1252 (Windows PowerShell 5.1's `Set-Content` default — the same path as HB-006) with one `·` or `é` in it. `share-check.py` prints a `UnicodeDecodeError` traceback and never prints `NOT SAFE to share`; `claims-check.py` and `drift-check.py` do the same. Exit code is 1 by accident. Expected: one line such as `share-check: can't read <report>: not UTF-8 text (...)`, exit 1, no traceback, for all three. Test: `TestHB105.test_non_utf8_report_is_a_message_not_a_traceback`.
- **Rule broken:** runbook "operability: a traceback instead of a message"; `leak-check.py:78-82` (`except (OSError, UnicodeDecodeError)` → message, exit 2) sets the expected behaviour for the same input.
- **Kind:** non-functional — operability / resilience.
- **Fix:** in `report_parts.read_report`, catch `UnicodeDecodeError` and `OSError` and raise a `ReportError(f"can't read {path}: not UTF-8 text ({e.reason})")` (a small exception class in `report_parts`). In each of the three `main`s, catch `rp.ReportError`, print `<script>: <message>` and return 1. Leave drift-check's existing skip of unreadable *earlier* reports as it is (`drift-check.py:44-47`). Why it works: the error becomes a message the user and a test can read, and the exit code is 1 on purpose.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `UnicodeDecode`, `not UTF-8`, `read_report`, `traceback` over the known sources; `git log ... --grep` for `UTF-8`. Hits: HB-006/HB-007 (`check-config.py`), lane B HB-202 (`transcript-digest.py`) — different scripts. Not known.

### HB-106 · A `file` source whose pattern matches two files: the loader silently reads the first one

- **Status:** fixed. `load` raises `SourceError` (`source '<key>': kind 'file' matched <n> files (<first three>) - ... use kind 'glob'`) for any `file` source whose path matches more than one file, JSON or not, so the loader agrees with check-config E1; leak-check then exits 2. `docs/SOURCES.md` (kinds table) and the loader docstring say so.
- **Anchor:** `scripts/load-source.py:168-170` (`if kind == "file": return clean(_read_json(files[0]), ...)`).
- **What the code does:** `cc.resolve_files` reads a `file` path that doesn't exist literally as a pattern (`docs/SOURCES.md:14`), so it can return several files. `load` keeps `files[0]` — the first in sort order — and drops the rest without a word.
- **Failure scenario:** a local config has `"people.names" = { kind = "file", path = "hr/names-*.json" }` and the folder holds `names-2026-08.json` and `names-2026-09.json` (a monthly export). `load-source.py people.names` prints only the August file (exit 0); the leak check therefore never looks for anyone hired in September, so a report naming the new hire passes `leak-check.py` and the share step. For any other key the skill silently reads the oldest export. `check-config.py` does flag this (E1, "kind 'file' takes one path, not a pattern"), but skills run the loader directly, and a local config isn't checked by `run-tests.py`. Expected: the loader refuses (`SourceError`: `source 'people.names': kind 'file' matched 2 files (hr/names-2026-08.json, ...) - use kind 'glob'`, exit 1), so the leak check exits 2 and the share fails closed. Test: `TestHB106.test_file_source_matching_two_files_is_refused_not_first_file`.
- **Rule broken:** `docs/SOURCES.md:7` (`file`: "One file"); `load-source.py` docstring ("file (JSON) the data") and `check-config.py:542` (the same input is an error there).
- **Kind:** functional — privacy (partial `people.names`) and wrong data.
- **Fix:** in `load`, for `kind == "file"`, if `len(files) > 1` raise `SourceError` naming the count and the first few files and saying to use `glob`. Why it works: the loader and check-config now agree that a `file` source is exactly one file, and the leak check fails closed instead of checking half the names.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `files[0]`, `first file`, `pattern`, `more than one file`, `one path, not a pattern` over the known sources; `git log ... --grep` for `pattern`, `file source`. Hits: HB-010/HB-012 (`check-config.py` path handling; HB-010 kept the E1 for this input) — the loader was never changed. Not known.

### HB-107 · A `fields` rename onto a name the record already has gives a result that depends on key order

- **Status:** fixed. `apply_fields` first copies the fields that are neither a rename source nor shadowed (a field named `helm_name` in a dict that also has its `source_name`), then writes the renamed fields, so the result no longer depends on key order. Ruling (from `docs/SOURCES.md` "The loader renames `source_name` to `helm_name` in every record" and the plan's change C, `plans/riva-todo-features.md:156-158`: the config map is what Helm's name means, "without reshaping the file"): the renamed field wins and the source's own same-named field is left out, not erroring, since a real export with an unrelated display-name field is valid input. Recorded in `docs/SOURCES.md`.
- **Anchor:** `scripts/load-source.py:84-86` (`back = {...}; return {back.get(k, k): ... for k, v in data.items()}`).
- **What the code does:** `apply_fields` rebuilds each dict, renaming `source_name` to `helm_name`. If the record also has a field that is already called `helm_name`, both land on the same key and the one that comes later in the file wins.
- **Failure scenario:** a real org export has both `team_id` (`"ledger"`) and `team` (a display name, `"Ledger squad"`). Helm's `team` is the squad id, so the config says `fields = { team = "team_id" }`. For a record written `{"team_id": "ledger", "team": "Ledger squad"}` the loader returns `{"team": "Ledger squad"}`: the rename is lost and every per-team count keyed on `team` misses its squad. Written the other way round, the same data gives `"ledger"`. Expected: `"ledger"` both ways. Test: `TestHB107.test_rename_wins_over_a_field_already_called_the_helm_name`.
- **Rule broken:** `docs/SOURCES.md:25` ("The loader renames `source_name` to `helm_name` in every record").
- **Kind:** functional — wrong numbers.
- **Fix:** in `apply_fields`, for each dict, first copy every key that is *not* a rename target and not shadowed (skip a key `k` when `k` is a `helm_name` and that dict also has its `source_name`), then write the renamed keys, so the renamed value always wins. Simplest: `out = {k: ... for k, v in data.items() if not (k in fields and fields[k] in data)}`, then rename. Why it works: the config's mapping is the stated meaning of `helm_name`; a field that merely shares the name is the source's own, unrelated field and is shadowed, not merged by position.
- **Needs a ruling:** yes (ordinary) — what happens to the shadowed original `team`. Ruling: drop it from the output (it is not a Helm field under that name); a fixer may instead keep it under its source name only if no other rename targets that. **Owner decision:** no.
- **Greps run:** `apply_fields`, `rename`, `collid`, `clobber`, `overwrit`, `fields map` over the known sources; `git log ... --grep` for `apply_fields`, `rename`, `fields`. Hits: the feature commits only (`967ebbd`, `3986155`). Not known.

### Areas swept, nothing found

- **Tier parsing and ordering** (`share-check.tier_problems`): missing / unknown / private header tier, case (`Tier: Internal`), an understated tier against private and internal sources, unknown and group keys (`finops.*`), keys with stray spaces in backticks — all fail closed or are already covered by `tests/features/test_f2_sharing.py`.
- **Header layout**: a missing `Sources:` line, a Sources bullet list on the following lines, `**Sources:**`, `Tier:` in backticks or bold, CRLF, a BOM — all fail closed (refuse) rather than pass.
- **Leak-check forms that already work**: possessives (`Raman's`, `Raman’s`), bold around the name, doubled spaces, a hyphenated id in any case, ids inside paths (`one-on-ones/priya-raman.json`), customers with `&` or a trailing `.`.
- **The sample shareable reports** (`tests/baseline/leads-note.md`, `risk-scan-leads.md`, `exec-brief-manager.md`, `project-charter-unified-checkout.md`): pass the share check, and contain no first or last name from `mock-data/people/names.json`.
- **`career.engineers` names** all match `people.names`; no fixture JSON carries a display name missing from it.
- **`report_parts` Figures parsing**: separator rows, escaped pipes, backtick unwrapping, short rows, number comparison (`12` = `12.0` = `12.00`, `1,234` = `1234`).
- **Loader**: drops before and after renames, renames at depth and in lists, BOM, bad JSON, `none` / missing keys, glob output, mcp placeholder, `--get` / `--count` paths used by the sample reports.
