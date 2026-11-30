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

## Batch 2 — the loader's command and drop edges, then the report checks (HB-108..HB-115)

Area: the rest of `scripts/load-source.py` (area 2: command output that isn't one JSON document,
`mcp`, `--get` / `--count`, the batch-1 leads), then `claims-check.py`, `drift-check.py`,
`check-snapshot.py` and the shared `report_parts.py` (area 3). Repros: new classes at the end of
`tests/bughunt/test_hb_a_loader.py` (HB-108..HB-111) and `tests/bughunt/test_hb_a_trust.py`
(HB-112..HB-115). 8 bugs, all proven by a failing test. Four let data the rules keep out reach a
skill or a shared report (HB-108, HB-109, HB-110, HB-114), one lets a planted wrong figure pass
(HB-113), two break the read-only rule (HB-111, HB-112), and one is a crash (HB-115).

### Fix order

| Order | Group | Ids | Model | Why together |
|---|---|---|---|---|
| 1 | Loader: command output | HB-108, HB-110 | opus | Both in `load()`'s `command` branch and `run_command`; the placeholder shape lanes B and C test for (`stdout` + `drop_fields`) must stay recognisable |
| 2 | Loader: unreadable drop line | HB-109 | sonnet | One check in `drop_list` |
| 3 | Writes | HB-111, HB-112 | opus | One wider `command_write_word` (check-config W1 and the loader share it), then claims-check calls it too; needs the word/flag ruling and guards against false alarms |
| 4 | Figures rows not read | HB-113 | opus | `report_parts.parse_report` + `claims-check`; drift-check reads the same rows |
| 5 | Config mismatch | HB-114 | opus | `share-check.py` (a helper in `report_parts` so claims/drift can reuse it) |
| 6 | Snapshot crash | HB-115 | sonnet | Hashable guards in `check-snapshot.check` |

### HB-108 · A command source's output that isn't one JSON document reaches the skill with its dropped fields in it

- **Anchor:** `scripts/load-source.py:193-197` (`except json.JSONDecodeError: return {"stdout": r.stdout, ...}`).
- **What the code does:** for a `command` source it runs the command and tries `json.loads` on the whole output. If that fails, it returns the raw output text under `stdout`, with a note asking the skill not to read the fields in `drop_fields`. The drop is never applied to that text.
- **Failure scenario:** `career.engineers` (Drop fields: `performance`) is a read-only CLI that prints JSON Lines — one JSON record per line, the usual export shape (`jq -c`, most `--jsonl` flags) — or prints `fetched 1 record` before its JSON. `load-source.py career.engineers` exits 0 and prints `{"stdout": "{\"id\": \"e1\", ..., \"performance\": \"on a plan\"}\n...", "drop_fields": ["performance"], ...}`; `--get stdout` prints the raw lines. Every engineer's last review outcome is now in front of the skill. Expected: the value `on a plan` appears nowhere in the loader's output. Test: `TestHB108.test_non_json_command_output_never_carries_a_dropped_field` (JSON Lines, and a log line then JSON; whole output and `--get stdout`).
- **Rule broken:** `plans/riva-todo-features.md:160-161` ("The loader removes them before any skill sees the data") and `:297` ("no fixture or loader output contains a `drop_fields` field"); the loader's own docstring, line 6 ("a dropped field never arrives").
- **Kind:** functional — privacy.
- **Fix:** in the `command` branch, when `json.loads` fails: (1) try JSON Lines — if every non-blank line parses as JSON, `clean()` the list of records and return it; (2) otherwise, when `names` (the drop list) is non-empty, raise `SourceError(f"source '{key}': the command's output is not JSON, so its dropped fields ({', '.join(names)}) can't be removed")` — exit 1, nothing printed; (3) only when nothing is dropped, keep today's `{"stdout": ...}` placeholder (lanes B and C detect it). Update the docstring's `command` line and `docs/SOURCES.md:23` ("For a non-JSON source the loader lists them") to say a command with dropped fields must print JSON or JSON Lines. Why it works: the loader either removes the field itself or prints nothing, so the field can never pass through as text.
- **Needs a ruling:** yes (ordinary) — the docstring and `docs/SOURCES.md:23` describe the placeholder; the plan's definition of done (`:297`) is the contract, so it wins. Suggested: JSON Lines parsed, other text refused when there is anything to drop. **Owner decision:** no.
- **Ruling (fixer):** the plan's done-when (`:297`) wins over the old placeholder text. JSON Lines is parsed and cleaned; any other text is refused when the key drops a field; the `{"stdout": ...}` placeholder stays only for keys that drop nothing, so lanes B and C still recognise it. `docs/SOURCES.md:23` and the loader docstring now say so.
- **Greps run:** `JSON Lines`, `stdout`, `not JSON`, `drop_fields`, `placeholder`, `load-source` over the known sources; `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep` for `stdout`, `not JSON`, `drop`. Hits: lane A's own batch-1 lead (this bug, unproven), and lanes B/C's HB-203/HB-210/HB-301, which make *their* scripts treat the placeholder as no data — they never look at what the placeholder carries. Not a duplicate.

### HB-109 · A `Drop fields:` line the loader can't read means "drop nothing", so `performance` arrives

- **Anchor:** `scripts/load-source.py:73-76` (`drop_list`: `return list(entry.get("drop_fields") or [])`).
- **What the code does:** `check-config.load_source_meta` returns `drop_fields = None` when a key's `Drop fields:` line is missing or malformed (and `[]` only for `none`). `drop_list` turns that `None` into `[]`, so the loader drops nothing and carries on.
- **Failure scenario:** someone edits `docs/SOURCES.md` and writes `` Drop fields: `performance` (HR only) ``, `Drop fields: performance` (no backticks), or deletes the line while moving a section. Until `check-config` is next run (E8 would catch it), every `load-source.py career.engineers` returns all 23 engineers with `performance`. Expected: the loader refuses (`SourceError`, exit 1, e.g. "docs/SOURCES.md has no readable Drop fields line for career.engineers") or still drops. Test: `TestHB109.test_a_broken_drop_fields_line_fails_closed` (three edits, through `load(..., sources_doc=<temp copy>)`).
- **Rule broken:** `docs/SOURCES.md:23` (the line is `none` or a backticked list; the loader removes those fields); `plans/riva-todo-features.md:297`. Unknown is not the same as none: a privacy gate must fail closed.
- **Kind:** functional — privacy (fail-open).
- **Fix:** in `drop_list`, when the key is in SOURCES.md and its `drop_fields` is `None`, raise `SourceError` naming the key and quoting its `errors`. Keep `[]` for `none`. (A key that isn't in SOURCES.md at all is E3's business; leave it.) Why it works: the loader only runs when it knows exactly what to remove.
- **Needs a ruling:** no. **Owner decision:** no.
- **Ruling (fixer):** none needed. The check sits after the `none` branch, so a `none` key still loads as `{"none": true}`; a key absent from SOURCES.md is still `[]` (E3's business).
- **Greps run:** `malformed`, `drop_list`, `Drop fields`, `fail-open`, `E8` over the known sources; `git log ... --grep` for `drop`, `E8`. Hit: lane A's batch-1 lead (this bug; it said "E8 catches it", but E8 runs only when check-config does, and the loader never runs it). Not known.

### HB-110 · Command output that isn't UTF-8 is silently mangled, so an accented name in `people.names` stops being caught

- **Anchor:** `scripts/load-source.py:147-148` (`subprocess.run(..., encoding="utf-8", errors="replace", ...)`).
- **What the code does:** it decodes the command's output as UTF-8 and replaces every byte that isn't valid UTF-8 with `U+FFFD`, without saying so.
- **Failure scenario:** on Windows a CLI writes its piped output in the ANSI code page (cp1252) — the same habit HB-006/HB-009 met. `people.names` is a command that prints `{"people": {"jose-ramon": "José Ramón"}}` in cp1252. The loader returns `"Jos� Ram�n"`, exit 0. `leak-check.py` on a report saying "José Ramón owns the contract." prints `0 name(s) found`, exit 0, so the share step would pass a named person. Expected: no `U+FFFD` in the loader's output (decode it right, or refuse), and the leak check does not pass. Test: `TestHB110.test_command_output_that_is_not_utf8_is_not_silently_mangled`.
- **Rule broken:** `plans/riva-todo-features.md:166` ("read as UTF-8 with an optional byte-order mark"); `leak-check.py` docstring (a person's full name is a hit); F2 Done when (`:80`).
- **Kind:** non-functional (resilience), with a privacy effect.
- **Fix:** run the command in bytes (drop `text`/`encoding`), decode `stdout` with `utf-8-sig` strictly, and on `UnicodeDecodeError` raise `SourceError(f"source '{key}': the command's output is not UTF-8 ({e.reason} at byte {e.start}); make it print UTF-8")`. Decode `stderr` with `errors="replace"` (it is only shown in messages). `share-check.leak_check` uses `r.stdout` / `r.stderr` as text, so return them decoded (for example a small result object, or `CompletedProcess` with the decoded strings put back). Why it works: a name is either read exactly or the read fails closed — never quietly changed.
- **Needs a ruling:** yes (ordinary) — refuse vs. fall back to the locale encoding. Refusing is suggested: a fallback guesses, and a wrong guess is the same silent failure. **Owner decision:** no.
- **Ruling (fixer):** refuse, not fall back to the locale code page — a guessed encoding fails as silently as `errors="replace"`. `run_command` decodes stdout as strict `utf-8-sig` for every caller (so a non-UTF-8 leak checker also fails the share), stderr with `replace`.
- **Greps run:** `cp1252`, `errors=`, `replace`, `run_command`, `UTF-8`, `encoding` over the known sources; `git log ... --grep` for `UTF-8`, `encoding`, `cp1252`. Hits: HB-006/HB-009 (check-config), HB-105 (reports), HB-202 (transcripts) — all files, none command output. Not known.

### HB-111 · The loader runs a command that writes a file: shell redirects, `tee`, and `--write` / `--save` flags pass the read-only check

- **Anchor:** `scripts/check-config.py:164-181` (`command_write_word`), used by `scripts/load-source.py:142` (refuse) and by check-config W1.
- **What the code does:** it looks for write *words* (`delete`, `post`, `set`, ...) and the curl / `gh api` flags that send data. It never looks at shell output redirection (`>`, `>>`), `tee`, or a `--write…` / `--save` flag; `write` was left out on purpose because of curl's read-only `--write-out` (HB-003 ruling).
- **Failure scenario:** each of these runs, exit 0, and leaves a file behind: `run = 'echo x> "%HB111_TARGET%"'` (the shape of any `riva-jira tickets --json > cache.json && type cache.json` cache), and `run = "python scripts/flow-stats.py --write-baseline --json"`, which saves `flow-baseline-2026-09-01.json` into `output_dir` — the file later flow-audit runs compare against. `check-config --strict` gives no W1 for either. `command_write_word` also returns `None` for `... | tee tickets.json`, `... >> tickets.json`, `python scripts/world-model.py --write` and `riva-jira export --save tickets.json`. Expected: the loader refuses (exit 1) and writes nothing; W1 warns. Test: `TestHB111.test_a_command_that_writes_a_file_is_refused` (two run sub-tests, four word sub-tests; the runs hold no temp path, so a random temp-folder name can't trip a write word).
- **Rule broken:** `CLAUDE.md:53` (`command`: "run it (read-only)") and `:77` ("Sources are read-only, whatever the kind"); `load-source.py` docstring ("Refused (exit 1) if `run` has a write word").
- **Kind:** functional — read-only rule.
- **Fix:** in `command_write_word`, per pipeline segment (split on `|`, `||`, `;`, `&&`, `&` before tokenising, so `tee` starts its own segment): (1) a `>`/`>>` redirect — a token that is or starts with `>`, `>>`, `1>`, or a word with `>` inside it (`x>file`) — unless its target is a null device (`/dev/null`, `nul`, `NUL`) or it is `2>&1` → return `">"`; (2) a segment whose command name is `tee` → `"tee"`; (3) a flag `--write`, `--write-<anything>` except `--write-out`, or `--save` → that flag. Keep W1 a warning. Why it works: these are how a read command most often turns into a write with no write verb in sight.
- **Needs a ruling:** yes (ordinary, like HB-020's word list) — the exact redirect and flag set, weighed against false alarms: `2>/dev/null`, `2>nul`, `2>&1` and curl's `--write-out` must stay quiet (add them to the test as guards when fixing). **Owner decision:** no.
- **Ruling (fixer):** a new `command_file_write` in check-config, called at the end of `command_write_word` (so W1 and the loader both see it). It tokenises with `shlex` punctuation mode, so a `>` inside quotes (`python -c "print(1>0)"`) is not a redirect. Writes: `>`, `>>`, `&>`, `2> file` (stderr into a file is still a file); `tee` as a segment's command; `--write`, `--write-*`, `--save` and their argparse prefixes (`--wr`, `--sav`), since Helm's scripts accept a shortened flag. Quiet: `2>/dev/null`, `2>nul`, `2>&1`, curl's `--write-out`. These are Helm's only writing flags today (`world-model --write`, `flow-stats --write-baseline`, `repo-standards --save`). W1 stays a warning.
- **Greps run:** `redirect`, `tee`, `--write`, `--save`, `write word`, `command_write_word`, `write-baseline` over the known sources; `git log ... --grep` for `write`, `W1`. Hits: HB-003/HB-020 rulings (left `write` out for `--write-out`; no redirect or `tee` ever listed), the round-1 lead "`vault write` is still unflagged" (a verb — a different input), lane B HB-209 (world-model `--write` in tests, not the loader). Not a duplicate.

### HB-112 · claims-check runs a Check that writes a file, and passes it

- **Anchor:** `scripts/claims-check.py:35-45` (`check_command`: only the `python scripts/<file>.py` shape is checked; the flags are never looked at), run at `:61-67`.
- **What the code does:** any Check that starts `python scripts/` and names a real script runs with whatever flags follow.
- **Failure scenario:** a flow-audit report's Figures row has Check `python scripts/flow-stats.py --write-baseline --fact flow.outside-team` (the skill's documented command is `flow-stats.py --write-baseline`, `.claude/skills/flow-audit/SKILL.md:104`, so copying it into a Check is an easy slip). `claims-check.py` prints `OK flow.outside-team = 1`, exit 0, and has written `flow-baseline-2026-09-01.json` into `output_dir` — every re-check writes again, and the next flow-audit compares against it. `python scripts/world-model.py --write` as a Check also writes a snapshot (then reports WRONG). Expected: `REFUSED` (a Check must be read-only), exit 1, nothing written. Test: `TestHB112.test_a_check_that_writes_a_file_is_refused`.
- **Rule broken:** `claims-check.py:11-12` (Checks "must be read-only and print only the value"); `CLAUDE.md:77`.
- **Kind:** functional — read-only rule.
- **Fix:** in `check_command`, after the shape checks, `w = ls.cc.command_write_word(check)`; if set, return `(None, f"a Check must be read-only; it has '{w}'")`. Depends on HB-111 for `--write*` / `--save`. Why it works: claims-check then refuses exactly what the loader refuses.
- **Needs a ruling:** no (follows HB-111's list). **Owner decision:** no.
- **Ruling (fixer):** claims-check calls the shared `command_file_write`, not the whole `command_write_word`: the verb list refuses about 60 valid Checks in `tests/baseline/` (fact ids such as `flow.commit-done...`, `escalations.update-gap-...`, and `org-move.py`), and a Check runs a Helm script with no shell, so its only way to write is one of the script's own flags.
- **Greps run:** `claims-check`, `Check command`, `read-only`, `check_command` over the known sources; `git log ... --grep` for `claims`, `Check`. Hit: lane A's batch-1 lead (this bug, unproven). Not known.

### HB-113 · claims-check passes Figures rows it never read, so a wrong figure goes through

- **Anchor:** `scripts/report_parts.py:86-104` (the Figures scan: the header maps only exact column names, lines not starting with `|` are skipped, the first non-table line after a table ends the scan), used by `scripts/claims-check.py:56-60`.
- **What the code does:** it reads one pipe-led table under `## Figures`. A column it doesn't know is ignored, so a row with no recognised Check cell counts as "unchecked" (allowed, exit 0); a table without outer pipes gives zero rows; a second table is never reached.
- **Failure scenario:** a report states `P1 pickup SLA, hours = 99` (the source says 1) in a Figures table that is (a) headed `Check command` instead of `Check` → `UNCHECKED ... 0 wrong`, exit 0; (b) written without the outer pipes (`Fact id | Figure | ...`, valid GitHub Markdown) → `0 ok, 0 wrong, ... 0 unchecked`, exit 0; (c) the second of two tables (a note, then "From the earlier run:" and another table) → only the first is checked, exit 0. drift-check can't see those rows either. Expected: exit 1 for all three. Test: `TestHB113.test_a_figures_table_it_cannot_read_fails`.
- **Rule broken:** F3 Done when (`plans/riva-todo-features.md:81`: "A test report with one wrong figure ... fails"); `templates/_header.md` (the Figures table's five columns).
- **Kind:** functional — false pass.
- **Fix:** make `parse_report` record what it couldn't read and make claims-check (and drift-check) fail on it: (1) a header row missing `fact id`, `value` or `check` → a `figures_problems` entry ("the Figures table has no 'Check' column"); (2) read a table whose lines don't start with `|` (while in the section, a line with an unescaped `|` is a table line); (3) keep scanning to the next `## ` heading, so every table in the section is read (each with its own header row), instead of stopping at the first non-table line. claims-check prints each problem as `ERROR` and exits 1. Why it works: no row in the Figures section can be silently left out.
- **Needs a ruling:** no. **Owner decision:** no.
- **Ruling (fixer):** required columns are Fact id, Value and Check (what a re-check needs); Figure and Source stay optional, as before. A table line is one that starts with `|` or holds an unescaped `|`; a blank or prose line ends a table, and the next table needs its own header row. Problems go in `parse_report()['figures_problems']`; claims-check counts each as an error, drift-check fails on the report's own problems. share-check now also sees rows in a second table or one without outer pipes (same parser), but does not fail on a missing column — not needed for this bug.
- **Greps run:** `Figures table`, `column`, `unchecked`, `leading pipe`, `parse_report` over the known sources; `git log ... --grep` for `figures`, `claims`. Hits: HB-104 (Source column, share-check — a different column and check) and batch 1's "areas swept" note (separator rows, escaped pipes, short rows only). Not known.

### HB-114 · share-check never compares the report's `Config:` line with the config in force, so a real report is leak-checked against the wrong names

- **Anchor:** `scripts/share-check.py:105-119` (`choose_config` → `leak_check(report, config, ...)`; `parsed["config"]` is never used).
- **What the code does:** the leak check reads `people.names` from whatever config is in force (`--config`, then `HELM_CONFIG`, local, example). The report's header says which config built it (`Config: local`, or a path), but share-check never reads that.
- **Failure scenario:** a report built from a real config (`people.names` → real names) says `Config: <that path>` (or `Config: local`) and mentions "Rosa Real". Checked with its own config: `FAIL leak check`, exit 1 (the test's control). Checked with `--config` pointing at a test config — or with `HELM_CONFIG=helm.config.example.toml` still set in the shell from a test run — the names list is the fictional one: `0 name(s) found`, `safe to share with the leads`, exit 0. Expected: exit 1, saying the report was built with another config. Test: `TestHB114.test_share_check_with_another_config_than_the_report_fails` (a path and `local`).
- **Rule broken:** `CLAUDE.md:63` (rule 7: the header names the config used — the one the report's data came from); F2 Done when (`plans/riva-todo-features.md:80`); `share-check.py` docstring ("the leak check finds a person's or customer's name").
- **Kind:** functional — privacy (false pass of the share gate).
- **Fix:** add `report_parts.config_matches(header_value, config_path)`: `example` ↔ `cc.EXAMPLE_CONFIG`, `local` ↔ `cc.LOCAL_CONFIG`, anything else is a path (resolved against the repo root when relative) compared after `Path.resolve()` and `os.path.normcase`. In share-check, a missing `Config:` or a mismatch is a `FAIL` ("the report was built with config X, but this check uses Y; run it with --config X"). claims-check and drift-check may use the same helper (not needed for the test). Why it works: the names the leak check uses are always the ones that sit beside the report's data.
- **Needs a ruling:** yes (ordinary) — how labels map to paths (above), and whether a header with no `Config:` fails (suggested: yes, fail closed, as a missing `Tier:` does). **Owner decision:** no (no change to the resolution rule; it only reads what rule 7 already makes every report write).
- **Ruling (fixer):** `report_parts.config_file()` maps `example` → `helm.config.example.toml`, `local` → `helm.config.local.toml` (case-insensitive, backticks or quotes stripped), anything else is a path, relative ones from the repo root; `config_matches()` compares resolved, case-normalised paths. A header with no `Config:` fails, as a missing `Tier:` does. Only share-check uses it (claims-check and drift-check unchanged). The feature test `test_f2_sharing` and batch-1 repros in `test_hb_a_sharing` ran `Config: example` reports with a temp config — exactly the mismatch this bug is about — so their helpers now write the temp config's path into the report's `Config:` line, and `test_f2_sharing` gains `test_report_built_with_another_config_fails`.
- **Greps run:** `config in force`, `Config: line`, `mismatch`, `choose_config`, `share-check` over the known sources; `git log ... --grep` for `share`, `config`. Hit: lane A's batch-1 lead (this bug, unproven). Not known.

### HB-115 · A snapshot with a list or object where a name should be crashes check-snapshot with a traceback

- **Anchor:** `scripts/check-snapshot.py:94-96` (`key in ids` / `ids.add(key)`), `:100` (`t.get("type") not in TEAM_TYPES`), `:105` (`p.get("team") not in teams`), `:111` (the `in_conflict` set).
- **What the code does:** after recording "should be str" for a bad field, it still uses the value as a set member. A list or dict there raises `TypeError: unhashable type`.
- **Failure scenario:** the snapshot is hand-edited to record answers (lane C's HB-306 calls it "the hand-edited snapshot"). Writing `"id": ["platform"]` on a team, `"type": ["platform"]`, a person's `"team": {"id": "ledger"}`, or a conflict's `"unit": ["repo:x"]` gives a Python traceback, exit 1, and none of the snapshot's problems listed. Expected: `ERROR ... should be str: [...]` lines and `N error(s)`, exit 1. Test: `TestHB115.test_a_wrong_type_is_listed_not_a_traceback` (four edits).
- **Rule broken:** `check-snapshot.py` docstring ("exit 1 with every problem listed").
- **Kind:** non-functional — operability.
- **Fix:** use a value as a set member only when it is a `str`: skip the duplicate check for a non-string id (it already has a type error), test membership as `isinstance(v, str) and v in TEAM_TYPES` / `... in teams`, and build `teams`, `people`, `in_conflict` and `unit_ids` from string values only. Why it works: a wrong-typed value is reported once by the shape check and never reaches a hash.
- **Needs a ruling:** no. **Owner decision:** no.
- **Ruling (fixer):** none needed. A `_in()` helper treats an unhashable value as not a member, and the id/team/unit sets hold string values only, so each wrong-typed value is reported once by the shape check and then as "not in teams" / "not one of" where it is used.
- **Greps run:** `check-snapshot`, `unhashable`, `TypeError`, `traceback` over the known sources; `git log ... --grep` for `snapshot`, `unhashable`. Hits: HB-005 (`kind = ["file"]` in check-config — another script) and lanes B/C's snapshot readers (HB-307, HB-314, which call check-snapshot but never with these inputs). Not known.

### Areas swept, nothing found

- **claims-check Check refusal:** `python scripts/../x.py`, `python scripts/sub/../../tests/x.py`, `python scripts/"../x.py"`, a script that doesn't exist, `python3 ...`, `python -c`, and shell metacharacters (`;`, `&&`, `>`, `|`) — all refused or harmless, because a Check never runs through a shell (`command_argv` gives an argv list for `python`).
- **Value comparison:** `12`/`12.0`/`+12`/`.5`/`0.5`, `1,234`/`1234`, `1,2`, `1.234` vs `1,234`, trailing text, `**13**`, `%` and `$` — each either compares right or fails closed (a formatting difference reads as WRONG, never as a pass). Floats only collide above 2^53, which no figure reaches.
- **drift-check:** ran every `tests/baseline/*.md` against the folder — no contradictions. As-of dates compare as strings, but every report uses the template's `YYYY-MM-DD` (all 33 baseline headers), so `2026-9-1` isn't reachable; a later report is skipped; a missing date counts as a contradiction, as documented.
- **check-snapshot owner rule:** agreeing claims, disagreeing claims, an answer overriding claims, an answer still in conflicts, no claims with an owner, an invalid claim beside a valid one, an answer team not in teams — all reported.
- **Loader `mcp`, `--get`, `--count`:** mcp placeholder, `--get` through a dropped field (refused), `--get` on a renamed field, a negative list index, `--count` on a dict or a string, `--get` on a `none` source (exit 1). Not filed (no reachable harm today): `--get` can't reach into a file of a glob source, because the file path holds dots (`files.mock-data/initiatives/x.json.id`); no Check uses it. Kept as a lead.
