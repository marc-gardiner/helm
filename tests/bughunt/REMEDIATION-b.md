# Bug-hunt remediation — bug loop round 2, lane B

The instruction sheet for lane B's fix sessions (branch `fix/bug-loop-b`, ids HB-200 to
HB-299). Lane B covers the scripts and skills of incident-review, flow-audit, retro,
capacity-plan, hiring-kit, growth-plan, knowledge-map, tech-debt, operating-rhythm,
ops-calendar, one-on-one-kit, meeting-digest and leads-note. Each bug below has a failing
repro in `tests/bughunt/test_hb_b_*.py`. The tests check for the **correct** behaviour, so
they fail until the bug is fixed. They are skipped unless `HELM_BUGHUNT=1` is set, so
`python tests/run-tests.py` stays green. To fix one: run its test with the gate on and watch
it fail, make the fix, watch it pass, then remove the `@bughunt` line (keep its `# HB-2xx:`
comment) so it becomes a permanent regression test.

```
HELM_BUGHUNT=1 python -m unittest discover -s tests/bughunt -p "test_hb_b_*.py" -v
python -m unittest discover -s tests/bughunt -p "test_hb_b_*.py"     # gate off: all skipped
```

---

## Batch 1 — the private-data scripts (`agenda-items`, `transcript-digest`, `leads-note-inputs`) and `escalation-stats`

Test files: `tests/bughunt/test_hb_b_private_data.py` (HB-200 to HB-204) and
`tests/bughunt/test_hb_b_escalations.py` (HB-205 to HB-209). Every test builds its config
from `helm.config.example.toml` in a temporary folder, with one source or one line changed;
HB-209 copies the repo's tracked files to a temporary folder. Nothing is written in the repo.

Line numbers are for commit `20b93d8`.

Known sources checked for every bug: `CHANGELOG.md`, `ROADMAP.md`, `tests/RESULTS.md`,
`tests/bughunt/REMEDIATION.md` (HB-001..020 and its leads), `D:/helm/.untracked/bug-loop/backlog.md`,
the warning `check-fixtures.py` prints (Kai's watch-list entry only), all three lanes'
`ledger.md` and `backlog.md`, and `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep`.
The PR #9 description was not readable offline (`gh` is off limits in this loop); nothing in
the other sources suggests it lists any of these.

### Fix groups and order

| Order | Group | Bugs | Model | Why this order |
|---|---|---|---|---|
| 1 | Reading input safely | HB-200, HB-202, HB-206 | sonnet | Valid input that crashes with a traceback; small type and `try` changes |
| 2 | Picking and counting | HB-201, HB-204 | sonnet | One line each in `pick()` and `for_person()` |
| 3 | On-call names | HB-207, HB-208 | sonnet | Both in `cover_rows()`/`compute()` of `escalation-stats.py`; fix together |
| 4 | Non-JSON sources | HB-203 | opus | Same pattern in three scripts; needs care so a real `docs` source says "read it yourself" instead of a false zero |
| 5 | Pickup rule | HB-205 | opus | A small ruling on what pickup means with no first response |
| 6 | Test isolation | HB-209 | sonnet | Tests only; do last so the fixes above are covered by a clean suite |

---

### HB-200 · A `today` written as a TOML date (`today = 2026-09-01`) crashes agenda-items, escalation-stats and flow-stats

- **Anchor:** `scripts/agenda-items.py:114-115`, `scripts/escalation-stats.py:83-85`, `scripts/flow-stats.py:80-82` — each does `dt.date.fromisoformat(t)` on the config's `today`.
- **Failure scenario:** TOML has a real date type. Written without quotes, `today = 2026-09-01` loads as a Python `datetime.date`, not a string. `check-config.py` accepts that on purpose (`check-config.py:426-429`: `if isinstance(t, dt.date): pass`), so the config is valid. But these three scripts pass the date object to `fromisoformat`, which only takes a string: `TypeError: fromisoformat: argument must be str`, a traceback and exit 1. `agenda-items --meeting`, every `escalation-stats` run and every `flow-stats` run fail, so incident-review, flow-audit and one-on-one-kit meeting prep can't produce a single figure. Other scripts already handle it (`fact_tool.today`, `ops-dates.day`). Expected: the date is used as it is. Test: `TestHB200.test_toml_date_today_is_read_not_a_traceback`.
- **Rule broken:** `CLAUDE.md:60` ("Today" is the config's `today`); `docs/SOURCES.md:16`; the config is valid by `check-config.py`'s own E1 rule.
- **Kind:** non-functional (crash on valid input).
- **Fix:** in each of the three places, accept a date: `t if isinstance(t, dt.date) else dt.date.fromisoformat(str(t))` (a `datetime` is a `date` too; take `.date()` if it is one, so a TOML datetime also works). Why it works: the value is already the date the config meant; only strings need parsing.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `fromisoformat`, `argument must be str`, `today_of`, `TOML date`, `unquoted`, `today`. Hits: round-1 backlog lead "a TOML *datetime* passes E1" (check-config accepting a datetime; a different bug in a different file) and HB-017's unrelated "today's fixture files". Not a duplicate. Lane C has the same case in its own shared helper as HB-305 (`script_kit.today` silently uses the real date); this bug is lane B's three scripts only.

### HB-201 · `--transcript <full stem>` fails when another transcript's file name starts with that stem

- **Anchor:** `scripts/transcript-digest.py:102-107` (`pick`: `p.name == name or p.stem == name or p.name.startswith(name)`).
- **Failure scenario:** the transcripts folder holds `2026-08-31-product-eng-sync.md` and `2026-08-31-product-eng-sync-notes.md` (the plan's `notes_path` is a per-meeting notes file; or a second sync that day saved as `...-sync-2.md`). Every Figures Check in a digest is `--transcript 2026-08-31-product-eng-sync --fact ...` (`templates/meeting-digest.md`, the meeting-digest SKILL phase 6). The exact stem matches the first file and the prefix rule matches the second, so the script says `matches 2 transcripts` and exits 1; `claims-check.py` then marks every figure in the digest as an error. Expected: an exact name or stem match wins; the prefix rule is only for a partial name such as a date. Test: `TestHB201.test_full_stem_picks_its_own_transcript`.
- **Rule broken:** the script's own contract (`transcript-digest.py:17`, `--transcript` picks a file by its name, stem or the start of it) and the template's Check command.
- **Kind:** functional (false fail on valid input).
- **Fix:** in `pick`, first look for `p.name == name or p.stem == name`; if exactly one, return it. Only when there is none, fall back to `p.name.startswith(name)` with the existing "matches N" error. Why it works: a full stem is unique in a folder, so it can never be ambiguous.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `matches 2`, `--transcript`, `startswith`, `pick(`, `ambiguous`, `transcript-digest`. Only hit: the CHANGELOG line that adds the script. Not a duplicate.

### HB-202 · A transcript that isn't UTF-8 (cp1252, UTF-16) crashes transcript-digest with a traceback

- **Anchor:** `scripts/transcript-digest.py:69` (`read_text(encoding="utf-8-sig")`), called from `pick` (`:108`), `--list` (`:209`) and `digest`; `main` catches only `SourceError` and `OSError` (`:213`), and `UnicodeDecodeError` is neither.
- **Failure scenario:** one transcript in the folder was saved as cp1252 (PowerShell 5.1's `Set-Content`, as HB-006 noted for configs) or exported as UTF-16 by a meeting tool. `--list` and the default run (no `--transcript`, which parses every file to find the latest) die with `UnicodeDecodeError` and a traceback, so one bad file stops the digest of every other meeting; asking for that file by name crashes too. Expected: a one-line message naming the file (and, for `--list` and the default pick, the other transcripts still work). Test: `TestHB202.test_transcript_that_is_not_utf8_gives_a_message_not_a_traceback`.
- **Rule broken:** `plans/riva-todo-features.md` Formats rule 4 ("Files are read as UTF-8 with an optional byte-order mark") — a file outside that rule must be reported, not crash; runbook non-functional class "traceback instead of a message".
- **Kind:** non-functional (resilience, operability).
- **Fix:** in `parse`, catch `UnicodeDecodeError` and raise `ls.SourceError(f"{cc.shown(path)} is not UTF-8 text: {e.reason}")`. In `pick` (no name) and `--list`, skip a file that raises it and print `skipped <file>: not UTF-8 text` to stderr, so the others still work. Why it works: the error becomes the script's normal `transcript-digest: ...` message with exit 1, and one bad file no longer hides the rest.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `UnicodeDecodeError`, `non-UTF-8`, `cp1252`, `UTF-16`, `parse(path`. Hits: HB-006 and HB-009 (both `check-config.py` only, fixed). Not a duplicate.

### HB-203 · A `docs` (non-JSON) source is read as an empty one: "no 1:1 file", 0 topics, 0 decisions, 0 disagreements

- **Anchor:** `scripts/agenda-items.py:54` (a non-JSON listing becomes `{"": data}`, so no `person_id` is found) and `:66` (`data.get("items")` on the listing), `scripts/transcript-digest.py:140` (`todo.get("items")`), `scripts/leads-note-inputs.py:77` (`.get("decisions")`, data from `ops-dates.load`, `ops-dates.py:73-79`).
- **Failure scenario:** for a `docs` source, or any file/glob that isn't all JSON, `load-source.py` returns a listing — `{"files": [paths], "fields": ..., "drop_fields": ..., "note": "not JSON: read these files yourself"}` (`load-source.py:172-174`). The plan says the real 1:1s and the TODO list are local Markdown files (`plans/riva-todo-features.md:90-91`), so a real config will often use `docs` for them. The three scripts treat the listing as data with no records, and say so as fact: `agenda-items --person vp-morgan` prints `no 1:1 file for vp-morgan` and `agenda.vp-morgan.open-topics = 0` (the file has 5); `--meeting "Platform sync"` gives 0 items (there are 2); `transcript-digest` gives 0 disagreements (the planted T-004 one is missed); `leads-note-inputs` gives 0 decisions (DEC-004 is missed). Each zero is exit 0, so `claims-check.py` confirms a report that says "nothing open", and the agenda or note goes out empty. Expected: the script says the key isn't JSON (read it yourself / no figure) and never prints the zero. The test uses the JSON fixtures behind a `docs` entry, which `check-config.py` accepts. Test: `TestHB203.test_non_json_source_is_not_read_as_empty`.
- **Rule broken:** `CLAUDE.md:52-53` (a `docs` source is read by the skill) and `:56-58` (a gap is reported and skipped, never filled); `plans/riva-todo-features.md` "What every feature must respect" 5 ("Numbers come from scripts" — a number the script can't compute must not be printed as 0); `scripts/agenda-items.py:18-19`.
- **Kind:** functional (wrong numbers, false all-clear).
- **Fix:** add one small helper (in each script, or once in `fact_tool.py` if lane C agrees — it isn't lane B's file, so a local helper is the safe default): `not_json(data)` is true when `data.get("note", "").startswith("not JSON")`, or `data` is an `mcp` or `stdout` placeholder instead of records (lane C's HB-301 fixes the same class in `fact_tool.py` and its scripts; use the same test of the placeholder so both lanes agree). Where a script loads a key, treat `not_json` like `none` but with its own reason: add `f"{key} is not JSON ({kind}): read it yourself"` to `no_data`, and leave out every fact that depends on it (so `--fact` exits 1, as it does for `none`). In `agenda-items`, don't print `no 1:1 file` in that case. Why it works: the loader already marks the listing; the scripts just have to look at the mark instead of reading it as empty.
- **Needs a ruling:** yes (ordinary) — the message wording, and whether `leads-note-inputs` exits 1 or reports per key; leaving the facts out matches how each script already treats `none`. **Needs an owner decision:** no.
- **Greps run:** `not JSON`, `docs source`, `kind = "docs"`, `one_on_ones`, `no 1:1 file`, `open_todo`, `placeholder`. Hits: HB-019's unrelated mention of 1:1 cadences, and lane C's **HB-301** (same class: the placeholder read as an empty list) — but HB-301's anchors are lane C's files (`fact_tool.py`, `risk-signals`, `security-findings`, `ramp-tracker`, `manager-insights`, `script_kit`); none of the three scripts here uses them. Not a duplicate: same class, different code, and its fix doesn't reach these scripts.

### HB-204 · agenda-items counts a topic that has no source, although it must not go on the agenda

- **Anchor:** `scripts/agenda-items.py:93-95` (the counts use every topic) vs `:98` (`unsourced` lists the same topics as not allowed).
- **Failure scenario:** one open topic in `vp-morgan`'s 1:1 file has no `source` (a hand-added line). The script lists it under `unsourced` — "must not go on an agenda" (`agenda-items.py:18-19`) and the SKILL says "A topic with no source is left off" — but still counts it: `agenda.vp-morgan.open-topics = 5` and `topics = 8`, while the agenda has 4 open topics and 7 in all. The report's Figures row says 5, and `claims-check.py` confirms the wrong number. Expected: 4 and 7. Test: `TestHB204.test_topic_with_no_source_is_not_counted`.
- **Rule broken:** `scripts/agenda-items.py:18-19`; `.claude/skills/one-on-one-kit/SKILL.md` Definition of done ("Every agenda topic cites its source line ... A topic with no source is left off"; "topic counts from the script"); plan E5 "Done when" (every topic cites a source line).
- **Kind:** functional (wrong numbers).
- **Fix:** count only topics with a source: build `counts` and `topics` total from `[t for t in topics if t["source"]]`. Keep the unsourced ones in `unsourced` so the skill can tell Marc about them. Why it works: the figure then counts exactly the lines the agenda may show.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `unsourced`, `no source`, `open-topics`. Only hit: lane A's backlog area line ("names spelled ... no source") — about leak-check, unrelated. Not a duplicate.

### HB-205 · A resolved escalation with no `first_response` gets a pickup time that keeps growing with `today`

- **Anchor:** `scripts/escalation-stats.py:118` (`pickup = hours(created, first if first else now)`).
- **Failure scenario:** an escalation was resolved an hour after it was opened, but nobody logged a first response (closed straight away as a duplicate, or fixed by the person who raised it). The script measures its pickup from `created` to **today**, not to when it was resolved: 279 h with `today` 2026-09-01, 999 h with 2026-10-01. It is flagged as a pickup breach of the 4-hour P2 SLA, and the median pickup and per-team figures move every day for a ticket that closed weeks ago, so `drift-check.py` sees a contradiction between two runs on the same data. Expected: a closed escalation's pickup doesn't depend on today, and one closed inside its SLA is not a breach. Test: `TestHB205.test_resolved_escalation_pickup_does_not_grow_with_today`.
- **Rule broken:** `docs/SOURCES.md:367` (`pickup_hours` = first response minus created — fixed once the escalation has an end); runbook non-functional class "clock dependence"; `mock-data/README.md:148` (only *open* escalations are measured to today).
- **Kind:** non-functional (clock dependence) and functional (false breach).
- **Fix:** when there is no `first_response`, measure pickup to `min(resolved, now)` — the resolution was the first response — or, if the ruling prefers, set pickup to `None` for a resolved escalation with no first response (left out of medians and breaches, listed as "no first response"). Either passes the test. Why it works: a closed escalation then has a fixed end, so its figure no longer moves with the date.
- **Needs a ruling:** yes (ordinary) — "resolved counts as picked up" vs "unknown". **Needs an owner decision:** no.
- **Greps run:** `first_response`, `pickup`, `resolved`, `escalation-stats`. Hits: the feature commit `7b57f70` that added the script, and unrelated `resolved` mentions (F1 keys "resolved or none", HB-014/HB-017 fixes). Not a duplicate.

### HB-206 · An escalation timestamp without a UTC offset crashes escalation-stats

- **Anchor:** `scripts/escalation-stats.py:66-67` (`utc()` returns a naive datetime when the string has no offset) and `:118-120` (it is subtracted from `now`, which has one); `main` doesn't catch it (`:509`).
- **Failure scenario:** an export writes `"created": "2026-08-28T13:00:00"` — valid ISO 8601, just without `Z`. For a resolved escalation with a first response nothing breaks, but for the open one (measured to today) Python raises `TypeError: can't subtract offset-naive and offset-aware datetimes`, a traceback, exit 1: no incident-review figure at all. Expected: a time with no offset is read as UTC (the README measures open escalations to `2026-09-01T00:00:00Z`), so the run gives 13 escalations and ESC-113's pickup of 1.0 h. Test: `TestHB206.test_timestamps_without_an_offset_are_read_not_a_traceback`.
- **Rule broken:** `plans/riva-todo-features.md` Formats rule 4 ("Dates are ISO 8601"); `mock-data/README.md:148`; runbook class "crash on valid input".
- **Kind:** non-functional (crash on valid input).
- **Fix:** in `utc()`, after parsing, `if d.tzinfo is None: d = d.replace(tzinfo=dt.timezone.utc)`. Why it works: every timestamp then carries an offset, so any two can be subtracted.
- **Needs a ruling:** no (UTC is what the README states). **Needs an owner decision:** no.
- **Greps run:** `naive`, `offset`, `timezone`, `utc(`. No hits. Not a duplicate.

### HB-207 · With `people.names` set to none, escalation-stats prints people's display names from the rota

- **Anchor:** `scripts/escalation-stats.py:284-287` (`as_id` falls back to the raw rota text) used at `:305` and `:313`.
- **Failure scenario:** `incidents.oncall-rota` names people by display name ("Lee Park", "Dana Whitfield"); `people.names` turns them into ids. When `people.names` is `none` (or a rota name isn't in it — a new hire, a nickname), `as_id` returns the name as it is, so the on-call table and the `--json` output carry "Lee Park", "Sam Okafor", "Dana Whitfield". The script promises "Person ids only, never display names" (`escalation-stats.py:24-25`) and the incident-review SKILL says "People appear as ids, never display names" (house rules). Expected: no display name from `people.names`' map anywhere in the output. Test: `TestHB207.test_rota_display_names_never_reach_the_output`.
- **Rule broken:** `scripts/escalation-stats.py:24-25`; `.claude/skills/incident-review/SKILL.md:199`; `plans/riva-todo-features.md` Formats rule 5 ("People appear as ids").
- **Kind:** functional (privacy — a person's name reaching a report).
- **Fix:** in `as_id`, return the id when the name is known, else a placeholder that carries no name, e.g. `"unmatched (not in people.names)"`; keep a count of unmatched names in the result's notes. Why it works: the only way a name can reach the output is the fallback, and the fallback no longer copies it.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `display name`, `Lee Park`, `as_id`, `cover_rows`, `people.names`. Hits: CHANGELOG lines adding `people.names` and the leak check. Not a duplicate.

### HB-208 · With `people.names` set to none, escalation-stats reports 0 on-call leave clashes instead of leaving the figure out

- **Anchor:** `scripts/escalation-stats.py:404-416` (`oncall.leave-clashes` and `oncall.leave-clash-weeks` are set even when `people.names` is `None`; only a note is added at `:415-416`).
- **Failure scenario:** the rota names people by display name and `people.leave` by id, so without `people.names` no clash can be matched. The script knows (it adds "rota names could not be matched to leave ids") but still publishes `oncall.leave-clashes = 0` and `oncall.leave-clash-weeks = none`. The planted clash — Lee Park, Platform primary for the week of 2026-09-08, on leave 2026-09-09 to 2026-09-11 — disappears, and a report's "0 weeks with the person on call on leave" passes `claims-check.py`. Expected, by the script's own rule (`:23-24`: "the figures that need it are left out (their --fact exits 1)"): `--fact oncall.leave-clashes` exits 1 and names `people.names`. Test: `TestHB208.test_leave_clashes_are_left_out_when_names_cannot_be_matched`.
- **Rule broken:** `scripts/escalation-stats.py:23-24`; `CLAUDE.md:56-58` (rule 4: skip what depends on a `none` key).
- **Kind:** functional (false all-clear on on-call cover).
- **Fix:** when `data["people.names"] is None`, don't set `oncall.leave-clashes`, `oncall.leave-clash-weeks` or `oncall.short-pool-weeks` (pool availability also needs the names), and keep the note; `--fact` then exits 1 with the existing "no data for people.names" reason. Do it with HB-207 (same function). Why it works: a figure the script can't compute is absent, not zero.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `leave-clash`, `people.names`, `cover_rows`, `Lee Park`. No hits beyond the CHANGELOG feature lines. Not a duplicate.

### HB-209 · Running the world-model skill on the example config makes three feature tests fail

- **Anchor:** `tests/features/test_e2_incident_review.py:132-133`, `tests/features/test_e7_knowledge_map.py:93-96`, `tests/features/test_e21_tech_debt.py:76-78` — each runs a script with the example config and asserts "no snapshot" / `ownership_basis == "claims"`; the scripts (`escalation-stats.py:206-219`, `bus-factor.py`, `paydown-check.py`) read the latest `world-model*.json` in the config's `output_dir`, which for the example config is the repo's git-ignored `.untracked/`.
- **Failure scenario:** a developer runs the world-model skill on the mock data — `python scripts/world-model.py --write`, its documented step — which writes `.untracked/world-model-2026-09-01.json`. From then on `python tests/run-tests.py` fails: the three tests now see a snapshot (`'snapshot' != 'claims'`), although nothing in the code or the fixtures changed. The suite's result depends on what earlier skill runs left in a git-ignored folder. Expected: the three tests pass with a snapshot present. The test copies the tracked files to a temporary folder, runs `world-model.py --write` there, and runs the three tests in the copy. Test: `TestHB209.test_feature_tests_pass_after_world_model_writes_its_snapshot`.
- **Rule broken:** `tests/README.md:7` ("Mechanical tests — run any time") and the loop runbook's commit-boundary run (`N/N passed`); a test must not depend on state outside the repo's tracked files.
- **Kind:** functional (false fail in the test suite).
- **Fix:** in those three tests, run the script with a temporary config whose `output_dir` is an empty temporary folder (`write_config(t, output_dir=Path(t).as_posix())`, as `test_routing_reads_a_snapshot_when_one_is_in_output_dir` already does for its second half). Check the other feature tests that call scripts reading `output_dir` with the example config (`drift-check.py` without `--dir`, `flow-stats.py`'s baseline compare, `repo-standards.py`'s "changes since last run") and pin them the same way; in this hunt only these three failed after writing a snapshot, a flow baseline and a repo-standards file. Why it works: each test then decides what is in the output folder.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `world-model-`, `snapshot`, `output_dir`, `environment`. Hits: CHANGELOG feature lines (check-snapshot, world-model), lane A's and lane C's backlog area lines naming the snapshot (about check-snapshot and world-model, not these tests), HB-015's "uses the active config" (run-tests' skills-bad case, a different test). Not a duplicate.

### HB-210 · `team_data.load` reads an `mcp` source or a command's non-JSON output as data, so bus-factor says 0

Found by the batch-1 fixer from lane C's lead ("Leads from other lanes"), filed with its own repro because it is the same fix as HB-203.

- **Anchor:** `scripts/team_data.py:43-50` (`load` returns `None` only for `none` and for a `docs` listing).
- **Failure scenario:** `knowledge.ownership = { kind = "mcp", server = "x", notes = "y" }` (a valid config). `load-source.py` returns `{"mcp": "x", "notes": ..., "fields": ..., "drop_fields": ..., "note": "read operations only"}`, and a `command` whose output isn't JSON returns `{"stdout": ...}`. `team_data.load` hands either back as data, so `bus-factor.py` finds no `systems` and prints `knowledge.hard-bf1 = 0`, exit 0, with no "no data" note — a false "no system at risk". The same key as `docs` already gives "no data for knowledge.ownership" and `--fact` exit 1. capacity-hours, paydown-check and goal-check read through the same helper. Expected: the same as `docs`. Test: `TestHB210` in `tests/bughunt/test_hb_b_team_data.py`.
- **Rule broken:** `CLAUDE.md` Data rule 4 (a gap is reported and skipped, never filled); `scripts/team_data.py`'s own docstring ("None when it is `none`, missing, or not JSON").
- **Kind:** functional (false all-clear).
- **Fix:** `team_data.is_placeholder(data)` — the same test as lane C's `fact_tool.is_placeholder` (has `drop_fields` and a list of `files`, a `stdout` or an `mcp`) — and `load` returns `None` for it.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `team_data`, `placeholder`, `"mcp"`, `stdout` over the known sources; `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep=team_data --grep=placeholder`. Only lane C's lead and HB-004 (an `mcp` source's write words, unrelated). Not a duplicate.

---

### Batch 1 — areas swept, nothing found

- **`leads-note-inputs.py` privacy.** It reads only internal keys, owner ids become roles, and `tier` is the strictest of the keys read. On the fixtures, no person id (hyphenated or not) is in the decisions, asks or Coming-up items. Names in free text (a one-off calendar meeting titled with a person) are left to the share step by design (`leads-note-inputs.py:21-23`), and the share step catches hyphenated ids and full names. The sample draft passes `share-check --share leads`, `claims-check` and `drift-check`.
- **`agenda-items.py` privacy.** `log`, `performance_notes` and `framework_notes` are removed before anything else (also after a `fields` rename); none appears in `--json` for any person. Done items are left out. Every `--fact` id in the four sample reports is printed and matches.
- **`transcript-digest.py` rules.** Decisions, actions, owners and `by` dates on both fixture transcripts match the README plants; the disagreement dedupe (body line and header fact on the same line) counts T-004 once; `--line` and every sample fact id work; the script writes nothing.
- **`escalation-stats.py` numbers.** Pickup, update gap, channel and trigger results match the README plants (ESC-107, ESC-105, ESC-110; review actions 4/3/3/3; AL-07, AL-06); the `customer` field never reaches the output; an unreadable source becomes "no data" instead of a crash.
- **Tiers and contracts.** All three area-1 skills declare every key their scripts read; their templates and sample reports use only fact ids the scripts print.

---

### Batch 1 — fix log

Duplicate check re-run for each bug before fixing (the greps above, plus all three lanes' ledgers and `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep`); none had become a duplicate.

- **HB-200 — fixed `ba85be7`.** `today_of` (escalation-stats, flow-stats) and agenda-items' inline parse take a `date` as it is, a `datetime`'s day, and parse only strings — the same rule as lane C's `script_kit.today` (HB-305).
- **HB-202 — fixed `ba85be7`.** `parse` turns `UnicodeDecodeError` into `SourceError("<file> is not UTF-8 text (...)")`. `--list` and the default pick go through `readable()`, which names a bad file on stderr (`skipped ...`) and carries on with the others; asking for that file by name exits 1 with the message.
- **HB-206 — fixed `ba85be7`.** `utc()` gives a timestamp with no offset `tzinfo=UTC` (the README measures to `...Z`).
- **HB-201 — fixed `faea79d`.** `pick` tries an exact name or stem first; the prefix rule is the fallback.
- **HB-204 — fixed `faea79d`.** The person counts and the meeting count use sourced topics only; `unsourced` still lists the rest.
- **HB-207 — fixed `d2e49c3`.** `as_id` returns `"unmatched (not in people.names)"` for a name it doesn't know; an unmatched slot is never checked against leave, and a note gives the number of unmatched slots.
- **HB-208 — fixed `d2e49c3`.** With `people.names` `none`, `oncall.leave-clashes`, `oncall.leave-clash-weeks` and `oncall.short-pool-weeks` are left out (`--fact` exits 1 naming `people.names`), and the on-call table's clash column says "can't check" instead of "none".
- **HB-203 — ruling (ordinary).** One test of the loader's stand-ins, `is_placeholder(data)`, copied from lane C's `fact_tool.is_placeholder` (has `drop_fields` and either a list of `files`, a `stdout` or an `mcp`), so both lanes agree on what "not JSON" is. A placeholder is treated exactly like `none`: the key is listed as "no data for <key>" (the CLAUDE.md wording, the same as lane C) and every figure that needs it is left out, so `--fact` exits 1. Per figure, not per script: `leads-note-inputs` keeps the figures whose keys it could read (`leads.decisions-since` needs `decisions`; the `leads.asks` figures need all five ask keys, since a count missing one of them would be a partial count shown as the total). The same applies to `none`, which also printed these zeros. Covered: agenda-items (both 1:1s and TODO; `--list` now says "no data for people.one-on-ones"; "no 1:1 file" only when the 1:1s were read), transcript-digest (`commitments.todo`; `meetings.transcripts` is a listing by design and is untouched), `ops-dates.load` (shared with leads-note-inputs), and escalation-stats' `load_all` (same class in an area-1 script: a `docs` `incidents.escalations` gave `escalations.count = 0`; added to the HB-203 test).
- **HB-210 — filed by the fixer** (lane C's lead; section above). Same fix in `team_data.load`.
- **HB-205 — ruling (ordinary): "resolved counts as picked up".** `policies.incident` defines pickup as "first human response on the escalation ticket"; resolving the ticket is a human response on it, and the earliest one when none was logged. So with no `first_response`, pickup runs to `resolved`, and to today 00:00Z only while the escalation is open (still waiting for anyone — `mock-data/README.md` measures only open ones to now). Chosen over "unknown" because it keeps the escalation in the medians and the breach count with a fixed figure, and an escalation left unanswered and closed late is still a breach. `docs/SOURCES.md` (`pickup_hours`), the incident-review SKILL's rule table and the script's docstring say so. Fixtures unchanged (every fixture escalation has a first response).
- **HB-209 — fixed in the tests only.** `helm_test_support.clean_config()` writes the example config once per run with `output_dir` set to an empty temporary folder (removed at exit). The e2 "no snapshot" half runs escalation-stats with it; e7's `bus_factor()` and e21's `check()` use it unless the test passes its own `--config`. Checked beyond the repro: in a copy of the repo with `world-model --write` and `flow-stats --write-baseline` both run, every feature test passes except the five that need the copy to be a git repo (`test_plan_keys`, `test_change_a`'s git-ignore check), which fail the same way with nothing written. `world-model.py` is unchanged.
