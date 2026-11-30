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
- **Rule broken:** `plans/todo-list-features.md:80` (F2 Done when: "A report built from a private source fails the share step"); `templates/_header.md:11` ("Sources: every key the report read"); `share-check.py` docstring ("a listed key's tier ... is private").
- **Kind:** functional — privacy (false pass of the share gate).
- **Fix:** in `parse_report`, after a `Sources:` line, keep reading the header: every following non-blank line that is not a new header field (`Config:`, `As of`, `Tier:`) and not a heading adds its backticked keys too (a continuation line). Also collect keys from every `Sources:` line in the header, not only the first (drop the `and not out["sources"]` guard and extend the list). Keep the order and drop repeats. Why it works: every key the header names, on however many lines, reaches `tier_problems`, so a private one is seen.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `continuation`, `wrapped`, `second line`, `Sources:`, `parse_report`, `report_parts`, `tier_problems` over the known sources (CHANGELOG, ROADMAP, tests/RESULTS.md, tests/bughunt/REMEDIATION.md, round-1 backlog, all three ledgers and backlogs); `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep` for `Sources`, `report_parts`, `share`, `wrap`. Only hit: round-1 backlog line 12, a wrapped "Data it reads" bullet in `check-config.py` — a different file and parser. Not known.

### HB-101 · A name split across a line break passes the leak check

- **Status:** fixed. `find_leaks` matches each pattern over the whole (folded) text, so the `\s+` between words spans the line break; the line number is counted from the match start in the original text. The returned matched text is the report's own (so `test_f2_sharing`'s `"bella  cruz"` still holds); the printed hit collapses whitespace to one space.
- **Anchor:** `scripts/leak-check.py:62-65` (`for n, line in enumerate(text.splitlines(), 1): ... pat.finditer(line)`).
- **What the code does:** `find_leaks` runs each name pattern on one line at a time. The pattern allows any run of whitespace between first and last name (`\s+`), but a line never contains the line break, so a name broken over two lines can't match.
- **Failure scenario:** Markdown is often hard-wrapped at 80–100 columns. A report line `- The contract freeze is with Priya` followed by `  Raman, due Friday.` names Priya Raman. `leak-check.py` prints `0 name(s) found` (exit 0) and `share-check.py --share leads` says `safe to share with the leads`. Markdown renders the two lines as one paragraph, so the shared page shows "Priya Raman". Expected: a hit `line 4: Priya\n  Raman (person priya-raman)` (or similar), exit 1, and the share refused. Test: `TestHB101.test_name_split_across_a_line_break_is_caught`.
- **Rule broken:** `leak-check.py` docstring ("A hit is ... a person's full name"); `plans/todo-list-features.md:80` (F2: "a test fixture with a planted name is caught").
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
- **Rule broken:** `templates/_header.md:9-11` (Tier is the strictest of the keys read; Sources lists every key read); `CLAUDE.md` resolution rule 8 ("no private source"); `plans/todo-list-features.md:80` (F2 Done when).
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

- **Status:** fixed. `apply_fields` first copies the fields that are neither a rename source nor shadowed (a field named `helm_name` in a dict that also has its `source_name`), then writes the renamed fields, so the result no longer depends on key order. Ruling (from `docs/SOURCES.md` "The loader renames `source_name` to `helm_name` in every record" and the plan's change C, `plans/todo-list-features.md:156-158`: the config map is what Helm's name means, "without reshaping the file"): the renamed field wins and the source's own same-named field is left out, not erroring, since a real export with an unrelated display-name field is valid input. Recorded in `docs/SOURCES.md`.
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
- **Rule broken:** `plans/todo-list-features.md:160-161` ("The loader removes them before any skill sees the data") and `:297` ("no fixture or loader output contains a `drop_fields` field"); the loader's own docstring, line 6 ("a dropped field never arrives").
- **Kind:** functional — privacy.
- **Fix:** in the `command` branch, when `json.loads` fails: (1) try JSON Lines — if every non-blank line parses as JSON, `clean()` the list of records and return it; (2) otherwise, when `names` (the drop list) is non-empty, raise `SourceError(f"source '{key}': the command's output is not JSON, so its dropped fields ({', '.join(names)}) can't be removed")` — exit 1, nothing printed; (3) only when nothing is dropped, keep today's `{"stdout": ...}` placeholder (lanes B and C detect it). Update the docstring's `command` line and `docs/SOURCES.md:23` ("For a non-JSON source the loader lists them") to say a command with dropped fields must print JSON or JSON Lines. Why it works: the loader either removes the field itself or prints nothing, so the field can never pass through as text.
- **Needs a ruling:** yes (ordinary) — the docstring and `docs/SOURCES.md:23` describe the placeholder; the plan's definition of done (`:297`) is the contract, so it wins. Suggested: JSON Lines parsed, other text refused when there is anything to drop. **Owner decision:** no.
- **Ruling (fixer):** the plan's done-when (`:297`) wins over the old placeholder text. JSON Lines is parsed and cleaned; any other text is refused when the key drops a field; the `{"stdout": ...}` placeholder stays only for keys that drop nothing, so lanes B and C still recognise it. `docs/SOURCES.md:23` and the loader docstring now say so.
- **Greps run:** `JSON Lines`, `stdout`, `not JSON`, `drop_fields`, `placeholder`, `load-source` over the known sources; `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep` for `stdout`, `not JSON`, `drop`. Hits: lane A's own batch-1 lead (this bug, unproven), and lanes B/C's HB-203/HB-210/HB-301, which make *their* scripts treat the placeholder as no data — they never look at what the placeholder carries. Not a duplicate.

### HB-109 · A `Drop fields:` line the loader can't read means "drop nothing", so `performance` arrives

- **Anchor:** `scripts/load-source.py:73-76` (`drop_list`: `return list(entry.get("drop_fields") or [])`).
- **What the code does:** `check-config.load_source_meta` returns `drop_fields = None` when a key's `Drop fields:` line is missing or malformed (and `[]` only for `none`). `drop_list` turns that `None` into `[]`, so the loader drops nothing and carries on.
- **Failure scenario:** someone edits `docs/SOURCES.md` and writes `` Drop fields: `performance` (HR only) ``, `Drop fields: performance` (no backticks), or deletes the line while moving a section. Until `check-config` is next run (E8 would catch it), every `load-source.py career.engineers` returns all 23 engineers with `performance`. Expected: the loader refuses (`SourceError`, exit 1, e.g. "docs/SOURCES.md has no readable Drop fields line for career.engineers") or still drops. Test: `TestHB109.test_a_broken_drop_fields_line_fails_closed` (three edits, through `load(..., sources_doc=<temp copy>)`).
- **Rule broken:** `docs/SOURCES.md:23` (the line is `none` or a backticked list; the loader removes those fields); `plans/todo-list-features.md:297`. Unknown is not the same as none: a privacy gate must fail closed.
- **Kind:** functional — privacy (fail-open).
- **Fix:** in `drop_list`, when the key is in SOURCES.md and its `drop_fields` is `None`, raise `SourceError` naming the key and quoting its `errors`. Keep `[]` for `none`. (A key that isn't in SOURCES.md at all is E3's business; leave it.) Why it works: the loader only runs when it knows exactly what to remove.
- **Needs a ruling:** no. **Owner decision:** no.
- **Ruling (fixer):** none needed. The check sits after the `none` branch, so a `none` key still loads as `{"none": true}`; a key absent from SOURCES.md is still `[]` (E3's business).
- **Greps run:** `malformed`, `drop_list`, `Drop fields`, `fail-open`, `E8` over the known sources; `git log ... --grep` for `drop`, `E8`. Hit: lane A's batch-1 lead (this bug; it said "E8 catches it", but E8 runs only when check-config does, and the loader never runs it). Not known.

### HB-110 · Command output that isn't UTF-8 is silently mangled, so an accented name in `people.names` stops being caught

- **Anchor:** `scripts/load-source.py:147-148` (`subprocess.run(..., encoding="utf-8", errors="replace", ...)`).
- **What the code does:** it decodes the command's output as UTF-8 and replaces every byte that isn't valid UTF-8 with `U+FFFD`, without saying so.
- **Failure scenario:** on Windows a CLI writes its piped output in the ANSI code page (cp1252) — the same habit HB-006/HB-009 met. `people.names` is a command that prints `{"people": {"jose-ramon": "José Ramón"}}` in cp1252. The loader returns `"Jos� Ram�n"`, exit 0. `leak-check.py` on a report saying "José Ramón owns the contract." prints `0 name(s) found`, exit 0, so the share step would pass a named person. Expected: no `U+FFFD` in the loader's output (decode it right, or refuse), and the leak check does not pass. Test: `TestHB110.test_command_output_that_is_not_utf8_is_not_silently_mangled`.
- **Rule broken:** `plans/todo-list-features.md:166` ("read as UTF-8 with an optional byte-order mark"); `leak-check.py` docstring (a person's full name is a hit); F2 Done when (`:80`).
- **Kind:** non-functional (resilience), with a privacy effect.
- **Fix:** run the command in bytes (drop `text`/`encoding`), decode `stdout` with `utf-8-sig` strictly, and on `UnicodeDecodeError` raise `SourceError(f"source '{key}': the command's output is not UTF-8 ({e.reason} at byte {e.start}); make it print UTF-8")`. Decode `stderr` with `errors="replace"` (it is only shown in messages). `share-check.leak_check` uses `r.stdout` / `r.stderr` as text, so return them decoded (for example a small result object, or `CompletedProcess` with the decoded strings put back). Why it works: a name is either read exactly or the read fails closed — never quietly changed.
- **Needs a ruling:** yes (ordinary) — refuse vs. fall back to the locale encoding. Refusing is suggested: a fallback guesses, and a wrong guess is the same silent failure. **Owner decision:** no.
- **Ruling (fixer):** refuse, not fall back to the locale code page — a guessed encoding fails as silently as `errors="replace"`. `run_command` decodes stdout as strict `utf-8-sig` for every caller (so a non-UTF-8 leak checker also fails the share), stderr with `replace`.
- **Greps run:** `cp1252`, `errors=`, `replace`, `run_command`, `UTF-8`, `encoding` over the known sources; `git log ... --grep` for `UTF-8`, `encoding`, `cp1252`. Hits: HB-006/HB-009 (check-config), HB-105 (reports), HB-202 (transcripts) — all files, none command output. Not known.

### HB-111 · The loader runs a command that writes a file: shell redirects, `tee`, and `--write` / `--save` flags pass the read-only check

- **Anchor:** `scripts/check-config.py:164-181` (`command_write_word`), used by `scripts/load-source.py:142` (refuse) and by check-config W1.
- **What the code does:** it looks for write *words* (`delete`, `post`, `set`, ...) and the curl / `gh api` flags that send data. It never looks at shell output redirection (`>`, `>>`), `tee`, or a `--write…` / `--save` flag; `write` was left out on purpose because of curl's read-only `--write-out` (HB-003 ruling).
- **Failure scenario:** each of these runs, exit 0, and leaves a file behind: `run = 'echo x> "%HB111_TARGET%"'` (the shape of any `work-jira tickets --json > cache.json && type cache.json` cache), and `run = "python scripts/flow-stats.py --write-baseline --json"`, which saves `flow-baseline-2026-09-01.json` into `output_dir` — the file later flow-audit runs compare against. `check-config --strict` gives no W1 for either. `command_write_word` also returns `None` for `... | tee tickets.json`, `... >> tickets.json`, `python scripts/world-model.py --write` and `work-jira export --save tickets.json`. Expected: the loader refuses (exit 1) and writes nothing; W1 warns. Test: `TestHB111.test_a_command_that_writes_a_file_is_refused` (two run sub-tests, four word sub-tests; the runs hold no temp path, so a random temp-folder name can't trip a write word).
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
- **Rule broken:** F3 Done when (`plans/todo-list-features.md:81`: "A test report with one wrong figure ... fails"); `templates/_header.md` (the Figures table's five columns).
- **Kind:** functional — false pass.
- **Fix:** make `parse_report` record what it couldn't read and make claims-check (and drift-check) fail on it: (1) a header row missing `fact id`, `value` or `check` → a `figures_problems` entry ("the Figures table has no 'Check' column"); (2) read a table whose lines don't start with `|` (while in the section, a line with an unescaped `|` is a table line); (3) keep scanning to the next `## ` heading, so every table in the section is read (each with its own header row), instead of stopping at the first non-table line. claims-check prints each problem as `ERROR` and exits 1. Why it works: no row in the Figures section can be silently left out.
- **Needs a ruling:** no. **Owner decision:** no.
- **Ruling (fixer):** required columns are Fact id, Value and Check (what a re-check needs); Figure and Source stay optional, as before. A table line is one that starts with `|` or holds an unescaped `|`; a blank or prose line ends a table, and the next table needs its own header row. Problems go in `parse_report()['figures_problems']`; claims-check counts each as an error, drift-check fails on the report's own problems. share-check now also sees rows in a second table or one without outer pipes (same parser), but does not fail on a missing column — not needed for this bug.
- **Greps run:** `Figures table`, `column`, `unchecked`, `leading pipe`, `parse_report` over the known sources; `git log ... --grep` for `figures`, `claims`. Hits: HB-104 (Source column, share-check — a different column and check) and batch 1's "areas swept" note (separator rows, escaped pipes, short rows only). Not known.

### HB-114 · share-check never compares the report's `Config:` line with the config in force, so a real report is leak-checked against the wrong names

- **Anchor:** `scripts/share-check.py:105-119` (`choose_config` → `leak_check(report, config, ...)`; `parsed["config"]` is never used).
- **What the code does:** the leak check reads `people.names` from whatever config is in force (`--config`, then `HELM_CONFIG`, local, example). The report's header says which config built it (`Config: local`, or a path), but share-check never reads that.
- **Failure scenario:** a report built from a real config (`people.names` → real names) says `Config: <that path>` (or `Config: local`) and mentions "Rosa Real". Checked with its own config: `FAIL leak check`, exit 1 (the test's control). Checked with `--config` pointing at a test config — or with `HELM_CONFIG=helm.config.example.toml` still set in the shell from a test run — the names list is the fictional one: `0 name(s) found`, `safe to share with the leads`, exit 0. Expected: exit 1, saying the report was built with another config. Test: `TestHB114.test_share_check_with_another_config_than_the_report_fails` (a path and `local`).
- **Rule broken:** `CLAUDE.md:63` (rule 7: the header names the config used — the one the report's data came from); F2 Done when (`plans/todo-list-features.md:80`); `share-check.py` docstring ("the leak check finds a person's or customer's name").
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

## Batch 3 — the sharing leads, then check-config (E1 `fields`, E8, E9, E7), then the fixture checks (HB-116..HB-124)

Area: the backlog leads (share-check and a Figures table with no Source column; a `fields` map with
two Helm names for one source field; drift-check's As-of handling was already swept in batch 2),
then area 4 (`check-config.py`: what counts as real data for E9, the SOURCES.md parsing behind E8,
the `fields` check in E1, and E7), then area 5 (`check-fixtures.py`'s new-key checks and
`mock-data/README.md`'s numbers against the fixtures). Repros: two classes at the end of
`tests/bughunt/test_hb_a_sharing.py` (HB-116, HB-117), `tests/bughunt/test_hb_a_config.py`
(HB-118..HB-122) and `tests/bughunt/test_hb_a_fixtures.py` (HB-123, HB-124). 9 bugs, all proven by
a failing test. Two let a private source pass the share step (HB-116, HB-117) and one strips a key's
tier and drop (HB-118); three let a config that reads real data put its reports, or itself, in the
repo without a word (HB-120..HB-122); one loses a field silently (HB-119); two are a fixture check
and fixture counts that pass a planted fault (HB-123, HB-124).

### Fix order

| Order | Group | Ids | Model | Why together |
|---|---|---|---|---|
| 1 | Report header and Figures keys | HB-116, HB-117 | opus | Both widen the keys `share-check.tier_problems` sees, through `report_parts.parse_report` / `figure_keys`; needs care to avoid false hits on prose |
| 2 | SOURCES.md defined twice | HB-118 | sonnet | One check in `check-config.load_source_meta`; the loader and share-check then fail closed through HB-109's path |
| 3 | Renames | HB-119 | sonnet | One change in `load-source.apply_fields` |
| 4 | What counts as real | HB-120, HB-121, HB-122 | opus | All in `check-config.py` (`is_test_path`, `real_data_reasons`, a check next to E7); one ruling on where each line is drawn |
| 5 | Fixture checks and counts | HB-123, HB-124 | sonnet | `check-fixtures.check_drop_fields`, then two numbers in `mock-data/README.md` |

### HB-116 · A Figures table with no `Source` column (or one headed `Sources`) hides a private key from the share check

- **Anchor:** `scripts/report_parts.py:32` (`COLUMNS` maps only the exact header `source`) and `:132-136` (`figure_keys` reads only that cell), used by `scripts/share-check.py:61-65`.
- **What the code does:** share-check adds every key a Figures row cites to the keys whose tier it checks (HB-104). It finds those keys only in a column headed exactly `Source`. A column headed anything else is dropped by `parse_report`, and a table with no such column gives every row an empty source. The `Check` cell is never looked at.
- **Failure scenario:** a leads note says ``Sources: `okrs` `` and `Tier: internal`, and its Figures row's Check is `` `python scripts/load-source.py career.engineers --count engineers` `` — the figure comes from `career.engineers` (private). (a) With the Source column headed `Sources` (an easy slip) holding `` `career.engineers` ``, or (b) with no Source column at all, `share-check.py --share leads` prints `safe to share with the leads`, exit 0. Headed `Source`, it fails (HB-104's case). Expected: exit 1 in both. Test: `TestHB116.test_a_figures_table_without_a_source_column_fails_the_share`.
- **Rule broken:** `templates/_header.md:31` (the five columns, Source among them); `share-check.py` docstring ("the Figures table's Source column cites a key the header doesn't list; that key's tier counts too"); F2 Done when (`plans/todo-list-features.md:80`).
- **Kind:** functional — privacy (false pass of the share gate).
- **Fix:** (1) share-check fails a Figures table whose header has no `Source` column (record it in `parse_report` next to HB-113's `figures_problems`, or test the header in share-check; claims-check need not change). (2) share-check also counts the key of a Check that runs `load-source.py <key>` (the first argument after the script), since that is the data the figure was read from. Why it works: a figure's source is either in the column share-check reads or the table fails, and a Check that reads a private key is seen whatever the Source cell says.
- **Needs a ruling:** yes (ordinary) — whether a table with no Source column fails claims-check too, or only the share. Suggested: only the share (claims-check doesn't need the column). **Owner decision:** no.
- **Greps run:** `Source column`, `no Source`, `figure_keys`, `tier_problems`, `load-source.py` (in a Check) over the known sources; `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c --oneline -i --grep` for `Source col`, `share`, `figures`. Hits: HB-104 (a correctly headed Source column — fixed), HB-113 (claims-check's missing columns; its ruling left share-check out), and this lane's batch-2 fixer lead (this bug, unproven). Not a duplicate.
- **Status:** fixed (with HB-117). **Ruling:** share-check fails closed on keys wherever the report names them: every cell of every Figures table (whatever its column is headed, so a Check that runs `load-source.py career.engineers` counts) is scanned for known source keys (`docs/SOURCES.md` headings), and a table with no `Source` column also fails the share. claims-check is unchanged (it doesn't need the column), as suggested. To keep ordinary words from matching, a key is found only as a whole word (`work.tickets` is not found in `work.tickets-history` or `people.names.json`), and a key with no dot (`okrs`, `meetings`, `org`, `decisions`) counts outside the Sources line only when backticked. The 41 sample reports in `tests/baseline/` give the same share-check result as before.

### HB-117 · A key written without backticks on the `Sources:` line is ignored, so a private source passes the share

- **Anchor:** `scripts/report_parts.py:87` and `:90` (`BACKTICK.findall(line)`: only backticked text counts as a key).
- **What the code does:** it takes the keys on a `Sources:` line (and its wrapped lines) from backticks only. A bare key is silently skipped. Only when no key at all is backticked does share-check fail ("no 'Sources:' keys").
- **Failure scenario:** a report header says ``Sources: `okrs`, people.one-on-ones`` (backticks forgotten on the second key — the model writes these headers by hand), or ``... people.one-on-ones, `metrics.dora` ``, or ``Sources: `okrs` and people.one-on-ones``. `people.one-on-ones` is private. `share-check.py --share leads` passes, exit 0. Expected: exit 1, naming `people.one-on-ones`. Test: `TestHB117.test_a_key_without_backticks_on_the_sources_line_still_counts` (three lines).
- **Rule broken:** `templates/_header.md:11` ("Sources: every key the report read"); `docs/SOURCES.md:22` (a report's tier is the strictest tier of the keys it read; share-check refuses a private one). A privacy gate must fail closed on what it can't read.
- **Kind:** functional — privacy (fail-open).
- **Fix:** in `parse_report`, after taking the backticked keys from a Sources line, also take every bare word in the rest of the line that looks like a source key (lower-case, at least one dot: `[a-z][a-z0-9-]*(\.[a-z0-9-]+)+`), so its tier is checked (an unknown one already fails as "no tier"). Or, stricter: record a problem when the Sources text holds anything but backticked keys, commas and `and`. Why it works: every key the line names reaches `tier_problems`.
- **Needs a ruling:** yes (ordinary) — read bare keys, or fail the line. Suggested: read them (failing blocks a report for a style slip; reading gives the right tier). **Owner decision:** no.
- **Greps run:** `backtick`, `not in backticks`, `Sources line`, `BACKTICK`, `parse_report` over the known sources; `git log ... --grep` for `backtick`, `Sources`. Hit: this lane's batch-1 lead ("Sources keys not in backticks are silently ignored (template violation, fail-open)"), unproven. HB-100 is wrapped / repeated lines — another input. Not a duplicate.
- **Status:** fixed (with HB-116). **Ruling:** read bare keys, don't fail the line (as suggested): every known key on a `Sources:` line and its wrapped lines counts, backticked or not, dotted or not. A known key named anywhere else in the header (backticked, or a dotted bare word) counts too and, when the Sources line doesn't list it, is a problem of its own, like HB-104's Figures key.

### HB-118 · A key defined twice in `docs/SOURCES.md` takes the second section's tier and drops, with no error

- **Anchor:** `scripts/check-config.py:263-268` (`load_source_meta`: a repeated `` ### `key` `` heading resets `meta[key]` and `seen[key]`), used by the loader (`load-source.drop_list`), share-check and E8.
- **What the code does:** each key heading starts a fresh entry. When the same heading appears again, the second section replaces the first one's `Tier:` and `Drop fields:` without a word; `load_source_keys` just lists the key twice.
- **Failure scenario:** someone adds a new key by copying the `career.engineers` section, sets `Tier: internal` and `Drop fields: none` for the new key, and forgets to rename the heading. `check-config.py --strict` prints `0 error(s), 0 warning(s)`; `load-source.py career.engineers` now returns every engineer with `performance`; share-check takes `career.engineers` as internal, so a report built on it can be shared. Expected: check-config exits 1 naming the key; the loader refuses or still drops `performance`. Test: `TestHB118.test_a_key_defined_twice_in_sources_md_is_an_error_not_the_last_copy` (a temp copy of SOURCES.md, through `--sources` and `load(..., sources_doc=...)`).
- **Rule broken:** `docs/SOURCES.md:20` ("`scripts/check-config.py` fails (E8) when either is missing or malformed"); `plans/todo-list-features.md:160-161` (dropped fields never reach a skill); the HB-109 ruling (unknown is not none: fail closed).
- **Kind:** functional — privacy (fail-open).
- **Fix:** in `load_source_meta`, when a heading names a key already in `meta`, add an error to that key ("defined twice in docs/SOURCES.md") and set its `tier` and `drop_fields` to `None` (unknown), ignoring the second section's lines. E8 then reports it; `drop_list` refuses (`drop_fields is None`, HB-109); share-check says "has no tier". Why it works: a key with two definitions is one nobody can trust, so every reader fails closed.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `duplicate key`, `duplicate heading`, `twice`, `load_source_meta`, `KEY_HEADING`, `E8` over the known sources; `git log ... --grep` for `SOURCES.md`, `E8`, `duplicate`. Hits: HB-109 (a broken Drop line, not a repeated heading); lane C's HB-319 / HB-327 ("twice" in CI runs and tickets — other files). Not known.
- **Status:** fixed. A second `` ### `key` `` heading sets the key's tier and drops to unknown and adds an E8 error naming the key; the second section's lines are not read. The loader then refuses the key (HB-109's path) and share-check says it has no tier, so neither copy wins.

### HB-119 · A `fields` map that gives one source field two Helm names delivers only the last one

- **Anchor:** `scripts/load-source.py:102` (`back = {source: helm for helm, source in fields.items()}`: one Helm name per source field).
- **What the code does:** it builds a reverse map from each source field to *a* Helm name. With two Helm names for one source field the dict keeps the last, so the other Helm name never appears. check-config E1 accepts the map.
- **Failure scenario:** a real ownership export has one `team` column, and the config maps it to both Helm names that mean the team: `fields = { id = "system", squad = "team", owning_team = "team", primary = "holders" }`. `check-config.py --strict` passes; `load-source.py knowledge.ownership` returns systems with `owning_team` and no `squad`, exit 0, so `knowledge-map` / `bus-factor.py` see no squad for any system. Expected: both `squad` and `owning_team` arrive as `ledger`. Test: `TestHB119.test_two_helm_names_for_one_source_field_both_arrive`.
- **Rule broken:** `docs/SOURCES.md:25` ("The loader renames `source_name` to `helm_name` in every record" — for each entry of the map); the loader docstring ("a renamed field arrives under Helm's name").
- **Kind:** functional — wrong data (a field lost silently).
- **Fix:** make `back` map each source field to a list of Helm names, and in `apply_fields` write the value under every one of them (keep HB-107's rule that a renamed field wins over a same-named original). Alternative: E1 refuses a map with two Helm names for one source field. Suggested: copy to both — the map is valid and says exactly what it means. Why it works: every entry of the map produces its Helm field.
- **Needs a ruling:** yes (ordinary) — copy to both vs refuse in E1 (the test asserts copy-to-both; if the fixer refuses in E1 instead, change the test to expect E1). **Owner decision:** no.
- **Greps run:** `two Helm names`, `fields map`, `apply_fields`, `rename`, `last one wins` over the known sources; `git log ... --grep` for `fields map`, `rename`. Hits: this lane's backlog leads (this bug, three times, unproven); HB-107 (a rename onto an existing field — another input). Not a duplicate.
- **Status:** fixed. **Ruling:** copy to both, not refuse in E1. Change C (`plans/todo-list-features.md:156-158`) defines the map as `{ helm_name = "source_name" }`: one entry per Helm field, and nothing there says a source field may feed only one. A map giving `squad` and `owning_team` the same `team` column says exactly what it means, so each entry now produces its Helm field. HB-107's rule stands: a renamed field still wins over a same-named original. `docs/SOURCES.md` now says two Helm names may share a source field.

### HB-120 · A folder link inside `mock-data/` to real data counts as test data, so E9 stays quiet

- **Anchor:** `scripts/check-config.py:453-460` (`is_test_path`: `os.path.abspath`, which doesn't follow links), used by `real_data_reasons` (`:463`) for E9.
- **What the code does:** it decides whether a source path is test data by comparing the path's text with `<repo>/mock-data` and `<repo>/tests`. A symlink or Windows junction under `mock-data/` that points at a folder outside the repo still has a `mock-data/...` path, so it counts as test data.
- **Failure scenario:** to try a skill on real exports without writing a config, someone links `mock-data/company` to `D:/company-workspace/exports` (a junction needs no admin right on Windows) and sets `"work.tickets" = { kind = "file", path = "mock-data/company/tickets.json" }`. `is_test_path` says `True`, E9 says nothing, and reports from real tickets go to `.untracked/` inside the repo. (Probe: the same config through check-config, with a junction made for the probe and removed, gave `0 error(s)`.) Expected: `False` — the file is outside the repo. Test: `TestHB120.test_a_link_inside_mock_data_to_real_data_is_not_test_data` (builds `<tmp>/helm/mock-data/company` → `<tmp>/company-workspace/exports`, calls `is_test_path(..., base=<tmp>/helm)`; skips if no link can be made).
- **Rule broken:** `check-config.py` docstring E9 ("any file/glob/docs path outside the repo's mock-data/ and tests/ folders"); `plans/todo-list-features.md:46-48` (principle 2: reports from real data are written outside this repo).
- **Kind:** functional — privacy (a real report can land in the repo).
- **Fix:** in `is_test_path`, compare resolved paths: `p = Path(resolve_path(path, base)).resolve()` and `root = (base / folder).resolve()`, then `p == root or root in p.parents` (with `os.path.normcase` on Windows). For a pattern, resolve the part before the first `*?[`, so `mock-data/company/*.json` follows the link too. Why it works: a path counts as test data only when the file it reaches really sits in the test folders.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `symlink`, `junction`, `is_test_path`, `real_data_reasons`, `E9` over the known sources; `git log ... --grep` for `symlink`, `junction`, `E9`. Hits: round 1's "junction loops" note (`tests/bughunt/REMEDIATION.md:175`, docs folders not hanging — another question) and this lane's backlog area-4 line (unproven). Not known.
- **Status:** fixed (with HB-121, HB-122). `is_test_path` now resolves links on both sides before comparing; for a pattern it checks the folder before the first wildcard and every file the pattern matches now, so a link anywhere under the pattern counts as where it points.

### HB-121 · A `context` file outside the repo doesn't make a config "real", so its reports may go into the repo

- **Anchor:** `scripts/check-config.py:463-483` (`real_data_reasons` looks at the file name and the `[sources]` table only).
- **What the code does:** E9 calls a config real when it is the local file, or one of its sources is a command / mcp / a path outside `mock-data/` and `tests/`. The config's `context` list — the files every skill reads first — is never looked at.
- **Failure scenario:** the example config with `context = ["D:/company/team-context.md"]` (a company-workspace file naming the real teams and people: "Payments: Rosa Real (lead)") and `output_dir = ".untracked/"`. `check-config.py` gives `0 error(s)`. Every report now starts from real team context and is written inside the repo. Expected: `ERROR [E9]`, exit 1. Test: `TestHB121.test_a_context_file_outside_the_repo_makes_the_config_real`.
- **Rule broken:** `CLAUDE.md:49` (rule 2: read every file in the `context` list — it is data the skills read); `plans/todo-list-features.md:46-48` (real data never enters this repo; reports from real data go outside it); `helm.config.example.toml:27` (context = "team names, terms, rules").
- **Kind:** functional — privacy (a real report can land in the repo).
- **Fix:** in `real_data_reasons`, add a reason for each `context` path that isn't a test path (`not is_test_path(p)`): `f"context file {p} is outside mock-data/ and tests/"`. Update the E9 line of the docstring. Why it works: anything a skill reads from outside the test folders makes the config real.
- **Needs a ruling:** yes (ordinary) — whether `context` counts (suggested: yes, by rule 2), and whether `private` paths do too (suggested: no; they are a guard list, not read by themselves). **Owner decision:** no (E9's definition lives in the script; no change to the schema or the resolution rule).
- **Greps run:** `context`, `real data`, `real_data_reasons`, `E9`, `private paths` over the known sources; `git log ... --grep` for `context`, `E9`, `real config`. Hits: CHANGELOG lines listing `context` as a config field; nothing on E9 and context. Not known.
- **Status:** fixed (with HB-120, HB-122). **Ruling:** as suggested — a `context` file outside `mock-data/` and `tests/` is a reason the config is real (CLAUDE.md rule 2: every skill reads it), using the same line as data paths; `private` paths don't count (a guard list, never read by themselves).

### HB-122 · A config that reads real data, saved inside the repo under another name and not git-ignored, passes check-config

- **Anchor:** `scripts/check-config.py:722-730` (`check_local_ignored`, E7: only `helm.config.local.toml` is checked); nothing checks where `self.config_path` itself is.
- **What the code does:** E7 makes sure `helm.config.local.toml` is git-ignored and untracked. A config at any other path is never checked, even when E9's `real_data_reasons` already knows it reads real data.
- **Failure scenario:** `HELM_CONFIG=company.config.toml`, a file at the repo root (not in `.gitignore`), with `"work.tickets" = { kind = "command", run = "work-jira tickets --json", ... }` and `output_dir` outside the repo. check-config reports no error; `git add .` commits the real config — its CLI names, paths into the company workspace and notes. Expected: an error for the in-repo copy, saying to move it out or use `helm.config.local.toml`. The same config outside the repo gives no error (the test's control). Test: `TestHB122.test_a_real_config_inside_the_repo_that_git_does_not_ignore_fails` (the checker is handed the parsed text for a path inside the repo that is never created).
- **Rule broken:** `plans/todo-list-features.md:46-47` ("Real sources come only through the git-ignored local config"); `CLAUDE.md:130` ("Never commit ... a local config"); the runbook's significance list ("a real config ... able to land in the repo (E6, E7, E9)").
- **Kind:** functional — privacy.
- **Fix:** in E7 (or a new code, documented in the docstring): when `real_data_reasons(self.config, self.config_path)` is non-empty and `inside_repo(self.config_path)`, fail unless `git_ignored(self.config_path)` is True and `git_tracked(...)` is not True — "config X reads real data but is inside the repo and not git-ignored; move it outside the repo or use helm.config.local.toml". Why it works: the only real config that may sit in the repo is one git will never pick up.
- **Needs a ruling:** yes (ordinary) — E7 or a new code; suggested E7 (it is the "config must not be committed" check). **Owner decision:** no.
- **Greps run:** `E7`, `git-ignored`, `not ignored`, `real config`, `check_local_ignored`, `config_path` over the known sources; `git log ... --grep` for `E7`, `real config`, `ignored`. Hit: HB-001 (the local config tracked although ignored — same check, another file). Not a duplicate.
- **Status:** fixed (with HB-120, HB-121). **Ruling:** not an owner decision. Round 1 left the scope open (`D:/helm/.untracked/bug-loop/backlog.md`, "probably an owner decision on scope"), but plan principle 2 (`plans/todo-list-features.md:46-48`: "Real sources come only through the git-ignored local config") and change A (real reports never in the repo) settle it, and no rule says otherwise. Code E7, as suggested (it is the "config must not be committed" check): the config in force, inside the repo, not `helm.config.local.toml`, that reads real data by E9's definition, fails when git doesn't ignore it or tracks it. Second ruling: a config inside `tests/` or `mock-data/` is a test fixture and is skipped — the same line E9 draws for data paths — because `tests/configs/command-confirm.toml`, `real-outdir-command.toml` and `real-outdir-path.toml` model real configs on purpose and are committed. Like the local-config half of E7, git being unable to answer gives no error (W5 covers git missing).

### HB-123 · check-fixtures' "no other fixture carries `performance`" reads only JSON, so a Markdown fixture with it passes

- **Anchor:** `scripts/check-fixtures.py:1010` (`check_drop_fields`: `c.data.rglob("*.json")`).
- **What the code does:** it walks every JSON fixture except `career/engineers.json` and fails if any carries a `performance` key. Markdown fixtures — whose frontmatter and header lines are fields (`leads/*.md`, `transcripts/*.md`) — are never read.
- **Failure scenario:** on a copy of `mock-data/`, add `performance: on a plan` to the frontmatter of `leads/priya-raman.md` (a `leads.profiles` record skills read). `check-fixtures.py --data <copy>` prints `1375 passed, 0 failed`, exit 0. Expected: exit 1 naming `performance`. Test: `TestHB123.test_a_performance_field_in_a_markdown_fixture_fails`.
- **Rule broken:** `mock-data/README.md:70` ("`check-fixtures.py` fails if any other fixture carries a `performance` field"); `plans/todo-list-features.md:297` ("no fixture ... contains a `drop_fields` field").
- **Kind:** functional — false pass.
- **Fix:** in `check_drop_fields`, also read every `*.md` fixture: a line in its header block (between the first two `---` lines) whose key is `performance` (`^performance\s*:`) fails. Why it works: the check then covers every fixture file kind the loader can serve.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `performance field`, `check_drop_fields`, `rglob`, `.md fixture`, `drop field` over the known sources; `git log ... --grep` for `performance`, `drop field`. Hits: HB-109 (the loader's Drop line), round-1 `rglob` (check-config docs folders). Not known.
- **Status:** fixed (with HB-124). `check_drop_fields` also reads every Markdown fixture (not `README.md`): a `performance:` line in its header block (between the first two `---` lines) fails. `mock-data/README.md`'s Drop-field note says so.

### HB-124 · `mock-data/README.md` states 30 person ids and 4 releases; the fixtures hold 31 and 5

- **Anchor:** `mock-data/README.md:145` ("30 person ids") and `:87` ("5 team checklists ... and 4 releases").
- **What the code does:** the data dictionary is the reference test and skill authors use for expected numbers. `people/names.json` has 31 ids (`jo-reyes` was added for the ownership-claims roster-drift plant); `release/checklists.json` has 5 releases (`checkout-2026.09.22`, the planted freeze release, is the fifth). Neither count is checked anywhere.
- **Failure scenario:** a test or skill check written from the README asserts 30 people or 4 releases and fails on correct data, or a reviewer "fixes" a fixture to match the README and removes a plant. Expected: the README numbers equal the fixtures. Test: `TestHB124.test_readme_counts_match_the_fixtures` (two subtests).
- **Rule broken:** the runbook's significance list ("a fixture total that disagrees with ... another fixture"); `mock-data/README.md` is the data dictionary (`CLAUDE.md`, Data section).
- **Kind:** functional — wrong numbers (in the dictionary).
- **Fix:** change `30 person ids` to `31 person ids` and `4 releases` to `5 releases`. Both extra records are documented plants (the README's own "Planted for tests" table names `jo-reyes` and `checkout-2026.09.22`), so the fixtures are right and the README is stale. Why it works: the dictionary then matches the data it describes.
- **Needs a ruling:** no. **Owner decision:** no.
- **Greps run:** `30 person`, `4 releases`, `people.names`, `jo-reyes`, `releases` over the known sources and the other lanes' remediation docs; `git log ... --grep` for `README`, `releases`. Hit: lane C mentions `jo-reyes` as the planted drift (not the count). Not known.
- **Status:** fixed (with HB-123). The README now says 31 person ids and 5 releases: `jo-reyes` and `checkout-2026.09.22` were added on purpose during the build (both are plants), so the fixtures are right. check-fixtures has no check that reads the README's text, but it does pin README counts as constants ("two transcripts"), so it now pins these two the same way (`31 person ids`, `5 releases`); the ungated HB-124 test ties the README text to the fixtures.

### Areas swept, nothing found

- **drift-check As-of handling:** already swept in batch 2 (every report uses `YYYY-MM-DD`); not re-swept.
- **E9 path text:** `..` that leaves `mock-data/` (`mock-data/../../company/x.json`, `tests/../../x`), absolute paths into this repo's `mock-data/`, a glob that climbs out, case on Windows, `~` and env-var paths — all classed right (`abspath` normalises `..`; `normcase` handles case).
- **E9 command kinds:** only `python`/`python3 scripts/<x>.py` is exempt; anything else (`Python scripts/...`, a backslash path, `py ...`) counts as real — fails closed.
- **E1 `fields`:** a non-string value, an empty name, renames onto or away from a dropped field, a rename chain (`{a = "b", b = "c"}`) and a swap (`{a = "b", b = "a"}`) — refused or renamed right.
- **E8 parsing:** a heading with text after the key (not a key heading, so E3/E4 fail), `Tier:` in another case, trailing text, a second `Tier:` line (first wins, as documented).
- **New fixtures, cross-file:** `commitments.todo` ↔ `plan.onboarding` links both ways; escalation, review-action, finding and module teams against tickets and repos; release fix versions; LED-125 the only assignee outside its team; the P1 breach, no-channel, customer and count plants; every "Planted for tests" number for todo, calendar (34 / 22 events, 4.5 / 6.5 focus hours, organizers), credentials, people.dates, people.leave (freeze days 10 / 7 / 6 / 2), one-on-ones and onboarding — all match. Every `Fields skills rely on` name in `docs/SOURCES.md` appears in its JSON fixture (the only gap is the optional `work.tickets` `parent`).
- **Leads, not filed (no failing test, or not reachable today):** E9 exempts any `python scripts/<x>.py` command, so `python scripts/load-source.py <key> --config <real config>` or `python scripts/leak-check.py && <real cli>` counts as test data; `check_commitments_todo`'s planted checks are looser than the README's counts (`>= 25` items vs 30, "some quick" vs 8); `check_transcripts` never checks that a body line's speaker is a person id.
