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

---

## Batch 2 — `flow-stats`, `rhythm-stats`, `ops-dates`, `escalation-stats` against the policy, the world-model snapshot readers, `timeline-check`

Test files: `tests/bughunt/test_hb_b_flow_rhythm.py` (HB-211 to HB-214), `tests/bughunt/test_hb_b_ops_dates.py`
(HB-215), `tests/bughunt/test_hb_b_policy_snapshot.py` (HB-216 to HB-219) and `tests/bughunt/test_hb_b_timeline.py`
(HB-220). Every test builds its config from `helm.config.example.toml` in a temporary folder, with one source
changed or one fixture record changed, and `output_dir` set to an empty temporary folder. Nothing is written in
the repo.

Line numbers are for commit `3ea4894`.

Known sources checked for every bug: `CHANGELOG.md`, `ROADMAP.md`, `tests/RESULTS.md`,
`tests/bughunt/REMEDIATION.md`, this file, lane A's `REMEDIATION-a.md`, lane C's `REMEDIATION-c.md`,
`D:/helm/.untracked/bug-loop/backlog.md`, the one `check-fixtures.py` warning (Kai's watch-list entry), all
three lanes' `ledger.md` and `backlog.md`, and `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c --oneline
-i --grep=<kw>`. The PR #9 description was not readable offline (`gh` is off limits). Keywords per bug are
listed in each section. The two batch-1 leads this batch was asked to settle: the "non-JSON source" lead for
`flow-stats` and `rhythm-stats` is **proven** (HB-211, HB-213); the "no UTC offset" lead is **cleared** (see
"Areas swept" below).

### Fix groups and order

| Order | Group | Bugs | Model | Why this order |
|---|---|---|---|---|
| 1 | Non-JSON and `none` sources | HB-211, HB-213, HB-215 | sonnet | The HB-203 helper (`is_placeholder`) copied into two more scripts, and ops-dates' facts gated on what was read |
| 2 | Hours that can't be right | HB-216, HB-217 | sonnet | Two small changes in `escalation_rows()`; fix together |
| 3 | Reading the real snapshot | HB-218, HB-219 | opus | Both in the snapshot readers (`escalation-stats`, `team_data`); HB-218 needs care so the hand-made test snapshot still works |
| 4 | Baseline sprint | HB-212 | opus | Ordinary ruling on "latest sprint" |
| 5 | Script crash | HB-220 | sonnet | One `try` in `check_citation()` |
| 6 | Organizer count | HB-214 | opus | Owner decision: changes a figure `mock-data/README.md` states. Park unless Marc rules |

---

### HB-211 · flow-stats reads a `docs` / `mcp` / non-JSON source as an empty one: 0 outside-team tickets, 0% escalation share, no flagged board

- **Anchor:** `scripts/flow-stats.py:101` (`load_all` treats only `none` as no data); the empty readings follow at `:120-123` (`escalation_tickets` takes the stand-in for escalation data and finds no linked keys), `:126-133` (`team_of_people` finds no engineers), `:175-181` (`board_rows` finds no boards).
- **Failure scenario:** `career.engineers`, `work.boards` or `incidents.escalations` is a `docs` source (or a non-JSON file, an `mcp` server, a command that prints text). `load-source.py` returns its stand-in (`{"files": [...], "drop_fields": ..., "note": "not JSON: ..."}`); flow-stats takes it as data with no records and prints, with exit 0 and no "no data" line: `flow.outside-team = 0` (the planted LED-125 is gone), `flow.board-order-flagged = none` (Growth's `created` order is gone), and every `escalation-share-pct = 0` (Ledger S17 is 23 with the JSON, and 23 with `none`, because `none` falls back to the `escalation` label). `claims-check.py` then confirms "no ticket is worked outside its team" and "no board is mis-ordered". Expected: the same as `none` — "no data for <key>", the dependent facts left out (`--fact` exits 1), and the label fallback for escalations. Test: `TestHB211.test_non_json_sources_are_no_data_not_zero`.
- **Rule broken:** `CLAUDE.md` Data rule 4 (a gap is reported and skipped, never filled); `.claude/skills/flow-audit/SKILL.md:81-82`; plan "What every feature must respect" 5 (numbers come from scripts — a number the script can't compute must not be printed as 0). Same class as HB-203 / HB-210 (fixed in other scripts; the batch-1 fixer's lead named this script).
- **Kind:** functional (false all-clear).
- **Fix:** copy `is_placeholder(data)` from `escalation-stats.py:100-107` (the same test as lane C's `fact_tool.is_placeholder`) and in `load_all` treat a stand-in exactly like `none`: `out[key] = None` and `notes.append(f"no data for {key}")`. Nothing else changes: every later step already handles `None`. Why it works: the loader already marks the stand-in; the script just has to read the mark.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `flow-stats`, `outside-team`, `board-order`, `escalation share`, `is_placeholder`, `not JSON`. Hits: the batch-1 lead (this bug, unproven), HB-203/HB-210/HB-301 (same class, other scripts), lane C's lead "flow-stats prints 0" for a team with no done points (a different case, see Leads). Not a duplicate.

### HB-212 · The flow baseline takes a sprint that is still under way as the "latest sprint": commit/done 41% becomes 0%

- **Anchor:** `scripts/flow-stats.py:202-205` (`latest = mine[-1]`: the last sprint in `org.sprints` that has committed work, finished or not); `:152` (escalation share 0 when nothing is done yet).
- **Failure scenario:** a real `org` lists the current sprint — a Jira sprint list always does. With S19 (2026-08-31 to 2026-09-11) added and three Ledger tickets committed to it, a run on 2026-09-01 gives `flow.baseline.ledger.commit-done-pct = 0` and `escalation-share-pct = 0` (S18, finished on 2026-08-28, gives 41 and 19). `--write-baseline` saves the 0, and the next run's change table shows a 41-point commit/done swing for nothing that happened. The baseline's job is "later runs show change" (plan E3); a sprint one day old has no commit-vs-done figure yet. Expected: the baseline uses the latest sprint whose end is on or before today (41 and 19). Test: `TestHB212.test_baseline_uses_the_latest_finished_sprint`.
- **Rule broken:** plan E3 ("commit vs done per team per sprint"; "a metrics baseline ... so later runs show change"); `scripts/flow-stats.py:31-32` ("commit/done ratio and escalation share (latest sprint)") read with the plan; lane C ruled the same way for `manager-insights` (HB-303: only sprints finished before today).
- **Kind:** functional (wrong numbers in a saved baseline).
- **Fix:** in `baseline_metrics`, pick `latest` from the rows whose sprint ended on or before `today` (pass `today` and the sprint end dates in, or add `end` to each `commit_done` row). Keep the unfinished sprint in the per-sprint `commit_done` table, marked as under way, so the report can still show it. Why it works: the baseline then only ever holds finished sprints, so two runs compare like with like.
- **Needs a ruling:** yes (ordinary) — "latest finished sprint", and whether the per-sprint table marks or drops the unfinished one. **Needs an owner decision:** no (the fixtures have no unfinished sprint; no figure changes).
- **Greps run:** `latest sprint`, `unfinished`, `in progress sprint`, `commit-done`, `baseline`, `flow-stats`. Only hit on the same rule: lane C's HB-303 (manager-insights, a different file). Not a duplicate.

### HB-213 · rhythm-stats reads a `docs` calendar as an empty one (0 moves, 0 meetings booked, exit 0), and a `docs` org silently counts every squad lead as outside engineering

- **Anchor:** `scripts/rhythm-stats.py:191` (`if cal.get("none")` — only `none` is no data), `:200-201` (the same for `org` and `career.engineers`), `:206` (the `none` list).
- **Failure scenario:** `calendar.events` is a `docs` source (or an `mcp` calendar — the plan's real calendar is Outlook). The script prints "Calendar owner: None", an empty week table, and `rhythm.moves = 0`, `rhythm.organizers.engineering = 0`, `rhythm.organizers.outside = 0`, exit 0 — no "no data for calendar.events", although the SKILL says to write exactly that and skip phases 6 and 8. With `org` as `docs`, nothing says so: tomas-guerrero, priya-raman and kai-nakamura are counted outside engineering (`outside` 18 instead of 12) with no note, where a `none` org at least prints "no data for org (organizer groups use what is left)". Expected: a stand-in is treated like `none`. Tests: `TestHB213.test_non_json_calendar_is_no_data_not_zero`, `TestHB213.test_non_json_org_is_named_as_no_data`.
- **Rule broken:** `.claude/skills/operating-rhythm/SKILL.md:79` ("If `calendar.events` is `none`, write 'no data for calendar.events' and skip phases 6 and 8"); `CLAUDE.md` Data rule 4. Same class as HB-203.
- **Kind:** functional (false figures, a gap hidden).
- **Fix:** add `is_placeholder` (as HB-211) and use `cal.get("none") or is_placeholder(cal)` at `:191`, the same test for `org` and `eng` at `:200-201` and in the `none` list at `:206`. Why it works: the script's existing `none` paths already do the right thing.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `rhythm-stats`, `organizer`, `who books`, `is_placeholder`, `not JSON`. Hits: the batch-1 lead (this bug, unproven) and the feature commit `b7ac90e`. Not a duplicate.

### HB-214 · "Meetings booked" counts solo focus blocks and a declined event: 44 + 12 = 56 events, though there are 47 meetings

- **Anchor:** `scripts/rhythm-stats.py:235` (`by_org = Counter(e.get("organizer_id") for e in events)` — every event, not every meeting); the facts at `:243-246`.
- **Failure scenario:** on the fixture calendar the script says `rhythm.organizers.engineering = 44`, `rhythm.organizers.outside = 12`, while its own `rhythm.meetings` is 47 (29 + 18). The 9 extra are marc's 8 solo focus blocks and one event kai-nakamura booked that Marc declined. The sample report (`tests/baseline/operating-rhythm-marc.md:8`, `:55-56`, `:103-104`) labels them "Meetings booked in engineering | 44" and "12 of 56 meetings booked from outside engineering", in the same report whose table says 47 meetings. Engineering's share is overstated (44 of 56 = 79%; really 35 of 47 = 74%), and the gap grows with every focus block Marc adds to protect his time. Expected: engineering 35 (marc 29, tomas-guerrero 3, jomo-adeyemi 1, priya-raman 1, kai-nakamura 1), outside 12, summing to `rhythm.meetings`. Test: `TestHB214.test_meetings_booked_counts_meetings_only`.
- **Rule broken:** the script's own definitions (`scripts/rhythm-stats.py:16-17`: "A *meeting* has other attendees and was not declined. Solo events ... are the owner's own time"); plan E16 ("who books which meetings"); `.claude/skills/operating-rhythm/SKILL.md:41` and `:78` ("Solo blocks are Marc's own; a meeting is someone else's time too").
- **Kind:** functional (wrong numbers).
- **Fix:** count `by_org` over `[e for e in events if is_meeting(e)]`, and keep the per-organizer facts on the same base. Update the "Organizers" line of `mock-data/README.md:144` ("`marc` 37, leads 6") and the sample report's numbers.
- **Needs a ruling:** yes. **Needs an owner decision:** **yes** — `mock-data/README.md:144` states the planted result as "Engineering (`marc` 37, leads 6, `jomo-adeyemi` 1)", which is the count of events. Fixing the script changes a figure the data dictionary states (runbook: park). Options: (a) count meetings only and change the README and the sample (recommended: it is what every label says); (b) keep counting events and rename the facts and labels to "events booked".
- **Greps run:** `organizer`, `booked`, `who books`, `focus block`, `solo`, `is_meeting`, `declined`. Hits: the feature commit `b7ac90e`, lane C's ramp-tracker lead on a declined series (a different script). Not a duplicate.

### HB-215 · ops-dates still gives a key's count as 0 when the key has no data: "0 credentials expiring", "0 unassigned on-call weeks", "Nothing to celebrate"

- **Anchor:** `scripts/ops-dates.py:244-258` (every fact is set whatever `missing` holds); `:273-274` (the shout-out draft says "Nothing to celebrate" when it has no people dates at all).
- **Failure scenario:** `credentials.expiry = { kind = "none" }` (before the credential inventory exists): the script prints "no data for credentials.expiry", then `ops.credentials-in-window.90d = 0` with exit 0. The same for `incidents.oncall-rota` (`ops.unassigned-oncall-weeks.90d = 0`; the planted unassigned week of 2026-09-15 is gone), `people.dates` (`ops.anniversaries-in-window.90d = 0`, `ops.birthdays-in-window.90d = 0`, `ops.opted-out-skipped.90d = 0`) and `commitments.todo` (`ops.todo-due-in-window.90d = 0`), and for a `docs` credentials source. A report whose Figures row says "Credentials expiring in the window | 0" passes `claims-check.py`, so the missing CRED-02 token expiry can't be caught. `--shout-outs` with `people.dates` `none` prints a draft saying "Nothing to celebrate in the window.", exit 0, which Marc saves as the week's draft. HB-203's fix made `ops-dates.load` call a stand-in "no data" (for leads-note-inputs), but the facts here were not gated. Expected: a fact whose key is in `no_data` is left out (`--fact` exits 1, as escalation-stats and leads-note-inputs now do), and `--shout-outs` says "no data for people.dates" and exits 1. Tests: `TestHB215.test_a_key_with_no_data_leaves_its_figures_out`, `TestHB215.test_shout_out_draft_without_people_dates_is_not_nothing_to_celebrate`.
- **Rule broken:** `.claude/skills/ops-calendar/SKILL.md:121` ("A key set to `none` is written as 'no data for <key>' and its rows are skipped (no credentials table without `credentials.expiry`, no shout-outs without `people.dates`)"); `CLAUDE.md` Data rule 4; HB-203's ruling (per figure, `none` included).
- **Kind:** functional (false all-clear).
- **Fix:** set each fact only when its key was read: `ops.credentials-in-window` and `ops.credential-days-left.*` need `credentials.expiry`; `ops.unassigned-oncall-weeks` needs `incidents.oncall-rota`; the anniversary, birthday and opted-out facts need `people.dates`; `ops.todo-due-in-window` needs `commitments.todo`. `ops.items-in-window` and `ops.items.<type>` count what was read; leave them (the report already lists the gaps). In `main`, `--shout-outs` with `people.dates` in `no_data` prints `ops-dates: no data for people.dates` to stderr and exits 1 (as it does for `--max-tier internal`). Why it works: a figure the script couldn't compute is absent, not zero, so a Check against it fails.
- **Needs a ruling:** no (HB-203's ruling covers it). **Needs an owner decision:** no.
- **Greps run:** `ops-dates`, `credentials-in-window`, `Nothing to celebrate`, `shout-out`, `people.dates`, `opt_out`. Hits: the feature commit `b1b412f`, HB-203's fix note (`ops-dates.load` only). Not a duplicate.

### HB-216 · An open escalation created after midnight of `today` gets a negative pickup: a P1 nobody answered is not a breach

- **Anchor:** `scripts/escalation-stats.py:138` (an open escalation's end is `now` = today 00:00Z, set at `:373`) and `:143-145` (`pickup = hours(created, end)`; the update gap from `created` to `end`).
- **Failure scenario:** on a real config `today` is the real date, so every run measures open escalations to 00:00 UTC of the run's day. A P1 / SEV-1 raised at 03:00 UTC that morning and not answered yet gets `pickup_hours = -3.0` and `longest_update_gap_hours = -3.0`: not a pickup breach (`-3 > 1` is false), not a trigger miss, and it pulls the median pickup from 1.5 to 1.25 h. The incident-review run on the morning of an incident is exactly the run that should flag it. In the test it is an added ESC-114 created `2026-09-01T03:00:00Z` with the example config's `today`. Expected: no negative hours, and the median unchanged. Test: `TestHB216.test_an_escalation_opened_after_midnight_has_no_negative_pickup`.
- **Rule broken:** `docs/SOURCES.md:367` (`pickup_hours` = first response, else resolved or `as_of` while open, minus created: a duration, never negative); the `policies.incident` pickup SLA; runbook non-functional class "clock dependence" (the figure depends on the hour of the export against a fixed midnight).
- **Kind:** functional (missed breach, wrong median) and non-functional (clock dependence).
- **Fix:** an escalation created after `now` did not exist as of the report's date. Either leave it out of every figure and list it in a note ("created after the as-of time: not measured"), or measure it to `max(now, created)` (pickup 0). Leaving it out is the more honest choice, since its pickup is unknown, not 0. Why it works: `now` is the as-of moment; nothing created after it can be measured against it.
- **Needs a ruling:** yes (ordinary): leave out vs clamp to 0. **Needs an owner decision:** no.
- **Greps run:** `negative`, `pickup`, `first_response`, `as_of`, `escalation-stats`. Hits: HB-205 (no first response on a *resolved* escalation; fixed) and unrelated check-fixtures negatives. Not a duplicate.

### HB-217 · A status update posted after the escalation was resolved counts as an "update gap": 185.67 h on a P1 closed in 1.5 h

- **Anchor:** `scripts/escalation-stats.py:144-145` (`points = [first] + sorted(updates) + [end]`, with no limit at `end`).
- **Failure scenario:** ESC-104 (P1) was resolved 2026-08-12 15:40 after updates every 30 minutes. A week later someone adds the RCA link as a status update (`2026-08-20T09:00:00Z`), which is normal in a real ticket export. The script puts that update after the last real one and measures the gap to it: `longest_update_gap_hours = 185.67`, a breach of the 4-hour P1 interval, and `escalations.update-gap-keys = ESC-104, ESC-105`. The escalation was closed, so there was nothing to update. Expected: only ESC-105 breaches; ESC-104's longest gap is 0.5 h. Test: `TestHB217.test_an_update_after_resolution_is_not_an_open_gap`.
- **Rule broken:** `mock-data/policies/incident.json` ("Update interval = the longest allowed gap between status updates while the escalation is open"); `docs/SOURCES.md:723` (the same words); the script's rule text (`:35-36`).
- **Kind:** functional (false breach).
- **Fix:** keep only the updates at or before `end`: `sorted(u for u in map(utc, e.get("updates") or []) if u <= end)`. Why it works: the gap is then measured only over the time the escalation was open.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `update gap`, `updates`, `update_interval`, `while open`. Only hit: batch 1's sweep note ("update gap ... match the README plants"). Not a duplicate.

### HB-218 · The snapshot world-model writes is never matched: every system "unclaimed" in bus-factor and paydown-check, most alert services "missing" in escalation-stats

- **Anchor:** `scripts/escalation-stats.py:261-268` (`snapshot_owner` matches `u["id"] == unit`, and the conflict test `c["unit"] == u["id"]`), `scripts/team_data.py:160` (`Ownership` keys units by `u["id"]`, and `owner(unit_id)` looks up the bare id). The writer: `scripts/world-model.py:137` (`uid = f"{c['kind']}:{c['unit']}"`, ids like `system:payment-intents-api`, `repo:payments-api`).
- **Failure scenario:** Marc runs the world-model skill (`python scripts/world-model.py --write`, its documented step), which writes `<output_dir>/world-model-<today>.json`. From then on: `bus-factor.py` says "unclaimed" for all 7 systems (it said "agreed" from the claims); `paydown-check.py` says "unclaimed, so the item's squad" for every package, so the planted payments-api conflict (ledger vs platform) behind PD-01 disappears; `escalation-stats.py` gives `{"owner_team": None, "missing": True}` for 7 of 9 alerts, so AL-07's unrouted alert gets no owner to route to (the snapshot says growth) and AL-06/AL-08's experimentation-platform conflict is not shown. (The two that match, settlement-engine and auth-service, match the *repo* unit by name, not the system.) The more current ownership picture makes all three reports worse than having no snapshot. The feature tests pass because `tests/fixtures/snapshot/world-model.json` is hand-made with bare ids, unlike the real writer. Expected: a snapshot written by `world-model.py` is matched. Test: `TestHB218.test_the_snapshot_world_model_writes_is_matched` (runs `world-model.py --write` into a temporary `output_dir`).
- **Rule broken:** `.claude/skills/incident-review/SKILL.md:154-156` ("If a world-model snapshot is in `<output_dir>`, use its `owner_team` for the service"); `.claude/skills/knowledge-map/SKILL.md:34` and `.claude/skills/tech-debt/SKILL.md:35` (owner from the snapshot when one exists); runbook "False pass" (the feature tests pass on a snapshot shape the writer never produces).
- **Kind:** functional (wrong ownership, a planted conflict hidden; false pass in the feature tests).
- **Fix:** in both readers, match a unit by its id with or without the `<kind>:` prefix (`bare = uid.split(":", 1)[1] if ":" in uid else uid`), and use the bare id for `Ownership.units`, for `snapshot_owner`'s lookup and for its conflict test. Prefer a unit of kind `system` over `repo` when both bare ids match (`settlement-engine` is both). Add a feature test that runs `world-model.py --write` into a temporary folder, so the readers are tested against the real writer. Don't change `world-model.py` (lane C) or the snapshot format; `check-snapshot.py` accepts both.
- **Needs a ruling:** yes (ordinary): system before repo when both match. **Needs an owner decision:** no.
- **Greps run:** `system:`, `unclaimed`, `snapshot_owner`, `Ownership(`, `find_snapshot`, `unit id`, `snapshot`. Hits: lane C's org-move bugs HB-312 and HB-314 (org-move reads prefixed ids correctly; a different file), HB-209 (test isolation: it noted the basis change, not the id mismatch), and the batch-1 `find_snapshot` lead (file choice, not ids). Not a duplicate.

### HB-219 · `team_data.find_snapshot` searches every subfolder of `output_dir`, so an old or stray snapshot decides the owners

- **Anchor:** `scripts/team_data.py:139` (`folder.rglob("*world-model*.json")`, sorted by full path).
- **Failure scenario:** `output_dir` has no snapshot of its own, but a subfolder holds one: an archived `archive/world-model-2026-06-01.json`, a scratch copy, a test copy. `bus-factor.py` and `paydown-check.py` report `ownership_basis = "snapshot"` and take their owners from it, while `escalation-stats.py` (which looks only in `output_dir` itself) says "no snapshot" for the same config, so two reports of the same day disagree on who owns what. Because the files are sorted by full path, a subfolder whose name sorts after `world-model-` (`world-model/`, `zz-old/`) beats the real top-level snapshot too. This hunt hit it by accident: a scratch snapshot under `.untracked/bug-loop/scratch/` (the example config's `output_dir` is `.untracked/`) turned the plain `python scripts/bus-factor.py` run to "unclaimed" everywhere; lane C saw the same (their lead). Expected: only `<output_dir>/world-model-*.json` counts. Test: `TestHB219.test_a_snapshot_in_a_subfolder_of_output_dir_is_not_used`.
- **Rule broken:** `scripts/team_data.py:133` docstring ("The newest world-model snapshot in <output_dir> (by name)"); `.claude/skills/knowledge-map/SKILL.md:34` and `.claude/skills/tech-debt/SKILL.md:35` ("the world-model snapshot in `<output_dir>`"); `escalation-stats.py:236` and `org-move.py:52` read only the folder itself.
- **Kind:** functional (wrong owners) and non-functional (work over a whole folder tree).
- **Fix:** `folder.glob("world-model-*.json")` (not `rglob`; the pattern the writer uses), newest by the date in the name. Why it works: the snapshot then comes from the one place the skills name.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `rglob`, `find_snapshot`, `world-model*`, `subfolder`. Hits: **lane C's lead** (batch 2, "Leads for other lanes": this exact fault, handed to lane B, not filed) and check-config's `rglob` in HB-012 (a different file, fixed). Filed here from lane C's lead, as HB-210 was.

### HB-220 · A chat export timeline-check can't read (UTF-16, or a mistyped `--source` path) crashes it with a traceback

- **Anchor:** `scripts/timeline-check.py:99` (`path.read_text(encoding="utf-8-sig")` in `check_citation`); `main` catches only `ls.SourceError` (`:168`), and `UnicodeDecodeError` and `FileNotFoundError` are neither. `source_files` (`:56-58`) accepts a `--source` path without checking it.
- **Failure scenario:** retro's timeline mode is run against a Teams chat export saved as UTF-16 (a common Windows default for exports), or with a `--source` path that has a typo. `timeline-check.py` dies with `UnicodeDecodeError` / `FileNotFoundError` and a Python traceback. The retro SKILL tells Claude to fix any failure before saving; a traceback names no row and says nothing in plain words, and a caller can't tell "the timeline is wrong" from "the checker broke". Expected: exit 1 with a one-line message naming the file (the same export as UTF-8 passes). Test: `TestHB220.test_a_source_it_cannot_read_gives_a_message_not_a_traceback`.
- **Rule broken:** plan "Formats" rule 4 (`plans/riva-todo-features.md:166`: files are read as UTF-8 with an optional BOM; a file outside that must be reported, as HB-202 ruled for transcripts); runbook non-functional class "a traceback instead of a message".
- **Kind:** non-functional (resilience, operability).
- **Fix:** in `check_citation`, wrap the read: on `UnicodeDecodeError` return `(False, f"{name}: not UTF-8 text ({e.reason})")`; on `OSError` return `(False, f"{name}: can't read {path}: {e.strerror}")`. Optionally check in `source_files` that each `--source` path exists. (Reading the report itself is lane A's HB-105 class; leave that to its fix.) Why it works: the problem becomes one more FAIL line and exit 1, like any other bad citation.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `timeline-check`, `UTF-16`, `UnicodeDecodeError`, `--source`, `read_text`. Hits: HB-202 (transcript-digest, fixed) and lane A's HB-105 (reports read by report_parts). Not a duplicate.

---

### Batch 2 — areas swept, nothing found

- **flow-stats "no UTC offset" lead: cleared.** `utc()` returns a naive datetime for an offset-less stamp, but flow-stats only subtracts a record's `created` from its own `resolved` (open escalations are skipped), so a consistent export (all with offsets, or all without) gives the same hours and never crashes. Only a single record mixing the two styles would raise; no export writes that, so no reachable harm. Ticket dates are cut to the day (`[:10]`).
- **rhythm-stats time zones: cleared.** `docs/SOURCES.md:99` and the fixture say event times are local with no zone; the script works in local minutes and never subtracts datetimes. Focus hours, short gaps, one-to-one counts and the 11 moves match the sample report and the README plants (week 1: 34 events, 8 one-to-ones over 4 days; the standup recorded 0 of 10). Every move is "needs their OK".
- **flow-stats numbers.** Stuck (4: PLT-205, LED-125, GRW-307, PLT-212), outside team (LED-125), escalation-linked tickets (13), Growth's board order and the per-sprint commit/done figures match `mock-data/README.md`. No output names an assignee; `--no-private` leaves out the outside-team check.
- **ops-dates window edges.** A credential, anniversary or birthday on today + 90 is in (both ends inclusive, as the docstring says); leave and the freeze that start before today are listed from today; a birthday or anniversary across a year end lands in the next year with the right years count; 02-29 falls on 03-01 in a non-leap year. Opted-out people are absent from the items, the people dates and the draft; only their count is kept. `--max-tier internal` reads no private key and reports tier internal.
- **escalation-stats review actions and severity paths.** Done 4 / open 3 / stale 3 / never tracked 3 and the 30-day stale edge (`>= 30`) match the README; trigger misses (ESC-107) and the per-severity counts match `policies.incident`.
- **timeline-check rules.** The sample `retro-timeline.md` passes; a row with no citation, a missing line, a blank line or a wrong minute fails; only the first citation's time is checked, as documented.

### Batch 2 — leads (not proven, or not significant)

- (rhythm-stats) with `org` or `career.engineers` `none`, the engineering/outside split is still published (squad leads counted outside: 37/19 instead of 44/12); the script says "organizer groups use what is left". HB-208's reasoning would leave the split out; needs a ruling on whether a partial split is useful.
- (rhythm-stats) the proposed layout moves past occurrences (EVT-003 on 2026-08-31, the day before `today`); for recurring one-to-ones the moves are really series moves. Judgement call on what "this week" means.
- (ops-dates) a birthday not in `MM-DD` form (`04/19`, `1990-04-19`) fails to parse and is silently shown on 03-01 (the 02-29 fallback catches every `ValueError`). Only bad input reaches it.
- (flow-stats) `escalation_share_pct` is 0 when a team has no done points in a sprint (lane C's lead says manager-insights prints `None%` for the same case). Ruling on 0 vs "no data".
- (flow-stats) `--against` with a path that doesn't exist silently gives "No earlier baseline"; the `--fact flow.change.*` error then says "unknown fact id, or no earlier baseline".
- (escalation-stats, team_data) `find_snapshot` takes the last file name in sort order (batch-1 lead), and neither reader runs the snapshot through `check-snapshot.py` (lane C's HB-314 class, for org-move).
- (README) `mock-data/README.md:143` says week 1 has "4.5 focus hours"; the script's focus hours are 15.25, and 4.5 is the focus-*block* hours. Wording in the data dictionary.

---

### Batch 2 — fix log

Duplicate check re-run for each bug before fixing (the greps in its section, all three lanes' ledgers, `git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c -i --grep=<kw>`); none had become a duplicate.

- **HB-211 — fixed `ca6d76e`.** `flow-stats.load_all` uses the HB-203 `is_placeholder` test: a `docs` / `mcp` / non-JSON source is "no data for <key>" and goes down the existing `none` path (outside-team and board facts left out; escalation share falls back to the `escalation` label).
- **HB-213 — fixed `ca6d76e`. Ruling (given by the loop owner, applied the same to `none`):** a `docs` / `mcp` calendar is "no data for calendar.events" and gives no figures. With no data for `org` or `career.engineers` (none, docs or mcp), engineering can't be told apart from outside — a lead or engineer would be counted outside — so `rhythm.organizers.engineering` / `.outside` are left out and the output says so; the per-organizer counts (`rhythm.organizer.<id>`) stay. This also settles the batch-2 lead on a `none` org (HB-208's reasoning: a partial split shown as the whole is a wrong figure). The operating-rhythm SKILL's rules line and the script docstring say so.
- **HB-215 — fixed `ca6d76e`.** Each ops-dates figure is set only when its key was read (credentials, on-call, people dates, TODO); `ops.items-in-window` and `ops.items.<type>` still count what was read. `--shout-outs` with no data for `people.dates` exits 1 with "no data for people.dates" on stderr instead of "Nothing to celebrate". Docstring updated; the ops-calendar SKILL already says this (`:121`).
- **HB-216 — fixed `fbebea8`. Ruling (ordinary): leave out, not clamp.** The as-of moment is today 00:00Z (HB-205's ruling measures an open escalation to it). An escalation created after that moment did not exist as of the report's date, so its pickup is unknown, not 0 and not negative; `policies.incident` defines pickup as the first human response, which can't be measured against a moment before the ticket existed. It stays in the escalation list and in `escalations.count` / `.open` (it is in the export and open), marked `created_after_as_of`, with `pickup_hours` and `longest_update_gap_hours` none, no breach or trigger flag, out of every median and per-key fact, and a note naming it ("created after the as-of time ...: listed, pickup and update gap not measured"), so a fresh incident is still visible. Clamping to 0 was rejected: it would put a made-up 0 h pickup into the medians. `docs/SOURCES.md`, the incident-review rule table and the docstring say so.
- **HB-217 — fixed `fbebea8`.** Only updates at or before the end (resolved, or the as-of moment while open) count toward the update gap — `policies.incident`: "the longest allowed gap between status updates while the escalation is open". ESC-104's late RCA note no longer gives a 185.67 h gap.
- **HB-220 — fixed `7a4f71f`.** `check_citation` turns `UnicodeDecodeError` into a FAIL line (`<file>: not UTF-8 text (...); save the export as UTF-8`) and `OSError` into `<file>: can't read ...`; `main` checks each `--source` path first and exits 1 with `timeline-check: no such --source file: <path>`. The report itself is still read by `check()` unguarded (lane A's HB-105 class; left to that fix).
- **HB-218 — fixed `aab6066` in the readers; `world-model.py`'s id format is unchanged (lane C's; the `kind:` prefixes are deliberate). Ruling (ordinary): system before repo.** `team_data.snapshot_unit(snap, ref)` matches a unit by its full id (`system:x`) or its bare id (`bare_id` strips the unit's own `<kind>:` prefix); when a bare id is both a system and a repo (`settlement-engine`, `auth-service`), the system wins — an alert's service and a bus-factor system are systems, and a repo-only domain (`payments-api`, `growth-web`) still finds its repo. `Ownership.owner()` and `escalation-stats.snapshot_owner()` both use it; the conflict test still compares the unit's full id with `conflicts[].unit` (which world-model writes prefixed). escalation-stats now imports `team_data` for its snapshot reader, so the three scripts read the same file the same way. The e7 and e21 feature tests' hand-made snapshots were made valid and prefixed like the writer's (they were missing fields check-snapshot requires, and e21's was named `world-model-snapshot.json`); the HB-218 repro runs the real writer.
- **HB-219 — fixed `aab6066`.** `team_data.find_snapshot` takes only files directly in `<output_dir>` named `world-model-<YYYY-MM-DD>.json` (the writer's name), newest date first, and the first one `check-snapshot.py`'s `check()` passes; a file it can't read or that fails the check is passed over and named in the notes (`snapshot <path> not used: fails check-snapshot (...)`) of bus-factor, paydown-check and escalation-stats. Chosen over refusing (lane C's org-move refuses a bad snapshot it was pointed at) because these readers pick the snapshot themselves and fall back to the claims anyway. Added `test_the_newest_valid_snapshot_is_used`. The incident-review SKILL and the bus-factor / paydown-check docstrings name the file the way the script picks it. This also settles the batch-2 lead on `find_snapshot` taking the last name in sort order and not running check-snapshot.
- **HB-212 — fixed `811963b`. Ruling (ordinary): the latest *finished* sprint, and the per-sprint table marks (not drops) one under way.** A sprint is finished when its end is before the config's `today` — the same line lane C drew for `manager-insights` (HB-303, `end < today`), so the two scripts agree on which sprint is "the last one". `commit_done` gives each row `end` and `finished`; `baseline_metrics` takes `latest` from finished rows only, so the saved baseline never holds a sprint with no result yet. The unfinished sprint stays in the table and its `flow.commit-done.<team>.<sprint>.*` facts (the report may still show progress), labelled "(under way)" in the human output. No fixture figure changes: the fixtures have no unfinished sprint. Docstring updated.
- **HB-214 — parked** (owner decision: the fix changes `mock-data/README.md:144`'s organizer counts). Repro left gated; options and pick in the lane's `debrief.md`: (a) count meetings only and update the README, the sample report and the e16 test (picked), or (b) keep counting events and rename every label to "events booked".

---

## Batch 3 — `capacity-hours`, `bus-factor`, `paydown-check`, `goal-check`, `team_data`; the batch-1/2 leads; lane B contracts

Test files: `tests/bughunt/test_hb_b_people_capacity.py` (HB-221 to HB-225) and
`tests/bughunt/test_hb_b_meetings_flow.py` (HB-226 to HB-230). Every test builds its config from
`helm.config.example.toml` in a temporary folder, with one source or one fixture record changed and
`output_dir` set to an empty temporary folder. Nothing is written in the repo.

Line numbers are for commit `5da49de`.

Known sources checked for every bug: `CHANGELOG.md`, `ROADMAP.md`, `tests/RESULTS.md`,
`tests/bughunt/REMEDIATION.md`, this file, lane A's `REMEDIATION-a.md`, lane C's `REMEDIATION-c.md`,
`D:/helm/.untracked/bug-loop/backlog.md`, all three lanes' `ledger.md` and `backlog.md`, and
`git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c --oneline -i --grep=<kw>`. The PR #9 description was
not readable offline (`gh` is off limits). Keywords per bug are listed in each section. Git-log greps run
for every bug: `capacity-hours`, `bus-factor`, `paydown`, `goal-check`, `agenda`, `transcript`,
`flow-stats`, `baseline`, `leave`, `learner`, `duty`. The hits are only the feature commits and the
batch-1/2 fixes named in the sections; no fix touches these code paths.

Leads this batch was asked to settle: agenda-items `--meeting ""` — **proven** (HB-228); transcript fact refs
past the last line and a line-number restart — **proven** (HB-229); the escalation-stats `cover_rows`
datetime lead — **proven** (HB-226); flow-stats `--against` a missing file — **proven** (HB-230). Cleared:
the `bus-factor --compare` fact id, the meeting-digest template gap, `--list` with no 1:1 data, and
`find_snapshot`'s sort order (see "Areas swept").

### Fix groups and order

| Order | Group | Bugs | Model | Why this order |
|---|---|---|---|---|
| 1 | A message, not a traceback | HB-225, HB-226, HB-230 | sonnet | Catch `UnicodeDecodeError` / `JSONDecodeError`, cut a datetime to its date, check a path exists: small and local |
| 2 | Arguments that name nothing | HB-221, HB-228 | sonnet | Check an id or name against what the data holds; exit non-zero naming it |
| 3 | No data, not "none found" | HB-227 | sonnet | Apply the script's own `is_placeholder` to `calendar.events` |
| 4 | Paydown seniority guess | HB-224 | sonnet | One branch in `run()` |
| 5 | Teaching pairs | HB-223 | sonnet | Keep a source learner only when the house rules allow it |
| 6 | Transcript line numbers | HB-229 | opus | A small ruling: refuse or keep a repeated number |
| 7 | Bus factor 0 | HB-222 | opus | Touches the tier rule: park unless the owner has ruled (see its section) |

---

### HB-221 · capacity-hours silently ignores a duty move or a `--scenario` that names nothing

- **Anchor:** `scripts/capacity-hours.py:126` (`duty_to` is built from the moves with no check), `:128-130` (only person moves are checked), `:181-182` (`--scenario` filters down to an empty list).
- **Failure scenario:** Marc asks "what if Mobile takes PKG-09?" and the skill runs `--move duty:PKG-99=mobile` (a typo), or `--move duty:oncall:2026-09-14=mobile` (the rota week starts on 2026-09-15). No package, dedicated item, rota week or team has that id, so `duty_to.get(...)` never matches and the move does nothing. The "custom" scenario still prints `move duty PKG-99 -> mobile` above a table identical to as-booked, exit 0. The report then says "moving PKG-99 doesn't help Platform", which is a false finding. A person move with an unknown id is refused (`:129-130`), so the two kinds of move behave differently. The same happens with `--scenario borow-mobile`: no scenario matches, the script prints only the window and assumptions, exit 0. Expected: exit non-zero, naming the id that matched nothing. Tests: `TestHB221.test_duty_move_that_names_nothing_is_refused`, `.test_scenario_id_that_names_nothing_is_refused`.
- **Rule broken:** plan E4 (`plans/riva-todo-features.md:117`: "move person X / responsibility Y shows headroom or shortfall per team"); capacity-plan SKILL phase 0 (`.claude/skills/capacity-plan/SKILL.md:96-102`: a duty is "a package id, a dedicated id, `oncall:<week_of>`, or `escalations:<team>`"); each scenario lists its moves "in words" (`:52`), so the report states a move that was never made.
- **Kind:** functional (wrong scenario figures) + non-functional (exit 0 on an argument that matches nothing).
- **Fix:** in `compute()` (or once in `run()`), build the set of known duties: every `hv["packages"][].id`, every `hv["dedicated"][].id`, `f"oncall:{w['week_of']}"` for each rota week, and `f"escalations:{t}"` for each team in `g["teams"]` and the escalation history. For a duty not in that set, `raise SystemExit(f"capacity-hours: scenario {id}: no package, dedicated item, rota week or team called {duty!r}")`. That also covers a booked scenario in `hours_view` with a stale duty id. In `run()`, after `if only:`, refuse any id in `only` that no scenario has (`"capacity-hours: no scenario {id!r} (have: as-is, borrow-mobile)"`). Optionally also refuse a move `to` a team that isn't in `g["teams"]` (`person:deni-ok=platfrom` today adds a "platfrom" row). Why it works: a move either changes the numbers it claims to change, or the run stops before a report is built on it.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `duty`, `parse_move`, `scenario`, `unknown move`, `names nothing`. Hits: CHANGELOG feature lines only. Not a duplicate.

### HB-222 · A system nobody owns (raw bus factor 0) is called "one departure away", ranked below the bus-factor-1 systems, with no teaching pair or "gap"

- **Anchor:** `scripts/bus-factor.py:93` (`tier = "hard" if raw == 1 else ("one-away" if eff < 2 else "ok")`), `:95` (`if tier != "ok" and primary:` gives no pair at all when there is no primary), `:119-121` (so no teacher/learner facts), `:126` (`knowledge.hard-bf1` counts `raw == 1` only).
- **Failure scenario:** a real bus-factor export lists a system whose only owner has left: `"primary": [], "secondary": [], "bus_factor": 0`, criticality critical. The script gives raw 0, effective −0.5, tier **"one-away"**: "one departure away", when no departure is needed, because nobody can change it today. It ranks after every bus-factor-1 system (the sort key is `order[tier]`), it is not in `knowledge.hard-bf1` (3, not 4), and its Teacher and Learner cells are blank, not "gap", with no `knowledge.teacher/learner.<id>` fact. The most urgent system in the department is the least visible one in the report. Test: `TestHB222.test_system_with_no_owner_is_not_one_departure_away` (the orphan's tier is not one-away or ok, it ranks above the one-away systems, and its pair shows "gap").
- **Rule broken:** knowledge-map SKILL Definition of done (`.claude/skills/knowledge-map/SKILL.md:31`: the table includes any system at raw bus factor 1 "whatever its criticality"; `:33`: "for every at-risk system ... a pair ... A system with no possible learner shows 'gap'"); phase 2 (`:59`: hard bus-factor-1 on a critical system first). "One departure away" contradicts the data (zero owners).
- **Kind:** functional.
- **Fix:** either treat raw ≤ 1 as the top tier (`tier = "hard" if raw <= 1 else ...`), or add a tier `"none"` ranked before `"hard"` (`order = {"none": -1, ...}`) with its own count fact. In both cases, when `tier != "ok"` and `primary` is empty, publish `knowledge.teacher.<id> = "gap"` and `knowledge.learner.<id>` = the usual pool pick or `"gap"` (the pool rule already works without a teacher). Update the docstring and the SKILL's tier wording.
- **Needs a ruling:** yes: which of the two tiers. **Needs an owner decision:** **yes** for the tier label and for whether `knowledge.hard-bf1` counts a 0. That is the knowledge-map tier rule (runbook: "change a skill's scoring rule ... threshold"). My pick: a separate `"none"` tier ranked first plus a new `knowledge.no-owner` count, so `knowledge.hard-bf1` keeps its meaning (bus factor exactly 1) and no sample report's figures change. The "gap" pair alone would be an ordinary fix, but the repro checks both, so park the whole bug if the owner hasn't ruled.
- **Greps run:** `bus factor 0`, `raw 0`, `no primary`, `orphan`, `one-away`, `hard-bf1`. Hits: `tests/baseline/key-numbers.md:17` (the lead-discount "soft" note, a different point). Not a duplicate. The same `bus_factor == 1` test is in lane C's `risk-signals.py:60` (a 0 isn't counted in `risk.bus-factor-1`); recorded as a lead for lane C in this lane's backlog (writing to lane C's worktree was blocked); the integrator should pass it on.

### HB-223 · A teaching pair from the source is kept even when its learner is high flight risk, or is the teacher

- **Anchor:** `scripts/bus-factor.py:97-98` (`if s.get("learner"): learner = s["learner"]`, with no check).
- **Failure scenario:** a bus-factor export that already pairs systems (`systems[].learner`). With `data-warehouse-and-pipelines` paired to `bella-cruz` (high flight risk in `career.retention-signals`), the script prints learner `bella-cruz`. With `experimentation-platform` paired to `bella-cruz`, who is that system's teacher (its high-flight-risk primary), it prints the pair `bella-cruz → bella-cruz`. Both go into the transfer plan and the Figures table (`knowledge.learner.<id>`). The pool pick just below (`:103-105`) leaves out high-risk people and the primaries; the source pair skips both checks. Tests: `TestHB223.test_source_learner_who_is_high_flight_risk_is_not_kept`, `.test_source_learner_who_is_the_teacher_is_not_kept`.
- **Rule broken:** knowledge-map SKILL house rules (`.claude/skills/knowledge-map/SKILL.md:84`: "A teaching pair is two names and a vehicle. A pair whose learner is high flight risk is not a pair"; `:81`: "A flight-risk secondary does not count as coverage"). Contract: `systems[].learner` is read by the script but appears in no `docs/SOURCES.md` entry for `knowledge.ownership` (`docs/SOURCES.md:442-449`) and in no fixture.
- **Kind:** functional.
- **Fix:** keep `s["learner"]` only if `risk_of(learner) != "high"` and `learner != teacher` (and, sensibly, `learner not in primary`). Otherwise fall through to the existing `cover` / pool pick and add an adjustment note (`"source learner <id> not kept: high flight risk"` or `"... is the teacher"`) so the report can say why the pair changed. Add `systems[].learner` (optional) to `docs/SOURCES.md` under `knowledge.ownership`. Why it works: every pair, wherever it comes from, passes the same two house rules.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `learner`, `high flight risk`, `flight-risk learner`, `teaching pair`. Hits: CHANGELOG's E7 feature line only. Not a duplicate.

### HB-224 · paydown-check says "lead most senior: no" for a lead who is on no roster, so the cover rule can't fire

- **Anchor:** `scripts/paydown-check.py:63-71` (`senior = "yes" if lead in seniors else "no"`), `:80-81` (the "lead is on another team" flag skips a lead with no roster entry: `people.get(lead, {}).get("team") not in (None, team)`).
- **Failure scenario:** the paydown plan names `lead_id: "owen-blak"` (a typo), or a person who has since left. The roster has no such id, so the script can't know their level, yet it prints `paydown.PD-03.most-senior = no`, `cover_needed` false, and no flag. If that person is in fact the team's most senior engineer, the report misses exactly the finding the check exists for ("most senior leads it and nobody covers their escalations"), and "no" reads as a checked fact. Expected: `unknown` (the value the script already uses when it can't compare) and a flag saying the lead is on no roster. Test: `TestHB224.test_lead_not_on_the_roster_is_unknown_not_no`.
- **Rule broken:** tech-debt SKILL house rule (`.claude/skills/tech-debt/SKILL.md:75`: "write 'gap', never a guess"); E21 Done when (`plans/riva-todo-features.md:132`: "Each package shows lead, reviewer, cover, or 'gap'").
- **Kind:** functional.
- **Fix:** before the `seniors` comparison: `if lead and lead not in people: senior = "unknown"` and `flags.append(f"lead {lead} is not on the roster (career.engineers or org)")`. Optionally flag a reviewer or cover id that is on no roster the same way. Why it works: the seniority answer is given only when the lead's level is known.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `paydown`, `lead_id`, `most senior`, `not on the roster`, `off the roster`. Hits: CHANGELOG feature lines only. Not a duplicate.

### HB-225 · A non-UTF-8 file crashes goal-check (the ladder) and `bus-factor --compare` (the hand-run report) with a traceback

- **Anchor:** `scripts/goal-check.py:43` (`read_text(encoding="utf-8-sig")` on each ladder file; `main` catches only `SourceError`, `:163`) and `:96` (the report, same); `scripts/bus-factor.py:147` (`compare()` reads the report; `main` catches `SourceError, OSError` at `:171`, and `UnicodeDecodeError` is neither).
- **Failure scenario:** a local config points `career.lead-ladder` at the department's career framework saved as ANSI (cp1252, the default of PowerShell 5.1's `Set-Content` and several Windows editors). goal-check dies with `UnicodeDecodeError: 'utf-8' codec can't decode byte 0x97` and a traceback, exit 1, so growth-plan's "goal-check passes" step can't run at all. The knowledge-map pilot's hand-run report, exported from a spreadsheet or Word as UTF-16 or cp1252, crashes `bus-factor.py --compare` the same way. Expected: a one-line message naming the file and saying it isn't UTF-8, exit 1, as HB-202, HB-220 and lane A's HB-105 did for the transcript, the chat export and reports. Tests: `TestHB225.test_cp1252_ladder_gives_a_message_not_a_traceback`, `.test_utf16_hand_run_report_gives_a_message_not_a_traceback`.
- **Rule broken:** plan rule 4 (`plans/riva-todo-features.md:166-167`: files are read as UTF-8 with an optional BOM, so a file that isn't must be named, not crashed on); runbook significance bar (resilience: a non-UTF-8 file; operability: a traceback instead of a message).
- **Kind:** non-functional.
- **Fix:** goal-check: in `ladder_dimensions`, `except UnicodeDecodeError as e:` and turn it into a problem (`f"{path} is not UTF-8 text ({e.reason}): save it as UTF-8"`), e.g. return `(None, why)` and have `check()` append it; in `main`, also catch `UnicodeDecodeError` around `check()` for the report itself. bus-factor: in `compare()`, catch `UnicodeDecodeError` and raise `td.ls.SourceError(f"{report} is not UTF-8 text ({e.reason})")`, which `main` already prints as `bus-factor: ...`.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `UnicodeDecodeError`, `non-UTF-8`, `cp1252`, `UTF-16`, `--compare`, `goal-check`, `ladder`. Hits: HB-006/HB-009 (check-config), HB-202 (transcript-digest), HB-220 (timeline-check), lane A's HB-105 (report_parts): the same class in other files. Not a duplicate.

### HB-226 · A leave record with an ISO datetime (`2026-09-09T00:00:00`) crashes every escalation-stats run

- **Anchor:** `scripts/escalation-stats.py:336` (`dt.date.fromisoformat(l["start"])`, `dt.date.fromisoformat(l["end"])`).
- **Failure scenario:** an HR leave export writes `"start": "2026-09-09T00:00:00", "end": "2026-09-11T23:59:59"`, which is ISO 8601 as plan rule 4 asks. `date.fromisoformat` takes a date only, so `cover_rows` raises `ValueError: Invalid isoformat string` and the whole run fails with a traceback: not just the on-call cover check but every escalation, review-action and alert-routing figure that incident-review and retro use. `capacity-hours` reads the same file fine (`team_data.d` cuts to the first 10 characters), so one source works in one skill and breaks another. Expected: the dates are read as days, and `oncall.leave-clashes` is 1, as with date-only leave. Test: `TestHB226.test_leave_with_datetimes_is_read`.
- **Rule broken:** plan rule 4 (`plans/riva-todo-features.md:166`: "Dates are ISO 8601"); `docs/SOURCES.md:604` (`start`, `end`, both inclusive; no narrower format); runbook "crash on valid input".
- **Kind:** non-functional.
- **Fix:** `dt.date.fromisoformat(str(l["start"])[:10])` and the same for `end` (what `team_data.d` does), or import `team_data.d`. Why it works: leave is whole days; the time part carries nothing the check uses.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `cover_rows`, `leave.*datetime`, `T00:00`, `Invalid isoformat`, `people.leave`. Hits: this lane's batch-1 lead (the one this proves) and HB-206 (an offset-less *escalation* timestamp: a different field and error). Not a duplicate.

### HB-227 · agenda-items reads a `docs` or `mcp` calendar as "Next: none found" instead of "no data for calendar.events"

- **Anchor:** `scripts/agenda-items.py:131-135` (`if cal.get("none"):`; the script's own `is_placeholder`, `:50-57`, is applied to the 1:1 files and the TODO list but not here).
- **Failure scenario:** `calendar.events = { kind = "docs", ... }` or `{ kind = "mcp", server = "outlook", ... }` (the plan's real calendar is Outlook). The loader returns a placeholder; `cal.get("events")` is `None`, so no event matches and meeting prep prints `Meeting: Platform sync. Next: none found`, with `no_data` empty in `--json`. The one-on-one-kit meeting prep then tells Marc there is no upcoming Platform sync, when the script just couldn't read the calendar. Expected: `calendar.events` in `no_data`, and "no data for calendar.events" printed. Test: `TestHB227.test_docs_calendar_is_no_data_not_no_meeting` (docs and mcp).
- **Rule broken:** `CLAUDE.md` resolution rule 4 ("write 'no data for <key>' ... Never fill the gap"); the script's own docstring (`agenda-items.py:18-20`: a key it can't read as JSON "is reported as 'no data for <key>'"). This script has its own loader code, so the shared-helper fix didn't reach this key.
- **Kind:** functional.
- **Fix:** `if cal.get("none") or is_placeholder(cal): none.append("calendar.events")`. Why it works: it is the same test HB-203 added for the other two keys.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `calendar.events`, `none found`, `is_placeholder`, `agenda-items`. Hits: HB-203 (the other two keys in this script, fixed) and HB-213 (rhythm-stats' calendar, fixed). Not a duplicate.

### HB-228 · `agenda-items --meeting ""` matches 17 open TODO items and publishes `agenda.meeting..items`

- **Anchor:** `scripts/agenda-items.py:128` (`(?<!\w)` + `re.escape(name)` + `(?!\w)`), `:176` (no check on the value).
- **Failure scenario:** the skill passes an empty meeting name (`--meeting` with a blank `$ARGUMENTS` field), or only spaces. An empty pattern between the two lookarounds matches at any spot between two non-word characters, so 17 of the open TODO items "mention the meeting". The script prints them as the meeting's agenda, picks a calendar event that happens to match (`EVT-011`), and prints `agenda.meeting..items = 17`, exit 0. Three spaces match no title but still exit 0, with `Meeting:    .` Expected: refuse a blank name (an argparse error, exit 2). Test: `TestHB228.test_empty_meeting_name_is_refused`.
- **Rule broken:** runbook operability (wrong exit code on a bad argument); the fact id rule (`templates/_header.md:24-25`: a stable dotted id; `agenda.meeting..items` has an empty part).
- **Kind:** non-functional (+ a wrong count).
- **Fix:** in `main`, `if args.meeting is not None and not args.meeting.strip(): ap.error("--meeting needs a meeting name")`. Why it works: the match only runs on a name that has a word in it.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `--meeting`, `agenda.meeting`, `empty name`, `slug`. Hits: this lane's batch-1 lead and HB-200 (`--meeting` with a TOML-date today). Not a duplicate.

### HB-229 · transcript-digest doesn't check its line numbers: a repeated number drops a decision, and a fact can cite a line that isn't there

- **Anchor:** `scripts/transcript-digest.py:99-103` (`body[int(n)] = {...}`: a dict keyed by the number), `:91-94` (header facts are kept whatever their `ref`).
- **Failure scenario:** a two-part recording, where the tool restarts its numbering after a break: lines `001`–`003`, then `001`–`002` again. The second `002` overwrites the first, which held `Decision: we ship the launch on 2026-09-22`. The run reports `digest.<stem>.lines = 3` (there are 5) and `decisions = 0`, exit 0, and says nothing about it. A header `fact: 99 | ... needed by 2026-09-20` in that 5-line transcript is counted (`facts = 1`), its deadline goes into the disagreement check citing "line 99", and nothing says line 99 doesn't exist. The digest's core promise is that every claim rests on a line. Expected: a repeated number is never silently dropped (refuse with a message naming it, or keep both), and a fact citing a missing line is named on stderr. Tests: `TestHB229.test_repeated_line_number_does_not_drop_a_decision`, `.test_fact_citing_a_line_past_the_end_is_reported`.
- **Rule broken:** meeting-digest SKILL Definition of done (`.claude/skills/meeting-digest/SKILL.md:30-31`: facts each cite "the transcript line (NNN) it rests on. No line, no fact"; "Decisions: every line the script marks as a decision"); plan N1 Done when (`plans/riva-todo-features.md:143`: "every extracted fact cites a line"); `docs/SOURCES.md:493` (`NNN` is the number facts, decisions and actions cite).
- **Kind:** functional.
- **Fix:** in `parse()`, when `n in body` already, raise `ls.SourceError(f"{name}: line {n:03d} appears twice (a restarted recording?): number the lines once")`; `main` prints it and exits 1. After the body is read, for each header fact whose `ref` isn't in `body`, print `transcript-digest: fact cites line {ref}, which the transcript doesn't have` to stderr, and leave that fact out of `facts` and the deadline list.
- **Needs a ruling:** yes (ordinary): refuse or renumber a repeated number. My pick: refuse. The numbers are what every citation points at, so renumbering would make the transcript's own citations wrong. **Needs an owner decision:** no.
- **Greps run:** `line number`, `restart`, `two-part`, `past the last`, `transcript-digest`, `body`. Hits: this lane's batch-1 lead (the one this proves) and HB-201/HB-202 (picking and decoding the file). Not a duplicate.

### HB-230 · One unreadable earlier baseline stops every flow-stats run; a missing `--against` file says "No earlier baseline"

- **Anchor:** `scripts/flow-stats.py:309-311` (`earlier = Path(against) if against else find_earlier(...)`, then `if earlier and earlier.is_file():` and `json.loads(earlier.read_text(...))` with no guard), `:235-245` (`find_earlier` takes the newest dated file whatever its state). `main` catches `JSONDecodeError` (`:399`) but turns it into exit 1 for the whole run, and doesn't catch `UnicodeDecodeError`.
- **Failure scenario:** (1) `<output_dir>/flow-baseline-2026-08-15.json` is truncated (an interrupted write, a bad hand edit) or was re-saved as UTF-16. Every flow-stats run now fails, including `--fact flow.baseline.ledger.cfr-pct`, which doesn't use the earlier file: exit 1 with `Expecting property name ...`, or a traceback for UTF-16. So every flow-audit Figures Check fails, and `--write-baseline` can't write the next baseline either: one bad file blocks the feature until someone finds and deletes it. `team_data.find_snapshot` passes over a bad snapshot in the same situation (HB-219). (2) `--against flow-baseline-2026-08-01.json` with a mistyped path: `is_file()` is false, so the output says "No earlier baseline to compare with.", exit 0, and the report writes "First baseline", which is false. Expected: (1) the bad file is passed over with a note (the next older readable baseline is used, or none) and the figures are printed; (2) exit non-zero, naming the missing file. Tests: `TestHB230.test_unreadable_earlier_baseline_does_not_stop_the_run`, `.test_missing_against_file_is_an_error`.
- **Rule broken:** flow-audit SKILL (`.claude/skills/flow-audit/SKILL.md:41`: a change table "against the latest earlier baseline, or 'no earlier baseline'", which is false when a file was asked for; `:123`: "First baseline: no earlier one" only when there is none); runbook resilience and operability.
- **Kind:** non-functional (+ a false "no earlier baseline").
- **Fix:** in `compute()`: if `against` is given and the file doesn't exist or can't be read or parsed, raise `ls.SourceError(f"--against {against}: ...")` (an explicit request, so an error). Otherwise have `find_earlier` return every dated earlier file, newest first, and in `compute()` use the first one that reads and parses (`except (OSError, UnicodeDecodeError, json.JSONDecodeError)`), adding a note `"earlier baseline <path> not used: <why>"` for each one passed over.
- **Needs a ruling:** no. **Needs an owner decision:** no.
- **Greps run:** `--against`, `earlier baseline`, `find_earlier`, `JSONDecodeError`, `flow-baseline`. Hits: this lane's batch-2 lead (the `--against` half, which this proves) and HB-212 (which sprint goes in a baseline). Not a duplicate.

---

### Batch 3 — areas swept, nothing found

- **capacity-hours numbers.** As booked and borrow-mobile match `mock-data/README.md:223` (Platform −48.5, FTE gap 0.6; 31.5 after the move; uncovered 25 h). Rota weeks run Tuesday to Monday and the overlap with the window is counted per weekday (Platform's week of 09-08 charges one day, Growth's week of 09-22 four). Leave is clipped to the window and to weekdays; a lead's leave isn't charged (leads aren't in gross). The escalation rate (count × window days ÷ lookback × hours each) gives Ledger 9.3. A `none` or `docs` key is counted as 0 **with a note**, which is the SKILL's stated rule (`capacity-plan/SKILL.md:105-107`), not a bug. Workload stays team-level: `--json` holds no per-person hours.
- **team_data.** `load` treats `none` and every placeholder as no data (HB-210); `today` handles a TOML date; `roster` gets `career.engineers` through the loader, so `performance` is dropped; `Ownership` from the claims gives `agreed` / `conflict` / `no-owner` / `unclaimed` as documented. The snapshot path was swept in batch 2.
- **bus-factor rules on the fixture** match `tests/baseline/key-numbers.md:12` and both sample reports (3 hard, 4 one-away, the conflict on experimentation-platform). With retention signals `none`, the flight-risk adjustment is skipped and the output says so, as the SKILL asks.
- **paydown-check and goal-check on the fixtures** match `tech-debt-paydown.md` and `growth-plan-goal.md`. goal-check catches an out-of-order, out-of-window or undated milestone, a made-up competency and an empty done signal.
- **Contracts.** `claims-check.py` passes every Figures row of the 13 lane-B sample reports (capacity-plan-hours, growth-plan-goal, hiring-kit-case, knowledge-map-teaching-pairs, tech-debt-paydown, incident-review-escalations, flow-audit-baseline, leads-note, meeting-digest-2026-08-31, one-on-one-kit-meeting-prep, operating-rhythm-marc, ops-calendar, retro-timeline). Every `python scripts/...` command the 13 lane-B SKILLs name uses flags the script has.
- **Leads cleared.** The `bus-factor --compare` fact id (lane A's lead): the pilot compares one hand-run report per department; two runs against different files answer two different questions, and a drift flag on them is a real difference to explain, not a false contradiction. No reachable harm. The meeting-digest template gap: the template has no "Dates that disagree" section, but the SKILL's Definition of done and the sample report both have it, and the plan's Format B (`plans/riva-todo-features.md:208`) lists five sections. A wording gap, no wrong output. `agenda-items --list` with no 1:1 data now prints "no data for people.one-on-ones" (HB-203). `find_snapshot`'s sort order: settled by HB-219.

### Batch 3 — leads (not proven, or not significant)

- (goal-check) a `none` ladder is a PROBLEM ("no data for career.lead-ladder: competencies not checked") and exits 1, so a goal can't pass without a ladder. The message reads like a skip, and lane C's HB-302 treated exit 1 on a `none` key as a bug. Ruling: fail, or pass with a note.
- (paydown-check) a squad lead (TL level) as a package lead gets "most senior: no" and no cover is required, although the escalation policy (`incidents.oncall-rota`: "primary -> secondary -> squad lead") sends escalations to them. The docstring says leads aren't compared; changing that is the tech-debt rule (owner).
- (capacity-hours) an assigned rota week with no secondary charges only the primary's hours; the missing secondary's hours are neither charged nor "uncovered". The SKILL defines uncovered as an unassigned week only. Judgement call.
- (capacity-hours) an escalation with `team: null` crashes the table (`sorted` on None and str), and an engineer with `squad: null` raises `KeyError`. Both fields are required, so only bad input reaches this.
- (bus-factor) a primary who is both a lead and high flight risk counts 0.5, not less; the rules don't say whether the two discounts add up. Judgement call.

---

### Batch 3 — fix log

Duplicate check re-run for each bug before fixing (the greps in its section, all three lanes' ledgers and backlogs, `git log fix/bug-loop-a fix/bug-loop-c --oneline -i --grep=<kw>` for goal-check, bus-factor, against, leave, agenda, paydown, learner, transcript, capacity); none had become a duplicate.

- **HB-225 — fixed `18744db`.** `goal-check.ladder_dimensions` and `check()` turn a `UnicodeDecodeError` on the ladder file or the report into `SourceError("<path> is not UTF-8 text (...): save it as UTF-8")`, which `main` prints as `goal-check: ...`, exit 1. `bus-factor.compare()` does the same for the hand-run report (`bus-factor: --compare <path> is not UTF-8 text ...`). Both docstrings unchanged in meaning; goal-check's names the exit.
- **HB-226 — fixed `18744db`.** `cover_rows` cuts `start` / `end` to their first 10 characters before `date.fromisoformat`, as `team_data.d` does for capacity-hours, so one leave file reads the same in both skills.
- **HB-230 — fixed `18744db`. Ruling (ordinary, as the section asks): an explicit `--against` is an error when it can't be used; an auto-found file is skipped.** `find_earlier` returns every earlier dated baseline, newest first; `pick_earlier` uses the first one `read_baseline` can read as a UTF-8 JSON object and adds `earlier baseline <path> not used: <why>` to a new `notes` list (printed as `Note:` lines and in `--json`). `--against <path>` that is missing, not UTF-8, not JSON or not an object raises `SourceError("--against <path>: ...")`, exit 1. The flow-audit SKILL's phase 7 asks the report to name a passed-over file; the docstring says both rules.
- **HB-221 — fixed `2c9a8a8`.** `gather` collects every duty the booked plan names (package and dedicated ids, `oncall:<week_of>` for every rota week, before an off-window run empties the packages, so a real id is never called unknown); `compute` adds `escalations:<team>` for the teams and the escalation history and raises `SystemExit("capacity-hours: scenario <id>: no package, dedicated item, rota week or team called '<duty>'")` for a duty outside that set (also catches a stale id in a booked scenario). `run` refuses a `--scenario` id no scenario has (`no scenario 'x' (have: as-is, borrow-mobile)`). The optional "move to an unknown team" check was not added (not in the repro; a new team row is visible in the table). Docstring and capacity-plan SKILL phase 0 say so.
- **HB-228 — fixed `2c9a8a8`.** `main` calls `ap.error` (exit 2) when `--meeting` has no letter or digit (`""`, spaces, punctuation only): such a name matches anywhere and its fact id has an empty slug. Docstring says so.
- **HB-227 — fixed `98969c8`.** `for_meeting` applies the script's own `is_placeholder` to `calendar.events`, as HB-203 did for the other two keys: a `docs` / `mcp` / non-JSON calendar goes in `no_data`, and the human line reads `Next: unknown (no calendar data)` instead of `none found`. No docstring change: it already promised this.
- **HB-224 — fixed `fdecda1`.** In `run()`, a lead id not in `td.roster(cfg)` gets `most_senior = "unknown"` (so `cover_needed` is false, but nothing reads as a checked "no") and the flag `lead <id> is not on the roster (career.engineers or org): seniority unknown`. The flag is only raised when the team's seniors are known: with no engineer data every package is already "unknown" with the "seniority not checked" note, and a flag per package would repeat it. Reviewer and cover ids on no roster are not flagged (not in the repro; the cells show the id as given). Docstring says so.
- **HB-223 — fixed `9231af0`.** In `run()`, a source learner that is the teacher, another primary, or high flight risk is not kept: an adjustment `source learner <id> not kept: <why>` is added and the learner is picked by the existing cover / pool rule (which already leaves those people out). `systems[].learner` (optional) is now in `docs/SOURCES.md` under `knowledge.ownership`; the docstring says the rule. No fixture has a source pair, so no sample figure changes.
- **HB-229 — fixed `f02b0c9`. Ruling (ordinary): refuse, never renumber** — the hunter's pick: the line numbers are what every citation in the transcript and the digest points at, so renumbering would make the transcript's own `fact:` lines cite the wrong text. `parse` collects every repeated number and raises one `SourceError` naming them, plus any header fact citing a line the file doesn't have (the second repro uses the same two-part file, and one message listing every problem saves a second round trip); `--list` and the default pick skip such a file with that message (HB-202's `readable`), and naming it exits 1. In a file that parses, `digest` names each header fact whose line isn't there on stderr, leaves it out of `header_facts`, `digest.<stem>.facts` and the deadlines, and lists it under `uncited_facts` in `--json`. The fixtures' two transcripts are unchanged (23 lines, 4 facts, 1 decision, 2 actions, 1 disagreement). Docstring and the meeting-digest SKILL phase 1 say so.
- **HB-222 — parked (owner decision: the knowledge-map tier rule).** Repro left gated. Options and pick (a separate `"none"` tier ranked first, a new `knowledge.no-owner` fact, teacher "gap") are in the lane's `debrief.md`.
