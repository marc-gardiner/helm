# Bug-hunt remediation — lane C

Lane C of the round-2 bug loop (runbook: `D:/helm/.untracked/bug-loop-2/RUNBOOK.md`) covers
the scripts and skills of world-model, org-design, repo-standards, quality-review,
finops-review, architecture-decision, release-readiness, project-charter, risk-scan,
security-posture, backlog-health, ramp-tracker, exec-brief, okr-review, vendor-renewals and
support-triage. Each bug below has a gated failing repro in `tests/bughunt/test_hb_c_*.py`
(run with `HELM_BUGHUNT=1`); fixing one means making its repro pass and removing the
`@bughunt` gate (keep the `# HB-xxx:` comment). Ids run from HB-300.

## Batch 1 — private-data and shareable outputs (plus world-model and script_kit)

Area: `risk-signals.py`, `security-findings.py`, `ramp-tracker.py`, `manager-insights.py`
and their SKILL.md / templates / sample reports. The area ran thin after six bugs, so the
hunt continued into area 2 (`world-model.py`) and found two more there, plus one in the
shared `script_kit.py`.

Repros: `tests/bughunt/test_hb_c_shareable_outputs.py` (HB-300..304),
`tests/bughunt/test_hb_c_world_model.py` (HB-305..307).

### Fix order

| # | Bug | Id | Model | Why this order |
|---|---|---|---|---|
| 1 | risk-signals: a `none` key reads as zero | HB-300 | sonnet | False all-clear on the report the leads run themselves |
| 2 | A non-JSON source reads as an empty list | HB-301 | sonnet | Same fix shape as HB-300; fix both with one helper |
| 3 | security-findings: a `none` key exits 1 | HB-302 | sonnet | Uses the helper from 1–2 |
| 4 | manager-insights: no finished sprint crashes | HB-303 | sonnet | Independent |
| 5 | ramp-tracker: a measure with no evidence reads "open" | HB-304 | sonnet | Independent |
| 6 | script_kit: a TOML date `today` is ignored | HB-305 | sonnet | One line; touches five scripts |
| 7 | world-model: a broken hand edit loses the answers | HB-306 | sonnet | Do before 8 (same `--write` path) |
| 8 | world-model: `org` none writes a bad snapshot | HB-307 | sonnet | Same `--write` path |

### Known-bug check (run for every bug below)

Known sources searched each time: `CHANGELOG.md`, `ROADMAP.md`, `tests/RESULTS.md`,
`tests/bughunt/REMEDIATION.md`, `D:/helm/.untracked/bug-loop/backlog.md` and `ledger.md`, all
three lanes' `.untracked/bug-loop/ledger.md` and `backlog.md`, the warnings
`python scripts/check-fixtures.py` prints (one: Kai's watch-list entry), and
`git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c --oneline -i --grep=<kw>`. The PR #9
description could not be read (the runbook forbids `gh`); its "Not done here" list is mirrored
in ROADMAP's "Riva TODO plan — what's left", which was searched. Keywords per bug are listed in
each section. No match was a report of the same fault; the only near miss is noted under HB-305.

---

### HB-300 · risk-signals turns a `none` source into "0 escalations" and "0 bus-factor-1 systems"

- **Anchor:** `scripts/risk-signals.py:83-84` (`escalations = [] if esc.get("none") else ...`), facts built at `:63-76`.
- **Failure scenario:** a config sets `incidents.escalations` (or `knowledge.ownership`) to `{ kind = "none" }` — a valid config, for example before the escalation export is wired up. The script swaps the missing data for an empty list and reports `risk.escalations.total = 0`, `risk.escalations.top-team = none`, `risk.bus-factor-1 = 0`. Only the human table prints "no data for ...". A risk-scan report (often the leads version) copies the `--fact` value into its Figures table: "systems at bus factor 1: 0", and `claims-check.py` passes because the script really does print 0. A missing source becomes an all-clear on a risk report.
- **Should:** every fact that depends on a `none` key reads `no data for <key>`; facts from the other key still compute.
- **Rule broken:** `CLAUDE.md` Data, rule 4 ("write 'no data for <key>' ... Never fill the gap"); `docs/SOURCES.md:12` (`none`: "The report says 'no data for <key>' and skips what depends on it"); the shared convention in `scripts/fact_tool.py:12-13`.
- **Kind:** functional (wrong numbers / false all-clear).
- **Fix:** in `run()`, keep a flag per key. In `signals()` (or after it), when `incidents.escalations` has no data set every `risk.escalations.*` fact to `"no data for incidents.escalations"` and emit no `risk.escalations.team.*` facts; when `knowledge.ownership` has no data set the three `risk.bus-factor-1*` facts to `"no data for knowledge.ownership"`. Build the "has no data" test with the helper from HB-301 so both bugs share one check.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `risk-signals`, `none source`, `no data`, `kind = "none"`, `bus.factor`, `escalations = \[\]`, `get("none")`; git log `risk-signals`, `no data`.
- **Fixed:** `risk-signals.signals()` takes `None` for a key with no data; those facts read `no data for <key>` and no `risk.escalations.team.*` facts print. The test is `fact_tool.no_data`.

### HB-301 · A source the script can't parse (a `docs` source, a Markdown file) reads as an empty list

- **Anchor:** `scripts/fact_tool.py:32-34` (`no_data` only knows `{"none": true}`); `scripts/risk-signals.py:83-84`; `scripts/security-findings.py:44-47, 101`; `scripts/ramp-tracker.py:80`; `scripts/manager-insights.py:59`; same class in `scripts/script_kit.py:52-57` (`kit.load`).
- **Failure scenario:** for a `docs` source, a non-JSON `file`/`glob`, an `mcp` source or a command whose output isn't JSON, `load-source.py` returns a placeholder (`{"files": [...], "note": "not JSON: read these files yourself", ...}`, or `{"mcp": ...}`, or `{"stdout": ...}`). It is a dict and has no `none`, so the scripts treat it as data and `.get("systems") or []` gives an empty list. Proven four ways:
  - the shipped `tests/configs/docs-sample.toml` (knowledge.ownership as `docs`): `risk-signals --fact risk.bus-factor-1` prints **0**, exit 0, no notice — the docs sample has three bus-factor-1 systems;
  - `security.findings` pointed at a Markdown file: `security.findings.critical` prints **0** (a security all-clear);
  - `plan.onboarding` as `docs`: `ramp.goals` prints **0**;
  - `incidents.escalations` pointed at a Markdown file: manager-insights exits 1 with only `manager-insights: 'escalations'` (a bare KeyError), and the whole brief's facts are lost.
- **Should:** a key the script can't compute from reads `no data for <key>` (or a clear message saying the key is not JSON and the skill must read it), never zero, and never a bare KeyError. Facts from other keys still print.
- **Rule broken:** `CLAUDE.md` Data, rule 4; `docs/SOURCES.md:7-12` (`docs` is for the skill to read and extract — the script can't); lane B already follows this: `scripts/team_data.py:43-50` returns None for "not JSON: the script can't compute from it".
- **Kind:** functional (false all-clear; wrong numbers) and non-functional (operability: bare KeyError message).
- **Fix:** add one helper to `fact_tool.py`, e.g. `usable(data)` → False when `data` is not a dict, has `none`, or is a loader placeholder (has `"files"` as a list, or `"mcp"`, or `"stdout"` together with the `note` key). Make `fact_tool.no_data()` use it, so manager-insights and ramp-tracker pick it up. In risk-signals and security-findings (which load through `load-source.py` directly), use the same test (import `fact_tool` or copy the four-line check). Mirror it in `script_kit.load` so world-model and the g4 scripts treat a placeholder as `{}` the same way they treat `none` (they already say "no data" for an empty result). For manager-insights, the per-key `no_data` branches then cover the KeyError. Note the lane B lead below: `team_data.load` misses the `mcp` and `stdout` placeholders.
- **Ruling needed:** yes, ordinary — "no data for <key>" vs a hard error. Pick "no data for <key>" (exit 0): it matches rule 4 and `fact_tool.py:12-13`, and team_data's precedent.
- **Owner decision:** no.
- **Greps:** `not JSON`, `placeholder`, `docs source`, `kind = "docs"`, `docs-sample`, `no_data`, `fact_tool`, `team_data`; git log `docs`, `no data`, `fact_tool`.
- **Fixed:** `fact_tool.no_data` is also true for a loader placeholder (`fact_tool.is_placeholder`: a `drop_fields` key plus a list `files`, `stdout` or `mcp`). Ruling: "no data for <key>", exit 0. `script_kit.load` returns `{}` for placeholders too. risk-signals, security-findings, ramp-tracker and manager-insights use it. Lane B's `team_data.load` is not touched (lead already in their backlog).

### HB-302 · security-findings exits 1 when a source is `none`, so no finding can be triaged

- **Anchor:** `scripts/security-findings.py:44-47` (`need()` raises), called at `:101-102`.
- **Failure scenario:** `work.tickets` set to `{ kind = "none" }`. The script prints `security-findings: no data for work.tickets` and exits 1, with no facts. Owner team and severity don't depend on tickets at all, but the skill says "take the owner, ticket, ticket status and priority for each finding from it; never re-derive them" (`.claude/skills/security-posture/SKILL.md` phase F), so the findings report can't be written. With `security.findings` none it also exits 1, so a report's Figures table can't carry `no data for security.findings` with a passing Check.
- **Should:** exit 0. With `security.findings` none, every fact reads `no data for security.findings`. With `work.tickets` none: `total`, `critical`, `high`, `unowned`, `unowned-ids` compute; the ticket-dependent facts (`untracked`, `untracked-ids`, `open-tickets`, `p1`, `p1-ids`, every `priority.<ID>`) read `no data for work.tickets`, because "tracked" can't be judged.
- **Rule broken:** `CLAUDE.md` Data, rule 4 ("skip what depends on it" — not everything); `docs/SOURCES.md:12`; the convention in `scripts/fact_tool.py:12-13` ("A key set to `none` ... is not an error").
- **Kind:** functional (false fail on a valid config).
- **Fix:** replace `need()` with the HB-301 helper. In `run()`, when findings have no data return `{"tier": "private", "findings": [], "facts": {<every fixed fact id>: "no data for security.findings"}}`. When tickets have no data, triage with `tracked=None`, write `ticket_status = "no data for work.tickets"` on each row, and in `facts()` set the ticket-dependent facts listed above to that text. Keep `table()` working with these values.
- **Ruling needed:** yes, ordinary — which facts depend on tickets. Taken above: priority depends on "tracked", so it is no data too; don't guess.
- **Owner decision:** no (the priority rule itself is unchanged).
- **Greps:** `security-findings`, `need(`, `no data for work.tickets`, `exit 1`, `none`; git log `security-findings`, `no data`.
- **Fixed:** `need()` removed. `security.findings` none: every fixed fact is `no data for security.findings`, exit 0. `work.tickets` none: total/critical/high/unowned compute; untracked, untracked-ids, open-tickets, p1, p1-ids and every `priority.<ID>` are `no data for work.tickets`.

### HB-303 · manager-insights crashes when no sprint has finished before today

- **Anchor:** `scripts/manager-insights.py:99-100` (`s = max(done_sprints, ...)`).
- **Failure scenario:** the config's `today` is inside the first sprint in `org` (`today = "2026-07-10"`; S15 runs 07-06 → 07-17), or `org.sprints` holds only the current and future sprints — normal for a real sprint calendar export at the start of a year. `done_sprints` is empty, `max()` raises, `fact_tool.run` catches the ValueError and the script exits 1 with `manager-insights: max() iterable argument is empty`. Every other fact (escalations, support, KRs, risks, vendors, stressors) is lost, so the manager brief can't be built at all.
- **Should:** exit 0; `mgr.last-sprint`, `mgr.escalation-share` and `mgr.escalation-share-by-team` read a plain "no finished sprint before <today>" (or "no data for org" when `org.sprints` is missing); all other facts compute.
- **Rule broken:** runbook significance bar "a different `today`" (false fail on valid input); `scripts/manager-insights.py:2-29` docstring promises the five sections from these keys; non-functional: the message names a Python built-in, not the cause.
- **Kind:** functional (false fail) and non-functional (operability).
- **Fix:** after building `done_sprints`, if it is empty set the three capacity facts to `f"no finished sprint before {today}"` and skip the share computation; use `org.get("sprints") or []` so a missing list takes the same path.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `manager-insights`, `max()`, `sprint`, `last-sprint`, `today`; git log `manager-insights`, `sprint`.
- **Fixed:** with no finished sprint (or no `org.sprints`), `mgr.last-sprint`, `mgr.escalation-share` and `mgr.escalation-share-by-team` read `no finished sprint before <today>`; all other facts compute.

### HB-304 · ramp-tracker marks a measure "open" when none of its evidence exists

- **Anchor:** `scripts/ramp-tracker.py:108-115` (measures: `if not m.get("linked_items") ... else: status = "open"`).
- **Failure scenario:** a measure lists linked items, but none of them is in `commitments.todo` — because `commitments.todo` is `none` (proven: three measures read "open"), or an id is mistyped or the item was removed (proven with `T-999`). The script says "open" (= "some not Done", i.e. evidence exists but isn't finished). For the same inputs the goals correctly say "no evidence" (`:84-90` uses the items that exist). The ramp report then tells Marc a baseline is in progress when nothing in the sources shows it.
- **Should:** a measure with no linked item **found** in `commitments.todo` is `no evidence`; `open` only when at least one linked item exists and not all are Done.
- **Rule broken:** `.claude/skills/ramp-tracker/SKILL.md` phase 0 ("goals that rely on it will read 'no evidence' for lack of a source") and phase 3; the plan's N8 "Done when" (`plans/riva-todo-features.md` E/N table: "done / open / no evidence, with the source of the evidence"); the script's own goal rule (`:20`: "no evidence — no linked item exists").
- **Kind:** functional (wrong status).
- **Fix:** change the first test to `if not linked:` (`linked` is the list of items that exist), keep the `baselined` test as is, else `open`. Update the docstring line "no evidence (no linked items)" to "no evidence (no linked item found in commitments.todo)".
- **Ruling needed:** no — the skill and the goal rule already say it. **Owner decision:** no.
- **Greps:** `ramp-tracker`, `measure`, `baseline_by`, `no evidence`, `linked_items`; git log `ramp`.
- **Fixed:** measure status is `no evidence` when no linked item is found in `commitments.todo`; docstring updated.

### HB-305 · script_kit ignores a TOML date `today`, so five scripts use the real date

- **Anchor:** `scripts/script_kit.py:42-44` (`dt.date.fromisoformat(t) if isinstance(t, str) else dt.date.today()`).
- **Failure scenario:** a config writes `today = 2026-09-01` without quotes. TOML reads that as a date, and `check-config.py` accepts it on purpose (`scripts/check-config.py:426-429`: `isinstance(t, dt.date)` passes). `fact_tool.today` handles it, but `script_kit.today` only handles strings and silently falls back to the real date. Every script built on script_kit — `world-model.py` (snapshot `as_of` and the file name `world-model-<today>.json`), `org-move.py`, `repo-standards.py`, `sonar-baseline.py`, `ci-usage.py` — then runs as of the wrong day, with no warning. Proven: `today = 2001-02-03` gives a snapshot `as_of` of 2026-11-29.
- **Should:** a `datetime.date` `today` is used as is (as `fact_tool.today` does).
- **Rule broken:** `CLAUDE.md` Data, rule 5 ("'Today' is the config's `today`"); `docs/SOURCES.md:16`.
- **Kind:** non-functional (clock dependence) with functional effect (wrong dates and file names).
- **Fix:** `if isinstance(t, dt.date): return t` before the string branch (a `datetime` is also a `date`; return `t.date()` for one, or leave it to lane A's datetime lead).
- **Ruling needed:** no. **Owner decision:** no.
- **Near miss (not a duplicate):** round-1 backlog lead "`today = 2026-09-01T10:00:00+05:00` (a TOML datetime) passes E1" is about check-config accepting a datetime; this bug is script_kit rejecting a plain date check-config accepts.
- **Greps:** `script_kit`, `today`, `TOML date`, `date literal`, `isinstance(t, str)`; git log `script_kit`, `today`.
- **Fixed:** `script_kit.today` returns a `datetime.date` as is (and the day of a `datetime`), as `fact_tool.today` does.

### HB-306 · world-model silently drops recorded answers when the hand-edited snapshot doesn't parse, then overwrites it

- **Anchor:** `scripts/world-model.py:67-74` (`read_answers` returns `{}` on `JSONDecodeError`), `:309` (previous = latest in output_dir), `:316-320` (`--write` overwrites `world-model-<as_of>.json`).
- **Failure scenario:** the skill's `answer` mode tells Marc to add an `answer` block to the latest snapshot by hand, then re-run `build` (`.claude/skills/world-model/SKILL.md:44-45`). One stray comma in that edit makes the file invalid JSON. On the next `--write` the same day, `read_answers` swallows the error and returns no answers, `build` treats the conflict as still open, and `--write` writes a fresh snapshot over the same file name. The hand-made answer is gone and nothing was printed. On a later day the file isn't overwritten, but the answers still vanish silently from the new snapshot.
- **Should:** when an earlier snapshot exists but can't be read, say so, naming the file, and do not overwrite it (exit 1 with "can't read <file>: <error>; fix it or pass --previous").
- **Rule broken:** world-model SKILL `answer` mode ("the next `build` carries the answer forward"); the docstring (`:25-26`); non-functional: silent data loss of user-edited state.
- **Kind:** non-functional (resilience, data loss) with functional effect (conflict shown as unsettled).
- **Fix:** give `read_answers` a way to report failure (raise `kit.ls.SourceError(f"can't read the earlier snapshot {shown(path)}: {e}; fix it or pass --previous")` when the file exists but fails to parse; keep returning `{}` when there is no file). `main()` already catches `SourceError` and exits 1 before any write.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `read_answers`, `answer`, `latest_previous`, `overwrit`, `world-model`, `snapshot`; git log `world-model`, `snapshot`.
- **Fixed:** `read_answers` raises `SourceError` ("can't read the earlier snapshot <file>: <error>; fix it or pass --previous") when the file exists but isn't a JSON object; `main()` exits 1 before any write. No file still means no answers.

### HB-307 · With `org` set to none, world-model writes a snapshot that check-snapshot rejects, and exits 0

- **Anchor:** `scripts/world-model.py:94` (`squads = org.get("squads") or []` → no teams), `:316-320` (writes without checking).
- **Failure scenario:** `org` is `{ kind = "none" }`. The snapshot gets `teams: []` but every unit still carries owner teams from the claims, so `python scripts/check-snapshot.py` fails it with 27 errors ("owner_team 'growth' is not in teams", ...). world-model still writes it to `<output_dir>/world-model-<today>.json` and exits 0. The skill says "if it fails, stop ... other skills must not read a bad snapshot", but the file is already the latest `world-model-*.json` in output_dir: `org-move.py` (`load_snapshot`, `:47-55`) and the next world-model run (`latest_previous`) read it without checking.
- **Should:** `--write` never leaves a snapshot that fails `check-snapshot.py` in output_dir; with `org` none it says "no data for org: the snapshot needs the teams" and writes nothing (exit 1).
- **Rule broken:** world-model SKILL definition of done ("check-snapshot passes"; "The snapshot is the interface"); `scripts/world-model.py:18-19` docstring ("passes scripts/check-snapshot.py").
- **Kind:** functional (contract / false pass downstream).
- **Fix:** before writing, run check-snapshot's `check(snap)` in process (`kit.load_script("check-snapshot").check(snap)`); if it returns errors, print them and exit 1 without writing. Also, when `org` has no data, raise `SourceError("no data for org: ...")` early in `build()`.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `check-snapshot`, `world-model`, `org-move`, `teams`, `none`; git log `world-model`, `snapshot`.
- **Fixed:** `build()` raises `SourceError("no data for org: the snapshot needs the teams")` when `org` has no data, and `--write` runs `check-snapshot.check()` in process first and writes nothing (exit 1, errors on stderr) if it fails.

### Areas swept, nothing found

- **Privacy of the four scripts' output:** risk-signals, manager-insights and security-findings print no person id, display name or customer field on the example data or with `none` keys; the three sample reports' Figures pass `claims-check.py`; the exec-brief-manager and risk-scan-leads samples pass `share-check.py --share leads`; the security-findings and ramp-tracker samples are refused by it (expected, private tier).
- **Key tiers:** every key manager-insights reads is internal or shareable (`docs/SOURCES.md`); risk-scan's leads version drops all three private keys it declares.
- **security-findings priority rule** (medium + unowned + untracked → P1) matches the docstring and the feature test.
- **manager-insights figures** re-derived by hand: 30-day window, escalations by team, rising clusters, quick wins, vendor notices, escalation share (matches flow-stats and `mock-data/README.md` for S18), on-call gaps.
- **ramp-tracker** goal statuses, "needed" parsing, the calendar match and on-time flag on the fixture; `none` plan and `none` todo for goals.
- **world-model** with each other key set to none: `check-snapshot` passes; an answer recorded correctly is carried forward and passes.

### Leads (not proven, or not lane C)

- risk-signals' window is `today - 90 days` inclusive (91 days) while manager-insights' 30-day window is `today - 29` (30 days); no doc fixes which "last N days" means. Needs a ruling, not a repro.
- manager-insights prints `None%` (and `null` at department level) for a team whose done tickets in the sprint have no story points; flow-stats prints 0 for the same case.
- ramp-tracker counts any "both"-many Done linked items, so G90-1 could read done with the headcount ask and the waiting item done but the Savings Plan open. Rubric call.
- ramp-tracker's calendar match counts a recurring series Marc declined (`my_response: declined`).
- Lane B: `team_data.load` treats `mcp` (`{"mcp": ...}`) and non-JSON command (`{"stdout": ...}`) placeholders as data (the HB-301 class).

## Batch 2 — the rest of ownership, then repo and CI

Area 2 (`world-model.py` conflicts, unowned units and roster drift; `org-move.py`) and
area 3 (`repo-standards.py`, `repo_rules.py`, `ci-usage.py`, `sonar-baseline.py`). The main
seam was the one the hunt brief named: run each script on a temp copy of a fixture with one
record changed, or with one key set to `none` / `docs`, and check the figure moves the way the
plan and `mock-data/README.md` define it. The planted figures on the unchanged fixtures are all
right (3 conflicts, 1 unowned, jo-reyes / sam-okafor drift, legacy-billing, every repo-standards
plant, waste 106, Windows premium $0.80); the bugs are in what happens around them.

Repros: `tests/bughunt/test_hb_c_ownership.py` (HB-308..314),
`tests/bughunt/test_hb_c_repo_ci.py` (HB-315..319). Every repro fails with `HELM_BUGHUNT=1`
for the reason stated and is skipped without it (`python tests/run-tests.py`: 22/22 passed;
`check-config.py --strict --quiet`: 0 errors, 0 warnings).

### Fix order

| # | Bug | Id | Model | Why this order |
|---|---|---|---|---|
| 1 | world-model: `repos.settings` none calls every repo gone | HB-308 | sonnet | Same shape as HB-300: one "has data" flag per key in `build()` |
| 2 | world-model: roster drift against a `none` roster or `none` claims | HB-309 | sonnet | Same flags as 1 |
| 3 | world-model: only a person's first claim is compared | HB-311 | sonnet | Same drift block as 2 |
| 4 | world-model: workstream conflicts are listed nowhere | HB-310 | opus | Needs the ruling below (where it is listed, how it is counted) |
| 5 | org-move: reads a snapshot check-snapshot rejects | HB-314 | sonnet | Do before 6: both touch `load_snapshot` / the before state |
| 6 | org-move: `--from` is ignored before the move | HB-312 | opus | The before state changes for disputed units; the E9 feature tests and the sample report must still pass |
| 7 | org-move: a `none` key reads as 0 | HB-313 | sonnet | After 6, so the before state is settled |
| 8 | repo-standards: a `none` key reads as "0 fails" / "no Sonar project" | HB-315 | sonnet | Independent |
| 9 | repo-standards: a glob branch filter reads as "release not scanned" | HB-316 | sonnet | Independent; one function |
| 10 | ci-usage: no usage rows crashes the table | HB-317 | sonnet | Before 11 (11's docs case reaches the same line) |
| 11 | ci-usage and sonar-baseline: a key with no data prints nothing or 0 | HB-318 | sonnet | Uses the HB-301 helper (`fact_tool.no_data`) |
| 12 | ci-usage: a run both superseded and a duplicate is wasted twice | HB-319 | sonnet | Independent |

### Known-bug check (run for every bug below)

Same known sources as batch 1 (`CHANGELOG.md`, `ROADMAP.md`, `tests/RESULTS.md`,
`tests/bughunt/REMEDIATION.md`, this file, `D:/helm/.untracked/bug-loop/backlog.md`, all three
lanes' `.untracked/bug-loop/ledger.md` and `backlog.md`, lane B's `tests/bughunt/REMEDIATION-b.md`,
the one `check-fixtures.py` warning), plus
`git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c --oneline -i --grep=<kw>` with
`world-model`, `org-move`, `repo-standards`, `ci-usage`, `sonar`, `roster`, `workstream`.
Only hits: CHANGELOG feature lines, ROADMAP's "`world-model` workstream diagram" (the optional
visual map, not conflicts), lane B's lead on `find_snapshot` sort order (a different file), and
batch 1's HB-307 and its sweep note "world-model with each other key set to none:
check-snapshot passes" (that checked the snapshot's shape, not the drift and stale lists). No
match was a report of the same fault. Keywords per bug are listed in each section.

---

### HB-308 · world-model: with `repos.settings` none, every claimed repo is reported as gone from the code host

- **Anchor:** `scripts/world-model.py:228-236` (`if rid not in settings_repos: stale.append(...)`); `settings = kit.load("repos.settings", cfg)` gives `{}` for a `none` key.
- **Failure scenario:** a config sets `repos.settings = { kind = "none" }` (no code-host export yet). `settings_repos` is empty, so every repo any claim names "isn't listed by the code host". `--fact world-model.stale-repo-claims` prints all ten repos, and the "Repo claims the code host doesn't list" table asks, for payments-api and eight other live repos, to "confirm the repo is archived or gone, then drop the claim from its source". A missing source becomes ten wrong action items.
- **Should:** the stale-claims fact reads `no data for repos.settings` and the table says the same; nothing is asked. The repo list built from the claims is still fine.
- **Rule broken:** `CLAUDE.md:57-58` (rule 4: "no data for <key>" and skip what depends on it); `docs/SOURCES.md:12`; `scripts/fact_tool.py:12-14` ("Never zero" — here, never a false list).
- **Kind:** functional (wrong output from a `none` key).
- **Fix:** in `build()`, note whether `repos.settings` has data. When it has none, set `stale_claims` to `None` (or keep it empty and record the key in a `no_data` extra), make `facts()` print `no data for repos.settings` for `world-model.stale-repo-claims`, and make `human()` print that line instead of the table. Each repo's `in_code_host` should then be `null`, not `false`. Why it works: "not in the list" only means "gone" when there is a list.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `stale_claims`, `stale repo`, `code host doesn't list`, `in_code_host`, `repos.settings`; git log `world-model`, `stale`.
- **Status:** fixed. `script_kit.load(key, cfg, missing)` records keys with no data; the snapshot carries them in the extra `no_data` field; with `repos.settings` missing, `in_code_host` is null, no stale claim is listed and the fact and table read `no data for repos.settings`.

### HB-309 · world-model: roster drift is computed against a `none` roster or `none` claims

- **Anchor:** `scripts/world-model.py:203-225` (`roster`, `claimed_people`, `drift`).
- **Failure scenario:** (a) `career.engineers = { kind = "none" }`: the roster is only the four leads, so every engineer named in a person claim (22 people, plus jo-reyes) is "in claims, not on roster", and `world-model.roster-drift` prints **23**. (b) `org.ownership-claims = { kind = "none" }`: there are no person claims, so the whole roster (27 people) is "on the roster, not in claims". The planted answer is 2 (jo-reyes, sam-okafor). A report built on either run lists most of the department as drift.
- **Should:** drift needs both sides. When `career.engineers` or `org.ownership-claims` has no data, the five drift facts (`roster-drift`, `claims-not-on-roster`, `roster-not-in-claims`, `team-mismatch`) read `no data for <the missing key>`, and the Roster drift table says so.
- **Rule broken:** `CLAUDE.md:57-58`; `docs/SOURCES.md:12`; `docs/SOURCES.md:663` (person claims are compared "with the HR roster (`career.engineers` plus the leads in `org`)" — with no roster there is nothing to compare).
- **Kind:** functional (wrong numbers from a `none` key).
- **Fix:** keep a flag for each of the two keys in `build()`. When either is missing, record it (e.g. `roster_drift = {"no_data": "<key>", ...empty lists}`), have `facts()` print `no data for <key>` for the drift facts, and `human()` print one line. `no_display_name` can stay (it already skips when `people.names` is empty). Why it works: drift is a comparison; with one side missing the answer is unknown, not "everyone".
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `roster drift`, `roster_drift`, `on_roster_not_in_claims`, `claimed_people`, `career.engineers`; git log `roster`, `world-model`.
- **Status:** fixed. `roster_drift.no_data` names the missing side; the four drift facts read `no data for <key>`; `no_display_name` still runs.

### HB-310 · world-model: a workstream two sources disagree on is listed nowhere

- **Anchor:** `scripts/world-model.py:238-246` (workstream owners); `UNIT_KINDS` at `:43` leaves workstreams out of units, so the conflict loop at `:165-195` never sees them.
- **Failure scenario:** add one claim to a temp copy of `org/ownership-claims.json`: workstream `unified-checkout`, owner `growth`, source `repo-page:unified-checkout` (team-topology already says `ledger`). The script sees the disagreement — the workstream's `owner_team` becomes `null` — but `conflicts` still has 3 entries, the Conflicts table doesn't show it, no one is named to ask, and `world-model.conflicts` stays 3. A workstream every claim leaves without an owner isn't in `unowned` either.
- **Should:** a workstream whose claims name different teams is listed as a conflict with its sources, the question and who to ask (the same shape as unit conflicts); one no claim gives an owner is listed as unowned. The written snapshot still passes `check-snapshot.py`.
- **Rule broken:** `plans/riva-todo-features.md:138` (N3 "lists **conflicts** between sources with who to ask"; the snapshot covers "people → teams → repos → workstreams → systems"); `.claude/skills/world-model/SKILL.md:37` (the Conflicts table holds "every conflict the script lists"); house rule "Every conflict names who to ask".
- **Kind:** functional (a kind of conflict silently missed).
- **Fix:** build the workstream question with the same `claimed` / `leads` / `newest` code units use (factor it into a helper). `check-snapshot.py` (lane A) requires every `conflicts[].unit` to be a unit id, so don't put workstreams in `conflicts`: add an extra field `workstream_conflicts` (unowned workstreams can go in the existing `unowned` extra as `workstream:<id>`), add a `world-model.workstream-conflicts` fact, and show them in the human Conflicts table. Why it works: the comparison already happens; this stops throwing its result away.
- **Ruling needed:** yes, ordinary — whether `world-model.conflicts` counts workstream conflicts. Pick: keep `world-model.conflicts` = unit conflicts (the 3 the sample report and feature test pin) and add the separate fact; the template's Conflicts table lists both. **Owner decision:** no (extra snapshot fields are already allowed: `world-model.py` docstring, "Extra fields").
- **Greps:** `workstream`, `ws_claims`, `workstream conflict`, `unowned`; git log `workstream`, `world-model`. ROADMAP's "workstream diagram" is the visual map, a different item.
- **Status:** fixed. Ruling taken as picked: `world-model.conflicts` stays the unit count (3 on the fixtures); a new extra field `workstream_conflicts` (same shape, `workstream` for `unit`, built by the shared `dispute()` helper) and facts `world-model.workstream-conflicts` / `-conflict-ids` carry the workstream ones, and the human Conflicts table lists units then workstreams. A workstream no claim gives an owner goes in `unowned` as `workstream:<id>`. The template, SKILL.md and the sample report (one more Figures row, value 0) say so. Recording an answer for a workstream is not supported (answers live on units; check-snapshot has no rule for workstreams) — a lead, not part of this fix.

### HB-311 · world-model: only a person's first claim is compared with the roster

- **Anchor:** `scripts/world-model.py:211-215` (`claimed_people.setdefault(c["unit"], c)`), used by `team_mismatch` at `:221-222`.
- **Failure scenario:** add one person claim to a temp copy of the claims: `devi-menon`, owner `platform`, source `CODEOWNERS:ci-pipeline:3`. The roster (and team-topology) put her in `ledger`. Only the first claim per person is kept, so `world-model.team-mismatch` prints **0** and the drift table shows nothing for her. Put the new claim first and it prints 1: the answer depends on claim order.
- **Should:** every person claim is compared; a claim whose team differs from the roster is a team mismatch, with that claim's source. `team-mismatch` prints 1.
- **Rule broken:** `docs/SOURCES.md:663` ("`person` claims say which team a person is in; compare them with the HR roster"); `.claude/skills/world-model/SKILL.md:39` (Roster drift includes "team mismatches").
- **Kind:** functional (missed drift).
- **Fix:** keep every claim per person (`claimed_people.setdefault(pid, []).append(c)`); `in_claims_not_on_roster` lists the person once (with all sources); `team_mismatch` gets a row for each claim whose team differs from the roster team.
- **Ruling needed:** yes, ordinary — count `world-model.team-mismatch` as people or as rows. Pick people, so one person isn't counted twice in `roster-drift`; say so in the docstring. **Owner decision:** no.
- **Greps:** `team_mismatch`, `team mismatch`, `claimed_people`, `person claim`, `setdefault`; git log `roster`, `mismatch`.
- **Status:** fixed. Ruling taken as picked: `team-mismatch` (and its share of `roster-drift`) counts people; `team_mismatch` has one row per differing claim, so each source is shown.

### HB-312 · org-move: `--from` is ignored when counting the state before the move

- **Anchor:** `scripts/org-move.py:164-169` (`owner_before` from the service map plus the snapshot; `mod_before` from `code.activity` only); `:180` (`current = u.get("owner_team") or frm` is used only for the people checks).
- **Failure scenario:** experimentation-platform is a planted conflict (growth vs platform); the service map says growth. Marc says platform owns it today and asks for the move to growth: `--unit system:experimentation-platform --to growth --from platform`. The before state still counts the service as growth's, so `platform.serves` is 6 before and 6 after: the move shows no change for Platform. The reverse move (`--to platform --from growth`) shows 6 → 8. Same for a path: `--unit path:mobile-app/sdk/analytics/ --to mobile --from growth` gives `mobile.co-change-out` 12 → 12, where it should be 0 → 12 (growth owns both ends of the 12-commit pair before the move), because `mod_before` takes the owner from `code.activity`, not from `--from` or the snapshot. The result depends on which team the service map or code.activity happens to name — the "guess" the docstring says a disputed move must not be costed from.
- **Should:** before the move, the moved unit belongs to `current` (the snapshot's owner, else `--from`): `owner_before[<system>] = current`, and each moved module's `mod_before[...] = current`. Then `--from platform --to growth` shows platform 8 → 6, and the path case 0 → 12.
- **Rule broken:** `scripts/org-move.py:10-14` docstring ("A unit whose owner is in dispute needs --from ... the move can't be costed from a guess"); `.claude/skills/org-design/SKILL.md:63` and `:178`.
- **Kind:** functional (wrong numbers).
- **Fix:** find `u`, `current` and the moved modules before `before = team_state(...)`; set the moved unit's before-owner to `current` in `owner_before` / `mod_before` (and count it in `current`'s `units` before); then build both states. Facts asked without `--unit` don't change. Check `tests/features/test_e9_org_design.py` and `tests/baseline/org-design-move.md` still pass (payment-intents-api is undisputed, so its numbers don't move).
- **Ruling needed:** no (the docstring says what `--from` means). **Owner decision:** no.
- **Greps:** `org-move`, `--from`, `owner_before`, `mod_before`, `disputed`; git log `org-move`, `org-design`.
- **Status:** fixed. `analyse()` settles the unit and `current` before counting either state; before the move the system's service-map owner, the unit's own modules in `code.activity` (repo prefix or path) and its snapshot unit are `current`'s. Ruling (ordinary): modules named with `--modules` keep their `code.activity` owner before the move, since they are extra code that moves with a system and may not be the current owner's; only the unit's own modules are re-owned. `--from platform --to growth` now gives platform serves 8 → 6 (the mirror of 6 → 8), the path case 0 → 12; the no-`--unit` facts, the payment-intents-api sample report (claims-check 15 ok) and the E9 tests are unchanged.

### HB-313 · org-move: a `none` key reads as 0 (net sprints, teams waited on, co-change)

- **Anchor:** `scripts/org-move.py:153-158` (`kit.load` gives `{}`); `:118-123` (`net_feature_sprints` defaults to 0); `:74-88` (no services → waits 0); `:103-116` (no modules → co-change 0).
- **Failure scenario:** `planning.capacity = { kind = "none" }`: `--unit system:payment-intents-api --to platform --fact platform.net-sprints.after` prints **0** (the sample report's row is 15). `architecture.service-map` none: `growth.waits-on.before` prints **0**, `misplaced.before` 0. `code.activity` none: `mobile.co-change-out.before` prints **0**. Each would be a passing Check (claims-check compares with the script) for a number that means "no data". With `knowledge.ownership` none the holder facts vanish, so their Checks exit 1 "no fact".
- **Should:** every fact that depends on a key with no data reads `no data for <key>`: net-sprints for `planning.capacity`; waits-on, dependencies, serves, high-friction-in/out and misplaced for `architecture.service-map`; co-change-out for `code.activity`; `holders.*` for `knowledge.ownership`. Facts from other keys still compute.
- **Rule broken:** `CLAUDE.md:57-58`; `docs/SOURCES.md:12`; `scripts/fact_tool.py:12-14` ("Never zero"). The HB-300 class in another script.
- **Kind:** functional (false figures from a `none` key).
- **Fix:** in `analyse()`, record which of the five keys have no data (`fact_tool.no_data` on the raw `kit.ls.load`, as HB-301). In `facts()`, map each metric to the key it depends on and print `no data for <key>` for its `.before`, `.after` and `.change`; same for `holders.*`. In `human()`, show "no data" in those columns.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `org-move`, `net_feature_sprints`, `none source`, `no data`, `planning.capacity`; git log `org-move`, `no data`.
- **Status:** fixed. `DEPENDS` maps each metric to its key; every `.before` / `.after` / `.change` fact of a metric whose key has no data reads `no data for <key>`, and `holders.*` do for a system move with `knowledge.ownership` missing. The human output adds one "not counted" line per key. `engineers`, `headcount` and `cost` fall back to `org`, so they are unchanged.

### HB-314 · org-move reads a snapshot that check-snapshot rejects

- **Anchor:** `scripts/org-move.py:47-57` (`load_snapshot` reads the latest `world-model-*.json` with no check).
- **Failure scenario:** Marc settles a conflict by editing `owner_team` on the unit instead of adding the `answer` block the skill's `answer` mode shows him (an easy slip: the field is right there). `check-snapshot.py` rejects the file ("claims disagree (growth, platform), so owner_team must be null"). `org-move.py --unit system:experimentation-platform --to platform` still uses it: exit 0, "move ... growth -> platform", a full cost table for a disputed unit with no `--from` and no answer.
- **Should:** org-move runs check-snapshot's `check()` on the snapshot it loads (from `output_dir` or `--snapshot`); on errors it exits 1, names the file and the first error, and suggests re-running `world-model --write` or passing `--from`.
- **Rule broken:** `.claude/skills/world-model/SKILL.md:68` ("other skills must not read a bad snapshot"); `.claude/skills/org-design/SKILL.md:178` ("A unit the world-model snapshot has in dispute is costed only after its owner is named").
- **Kind:** functional (a guard other skills rely on is skipped).
- **Fix:** in `load_snapshot`, after `json.loads`, call `kit.load_script("check-snapshot").check(snap)` and raise `MoveError(f"{shown}: fails check-snapshot: {errors[0]} ...")` when it returns errors. world-model already runs the same check before `--write` (HB-307's fix).
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `check-snapshot`, `load_snapshot`, `bad snapshot`, `org-move`, `hand edit`; git log `snapshot`, `org-move`. Batch 1 left this as a lead in `backlog.md`; this is its proof.
- **Status:** fixed. `read_snapshot` runs `check-snapshot.check()` on a file from `output_dir` or `--snapshot`; on errors it raises `MoveError` naming the file and the first error. The in-memory rebuild is not re-checked (world-model builds it to the rule).

### HB-315 · repo-standards: a `none` key reads as "0 repos, 0 fails" or "no Sonar project"

- **Anchor:** `scripts/repo-standards.py:76-78` (`kit.load` gives `{}`); `:104-106` (`put("gate-can-fail", "n.a.", "no Sonar project")`).
- **Failure scenario:** (a) `repos.settings = { kind = "none" }`: the scorecard has 0 repos and `--fact repo-standards.fails` prints **0** — a clean scorecard. With `--save` it saves that empty card, so the next real run lists every repo as "added". (b) `quality.sonar = { kind = "none" }`: every repo's gate-can-fail and scanner-current read "n.a. — no Sonar project", so the planted dead condition on growth-web vanishes and `repo-standards.gate-can-fail.fails` prints **0**. The output's "No data" line mentions neither key.
- **Should:** (a) every fact reads `no data for repos.settings`, and `--save` writes nothing; (b) gate-can-fail and scanner-current read "n.a." with detail `no data for quality.sonar`, their `.fails` / `.failing` facts and `newest-scanner` read `no data for quality.sonar`, and `card["no_data"]` lists the key. Treat a `ci.usage` loader placeholder the same way (today only `none` is caught, at `:78`).
- **Rule broken:** `CLAUDE.md:57-58`; `docs/SOURCES.md:12`; `.claude/skills/repo-standards/SKILL.md:79` ("n.a. is not pass ... and the report says so" — it must say the right reason).
- **Kind:** functional (false all-clear).
- **Fix:** test each key with `fact_tool.no_data` on the raw load (as HB-301). For `repos.settings` with no data, return a card marked no-data, make `facts()` print `no data for repos.settings` for every fact, and skip `--save`. For `quality.sonar`, use the "no data for quality.sonar" detail and fact values. Use the same test for `ci.usage` instead of `kit.is_none`.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `repo-standards`, `no Sonar project`, `no_data`, `is_none`, `0 repos`; git log `repo-standards`, `no data`.
- **Status:** fixed. `score()` records keys with no data in `card["no_data"]` (via `script_kit.load(..., missing)`, which also catches loader placeholders, so `ci.usage` no longer relies on `kit.is_none`). `repos.settings` missing: every fact reads `no data for repos.settings`, the human output says nothing was scored, and `--save` saves nothing (stderr says so, exit 0). `quality.sonar` missing: gate-can-fail / scanner-current are n.a. `no data for quality.sonar`, and their facts and `newest-scanner` say so.

### HB-316 · repo-standards: a glob branch filter (`release/**`) reads as "release branch not scanned"

- **Anchor:** `scripts/repo-standards.py:71-72` (`branch_on`: `pattern in branches`, an exact string match), used at `:101`.
- **Failure scenario:** on a temp copy of `repos/settings.json`, set mobile-app's sonar workflow `branches` to `["main", "release/**"]` — the usual GitHub filter for every branch under `release/`. `repo-standards.release-scanned.failing` goes from `settlement-engine` to `mobile-app, settlement-engine`: mobile-app fails although its release line is scanned, and the proposal tells Mobile to add a branch that is already covered. Since "the script scores; the skill explains ... leave it failing", the report can't correct the false fail.
- **Should:** a protected branch pattern counts as scanned when a sonar workflow's branch filter matches it as a glob (`release/**` and `**` cover `release/*`; `release/*` covers itself). Only settlement-engine fails.
- **Rule broken:** `docs/SOURCES.md:832` ("the push branches the workflow runs on; a protected branch no scan workflow runs on is not scanned" — a `release/**` workflow does run on it); `.claude/skills/repo-standards/SKILL.md:78`.
- **Kind:** functional (false fail on valid input).
- **Fix:** in `branch_on`, return true when a filter equals the pattern or matches it as a GitHub glob: turn the filter into a regex (`**` → `.*`, `*` → `[^/]*`, everything else escaped) and `re.fullmatch` it against the protected pattern taken literally. Keep a workflow with no `branches` as "not scanned" (today's behaviour; see the lead below).
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `release-scanned`, `branch_on`, `release/\*`, `branches`, `glob`; git log `repo-standards`, `release`.
- **Status:** fixed. `branch_on` matches a filter as a GitHub glob (`**` any, `*` any but `/`). The protected pattern counts as covered only when the pattern itself and a branch its wildcards stand for both match, so `release/**` and `**` cover `release/*`, while `release/*` does not cover `release/**` and `release/v*` does not cover `release/*`. A workflow with no `branches` filter still counts as not scanned (the lead stays open).

### HB-317 · ci-usage: no usage rows crashes the table with an IndexError

- **Anchor:** `scripts/ci-usage.py:164` (`a['period'][0]` when `period` is `[]`, which `analyse()` sets at `:118` when there are no rows).
- **Failure scenario:** `ci.usage` points at a valid file with `"usage": []` (a month with no billing rows yet, or a new org). `python scripts/ci-usage.py` prints a traceback ending `IndexError: list index out of range`. The same line crashes for a `docs` source (HB-318), because `kit.load` gives `{}`.
- **Should:** exit 0; the header says there are no usage rows and the tables are empty. `--json` and `--fact` already work.
- **Rule broken:** runbook class "false fail or crash on valid input (empty lists)"; `scripts/fact_tool.py:5-8` (the human table is one of the three outputs every figure script gives).
- **Kind:** non-functional (operability: a traceback instead of a message), and functional (the default output can't be produced).
- **Fix:** in `human()`, build the header from `a['period']` only when it is non-empty (`f"{p[0]} to {p[-1]}" if p else "no usage rows"`).
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `ci-usage`, `period[0]`, `IndexError`, `empty usage`, `traceback`; git log `ci-usage`, `traceback`.
- **Status:** fixed. The header reads `CI minutes (no usage rows): 0 min, $0.00` when there are no rows; exit 0.

### HB-318 · ci-usage and sonar-baseline: a key with no data prints an empty fact (exit 1) or 0

- **Anchor:** `scripts/ci-usage.py:192-194` (`if kit.is_none("ci.usage")`: prints `""` to stderr for `--fact` and exits 1); `:38` (`repos.settings` with no data gives no patterns); `scripts/sonar-baseline.py:116-118` (the same `is_none` guard) and `:27`.
- **Failure scenario:** (a) `ci.usage = { kind = "none" }`: `--fact ci.waste-minutes` prints nothing and exits 1, so a finops report can't carry `no data for ci.usage` with a passing Check. (b) `ci.usage` as a `docs` source: `kit.is_none` is false, `kit.load` gives `{}`, and `--fact ci.waste-minutes` prints **0**, exit 0 — "no CI waste". (c) `repos.settings` none: `ci.minutes-saved` prints **44** instead of 100, because the no-cancel-in-progress saving (and the Windows and full-history patterns) silently drop out. (d) `quality.sonar` none: `--fact sonar.new-code-below` prints nothing, exit 1. (e) `quality.sonar` as `docs`: **0** ("no repo below its coverage bar").
- **Should:** exit 0; every fact that depends on the missing key reads `no data for <key>`: all `ci.*` facts for `ci.usage`; `ci.minutes-saved`, `ci.cost-saved`, `ci.patterns`, `ci.waste-left-after-fixes` and the `ci.saved.*` facts for `repos.settings`; all `sonar.*` / `mutation.*` facts for `quality.sonar`.
- **Rule broken:** `CLAUDE.md:57-58`; `docs/SOURCES.md:12`; `scripts/fact_tool.py:12-14` ("not an error: the script reports 'no data for <key>' ... Never zero"); HB-301 / HB-302's ruling (exit 0, "no data for <key>").
- **Kind:** functional (false all-clear) and non-functional (operability: empty output, exit 1).
- **Fix:** replace the `kit.is_none` guards with `fact_tool.no_data(kit.ls.load(key, cfg))` (true for `none` and for loader placeholders). With no data, `--fact <id>` prints `no data for <key>` and exits 0; the human and `--json` outputs say the same. In ci-usage, carry a flag for `repos.settings` and print `no data for repos.settings` for the facts listed above.
- **Ruling needed:** no (HB-301's ruling applies). **Owner decision:** no.
- **Greps:** `is_none`, `ci-usage`, `sonar-baseline`, `no data for ci.usage`, `no data for quality.sonar`, `placeholder`; git log `ci-usage`, `sonar`, `no data`.
- **Status:** fixed. Both scripts drop the `kit.is_none` guard and use `script_kit.load(..., missing)` (none, missing, or a loader placeholder). ci-usage: with `ci.usage` missing every `ci.*` fact (including per-repo ids it can't list) reads `no data for ci.usage`, exit 0, the human output is that one line and `--json` is `{as_of: null, no_data: [...]}`; with `repos.settings` missing `ci.minutes-saved`, `ci.cost-saved`, `ci.patterns`, `ci.waste-left-after-fixes` and `ci.saved.*` read `no data for repos.settings`. sonar-baseline: every `sonar.*` / `mutation.*` fact reads `no data for quality.sonar`, exit 0.

### HB-319 · ci-usage: a run that is both superseded and a duplicate is counted as waste twice

- **Anchor:** `scripts/ci-usage.py:62-63` (two independent lists), `:126` (`waste_minutes = sup_minutes + dup_minutes`), `:132` (`waste_left_after_fixes`).
- **Failure scenario:** on a temp copy of `ci/usage.json`, mark the first duplicate `pr-checks.yml` run (11 minutes, `duplicate_of: run:700101`) as also `cancelled_superseded` — a duplicate run a newer push overtook, which happens whenever both workflows run on every push. No minute was added, yet `ci.waste-minutes` goes 106 → **117** and `ci.waste-left-after-fixes` 6 → **17**: the same 11 minutes are waste twice, and after the duplicate workflow is dropped, 11 "waste minutes stay" on a run that no longer exists. Waste can exceed the minutes actually spent.
- **Should:** each run's minutes count once: waste = minutes of runs that are superseded **or** duplicates (106 here); the waste left after fixes leaves out runs the duplicate fix removes (6 here). The planted 106 on the real fixture doesn't change (no run there is both).
- **Rule broken:** `scripts/ci-usage.py:10-11` and `mock-data/README.md:181` ("minutes of superseded runs + minutes of duplicate runs") — a minute can't be wasted twice; plan E17 (`plans/riva-todo-features.md:121`, "Waste estimate recomputed by script from fixture run data").
- **Kind:** functional (wrong numbers).
- **Fix:** `wasted = [r for r in runs if r.get("cancelled_superseded") or r.get("duplicate_of")]`, summed once for `waste_minutes` / `waste_cost`; keep the superseded and duplicate breakdowns as they are; compute `waste_left_after_fixes` (and `saved_cancel`) over superseded runs that are not duplicates, so `minutes_saved` doesn't count them twice either.
- **Ruling needed:** yes, ordinary — "superseded + duplicates" as a sum of two lists, or minutes wasted once. Pick once: a minute is spent once, and the README's 106 is unchanged. **Owner decision:** no.
- **Greps:** `waste`, `superseded`, `duplicate_of`, `double count`, `waste_left`; git log `ci-usage`, `waste`.
- **Status:** fixed. Ruling taken as picked: a minute is wasted once. `waste_minutes` / `waste_cost` sum the runs that are superseded or duplicates; the cancel saving (and so `waste_left_after_fixes` and `minutes_saved`) leaves out superseded runs that are duplicates, since dropping the duplicate saves them. The superseded and duplicate breakdowns are unchanged; the human line notes minutes in runs that are both. The fixture has no run that is both (34 runs checked), so the planted 106, the README row, `tests/baseline/finops-review-ci.md` and `test_e17_finops_review.py` stay as they are.

### Areas swept, nothing found

- **Planted figures on the unchanged fixtures:** world-model's 3 conflicts (with sources and who to ask), 1 unowned (checkout-flow, with consumers), jo-reyes / sam-okafor drift, the legacy-billing stale claim; every `repos.settings` / `quality.sonar` plant in repo-standards; ci-usage waste 106 = 62 + 44, total 485 / $11.04, Windows premium $0.80; sonar-baseline mutation status per team.
- **Perturbations that moved as defined:** a team-topology claim on settlement-engine changed to platform (conflicts 3 → 4, owned units 16 → 15); growth-web removed from `repos.settings` (it becomes a stale claim); a superseded growth-web run +5 minutes (waste 106 → 111); growth-web's `new_coverage lt 0` → `lt 70` (gate-can-fail fails 0, coverage bar 70).
- **`repo_rules.condition_can_fail`** on edge thresholds (rating `gt 5` / `lt 1` / `gt 3`, percent `lt 0` / `gt 100`, hotspots `lt 100`) and `version_tuple` ordering (5.0.10 > 5.0.9): right.
- **repo-standards `--previous`:** a changed status shows as one change; an unreadable previous file exits 1 with its name.
- **org-move:** the undisputed payment-intents-api move and its sample report (claims-check: 15 ok); a people move keeps the department cost (670000 before and after); `--from` that contradicts a settled owner is refused.

### Leads (not proven, or not lane C)

- org-move `--people devi-menon,devi-menon` moves the same person twice (Platform engineers 6 → 7). Input validation; small.
- world-model's `latest_previous` and org-move's `load_snapshot` pick the snapshot by file-name sort, so one dated after the config's `today` (from a run under another config sharing the `output_dir`) wins. Needs a ruling on what "latest" means.
- repo-standards: a sonar workflow with no `branches` filter (GitHub runs it on every push) counts as not scanning release branches. Whether "no filter" means "all" or "unknown" needs a ruling.
- ci-usage `by_workflow` keys by repo/workflow, so a matrix workflow with two usage rows (e.g. linux and macOS SKUs) keeps only the last row in that table, and `rate_for` takes the first. No fixture has one.
- Lane B: `scripts/team_data.py:129` `find_snapshot` uses `rglob("*world-model*.json")`, so a snapshot anywhere under `output_dir` (a scratch copy in a subfolder) is used, and it isn't run through check-snapshot. Failing input: a world-model snapshot that fails check-snapshot at `<output_dir>/sub/world-model-2026-09-01.json`; on the example config `tests/features/test_e7_knowledge_map.py::test_conflict_from_the_claims` and `test_e21_tech_debt.py::test_from_claims_with_the_conflict_named` then fail (seen during this hunt with a scratch file under `.untracked/bug-loop/scratch/`).
