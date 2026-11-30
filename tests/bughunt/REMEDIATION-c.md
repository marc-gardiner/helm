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

## Batch 3 — governance, then strategy and backlog

Area 4 (`decision-status.py`, `principles-gate.py`, `charter-check.py`, `release-readiness.py`)
and area 5 (`backlog-health.py`, `okr-scorecard.py`, `ai-adoption.py`, `code-pain-match.py`),
plus one batch-2 lead (ci-usage on a matrix workflow). The planted figures on the unchanged
fixtures are all right (NOI-003 stale at 112 days, DEC-004 breaks P3, the auth-v2-cutover
go/no-go and rollback GAPs, the GRW-315/316 pair, PLT-208 in revalidate, every OKR score).
The finds are in two places. First, the four governance scripts load sources through
`load-source.py` themselves and never got the HB-301 helper, so a `docs` or `mcp` key reads as
an empty list. That matters more here than elsewhere: the fixtures' own `source` fields say the
real decision records and principles are Markdown files, and a real `work.tickets` is a Jira MCP.
Second, the two gates (principles-gate, charter-check) pass several planted faults.

Repros: `tests/bughunt/test_hb_c_governance.py` (HB-320..325),
`tests/bughunt/test_hb_c_strategy.py` (HB-326..329). Every repro fails with `HELM_BUGHUNT=1`
for the reason stated and is skipped without it (`python tests/run-tests.py`: 22/22 passed;
`check-config.py --strict --quiet`: 0 errors, 0 warnings).

### Fix order

| # | Bug | Id | Model | Why this order |
|---|---|---|---|---|
| 1 | decision-status, release-readiness: a docs/mcp key reads as empty; a none work.tickets stops the script | HB-320 | sonnet | Same shape as HB-301/302: use `fact_tool.no_data` per key |
| 2 | principles-gate: no data for decisions skips the logged-break check silently; docs principles is a false FAIL | HB-321 | sonnet | Same helper as 1; charter-check calls the same `load_inputs` |
| 3 | principles-gate: a Decision record id the log doesn't have turns the check off | HB-322 | sonnet | After 2 (same check) |
| 4 | principles-gate: "TBD." / "**TBD**" / a backticked placeholder / "TODO:" pass as answers | HB-323 | sonnet | One regex and one clean-up step |
| 5 | charter-check: "GAP (...)", "TBD.", "unowned.", "all four squads" pass as owners | HB-324 | opus | Needs the ruling below (what "all" covers); reuses 4's clean-up |
| 6 | release-readiness: empty or null evidence / skip reason counts | HB-325 | sonnet | After 1 (same file) |
| 7 | backlog-health: no data for decisions is never said | HB-326 | sonnet | Independent |
| 8 | backlog-health: three alike tickets count twice and merge in a chain | HB-327 | opus | Needs the ruling below (how a group merges) |
| 9 | backlog-health, okr-scorecard, ai-adoption: with the key none most fact ids exit 1 | HB-328 | sonnet | After 7 (same no-data branch in backlog-health) |
| 10 | ci-usage: a matrix workflow costs every run at the first row's SKU | HB-329 | sonnet | Independent; `repo_rules.rate_for` and one table |

### Known-bug check (run for every bug below)

Same known sources as batches 1 and 2 (`CHANGELOG.md`, `ROADMAP.md`, `tests/RESULTS.md`,
`tests/bughunt/REMEDIATION.md`, this file, `D:/helm/.untracked/bug-loop/backlog.md`, all three
lanes' `.untracked/bug-loop/ledger.md` and `backlog.md`, lane A's `REMEDIATION-a.md`, lane B's
`REMEDIATION-b.md`, the one `check-fixtures.py` warning), grepped for `decision-status`,
`release-readiness`, `principles-gate`, `charter-check`, `backlog-health`, `okr-scorecard`,
`ai-adoption`, `code-pain`, `rate_for`, `by_workflow`, `matrix`, `TBD`, `placeholder`, `GAP`,
`auto-close`, `duplicate pair`, `skipped_reason`, `evidence`, `Decision record`, `unknown fact`,
`decision_links`, `PLACEHOLDER`, `NO_OWNER`, `need(`; plus
`git log fix/bug-loop-a fix/bug-loop-b fix/bug-loop-c --oneline -i --grep=<kw>` with
`decision-status`, `release-readiness`, `principles`, `charter`, `backlog`, `okr`, `ai-adoption`,
`code-pain`, `ci-usage`, `placeholder`, `rate_for`, `matrix`, `duplicate`, `evidence`.
Hits: CHANGELOG feature lines and feature commits; ROADMAP's "A source key for pull-request
activity" (PR links are "no data"; none of these bugs is about PR links); HB-301 / HB-302 /
HB-318 (the same "no data" class, fixed in other scripts only: HB-301's anchor list is
fact_tool, risk-signals, security-findings, ramp-tracker, manager-insights and script_kit;
HB-318's is ci-usage and sonar-baseline); lane B's REMEDIATION-b "unknown fact" note
(flow-stats `--against`, a different script); and this file's batch-2 lead on `by_workflow` /
`rate_for` (HB-329 proves it). No match was a report of the same fault. Keywords per bug are
listed in each section.

---

### HB-320 · decision-status and release-readiness: a docs or mcp key reads as an empty list; a none work.tickets stops the whole script

- **Anchor:** `scripts/decision-status.py:53-56` (`need()` only checks `none`), `:109-110`; `scripts/release-readiness.py:69-72`, `:221-223`.
- **What the code does:** `need()` raises "no data for <key>" when the loader returns `{"none": true}` and lets anything else through. For a `docs` source, a Markdown `file` or an `mcp` source the loader returns a placeholder dict (`{"files": [...], "note": "not JSON ..."}` or `{"mcp": ...}`), which passes, and `.get("decisions") or []` gives an empty list.
- **Failure scenario:** (a) `decisions` as a docs source (the fixture's own `source` fields are `decisions/DEC-001.md:1`, so the real log is Markdown): `--fact decisions.in-flight` prints **0**, exit 0 — nothing in flight, nothing stale. (b) `work.tickets` as an mcp source (the plan's Jira): no ticket is found, so every in-flight record has no activity and `decisions.stale-ids` prints **NOI-002, NOI-003** — NOI-002 (active 8 days ago) is reported stale. (c) `release.checklists` as docs: `release.gaps.go-no-go` and `release.gaps.rollback` print **0** — the planted auth-v2-cutover GAPs vanish. (d) `work.tickets` mcp: `--freeze 2026-09-01 2026-09-30 --fact freeze.risky` prints **0** (it is 4). (e) `work.tickets` none: both scripts exit 1 "no data for work.tickets", so `decisions.breaks-principle-ids` (DEC-004) and `release.auth-v2-cutover.go-no-go` (GAP), which don't read tickets at all, can't be cited — the project-charter sample report cites the second.
- **Should:** a key the script can't read gives `no data for <key>` for the facts that depend on it, exit 0; facts from other keys still print. decision-status: decisions missing → every `decisions.*` fact; tickets missing → `decisions.stale`, `stale-ids`, `idle-days.*`, `last-activity.*`. release-readiness: checklists missing → every `release.*` fact; tickets missing → `freeze.*` and the `rollout.*` ticket counts.
- **Rule broken:** `CLAUDE.md:57-58` (rule 4: say "no data for <key>" and skip what depends on it); `docs/SOURCES.md:12`; HB-301 and HB-302's ruling ("no data for <key>", exit 0; a missing second key doesn't stop the first).
- **Kind:** functional (false all-clear, a false stale flag) and non-functional (a valid config exits 1).
- **Fix:** replace each `need()` with `fact_tool.no_data(data)` (import `fact_tool` as the other lane C scripts do). Keep a `missing` list; in `facts()` put `no data for <key>` on every fact that depends on a missing key, as listed above. In decision-status, `reconcile()` with no tickets must leave idle / last activity / stale unknown, not "no ticket, so stale". In release-readiness, `assess_release` never reads tickets, so run it as now and only skip the freeze and rollout ticket counts. The human table prints the "no data" line. Why it works: the placeholder is no longer mistaken for an empty list, and a missing key blanks only the figures that need it.
- **Ruling needed:** no (HB-301 / HB-302 apply). **Owner decision:** no.
- **Greps:** `decision-status`, `release-readiness`, `need(`, `no data for work.tickets`, `no data for decisions`, `placeholder`; git log `decision-status`, `release-readiness`, `no data`.
- **Status:** fixed. `need()` removed from both scripts; keys are tested with `fact_tool.no_data` (none, missing, or a loader placeholder). decision-status: `decisions` missing makes every `decisions.*` fact (per-record ids too) `no data for decisions`; `work.tickets` missing leaves last activity, idle days and stale unknown (`reconcile(..., tickets=None)`) and `decisions.stale`, `stale-ids`, `idle-days.*`, `last-activity.*` read `no data for work.tickets`, while in-flight, no-owner and breaks still print. release-readiness: `release.checklists` missing makes every `release.*`, `freeze.*` and `rollout.*` fact `no data for release.checklists`; `work.tickets` missing makes `freeze.items/done/risky/not-started/risky-ids` and `rollout.<v>.tickets-done` `no data for work.tickets` (`freeze.releases` and the checklist facts still print). Both add a `no_data` list to `--json` and a line to the human output. Exit 0 throughout.

### HB-321 · principles-gate: with no data for `decisions` the logged-break check is skipped and the draft passes; a docs `principles` is a false FAIL

- **Anchor:** `scripts/principles-gate.py:136-143` (`load_inputs`: `decisions = [] if ... dec.get("none") else dec.get("decisions") or []`; `principles` only checked for `none`). Also reached from `scripts/charter-check.py:149`.
- **What the code does:** check 4 ("every principle a decision record this draft is about breaks is in the Breaks line") looks the record up in `decisions`. When `decisions` is none, or a docs / Markdown placeholder, the list is empty, so check 4 runs on nothing and says nothing.
- **Failure scenario:** take the sample draft `tests/baseline/architecture-decision-draft.md` (DEC-004) and hide its break (`| P3 | upholds |`, `- **Breaks:** none`). On the example config the gate fails it ("DEC-004 breaks P3 in `decisions`"). With `decisions = { kind = "none" }` or a docs source it prints `PASS`, exit 0, with no word that the check didn't run; the skill then reports the draft as gated. Separately, with `principles` as a docs source (the fixture's `source` is `engineering-principles.md`), the gate prints FAIL ("table names 'P5', which is not a principle", "the Breaks line names no principle id"), exit 1, instead of the documented exit 2 "no data for principles" — and a draft with an empty table and "Breaks: none" would PASS with no initiative test checked.
- **Should:** `decisions` with no data → the output says `no data for decisions` (the logged-break check is skipped, and says so; `--json` carries it). `principles` with no data (none or a placeholder) → exit 2, `principles-gate: no data for principles`.
- **Rule broken:** the script's docstring (`:12-15`, rule 4; `:20-21`, "2 when `principles` has no data"); `CLAUDE.md:57-58`; `.claude/skills/architecture-decision/SKILL.md:57, 120` ("never drop a break to make it pass"; "a hidden break is not [the right call]").
- **Kind:** functional (a checker passes a planted fault; a false fail).
- **Fix:** in `load_inputs`, test both keys with `fact_tool.no_data`. Raise for `principles` as now (exit 2). For `decisions`, return a flag; `gate()` puts `no_data: ["decisions"]` in its result and `main()` prints `  no data for decisions: the logged-break check was not run` above PASS/FAIL. charter-check prints the same line (it calls `pg.gate`). Why it works: the gate stops reading "no list" as "no breaks logged".
- **Ruling needed:** yes, ordinary — pass with a note, or fail, when `decisions` has no data. Pick pass with the note: rule 4 says skip and say so. **Owner decision:** no.
- **Greps:** `principles-gate`, `load_inputs`, `logged`, `no data for principles`, `no data for decisions`; git log `principles`, `charter`.
- **Status:** fixed. Ruling taken as picked (pass with a note: rule 4 says skip and say so). `load_inputs` tests both keys with `fact_tool.no_data`: `principles` with no data (none or a placeholder) raises, so exit 2 `no data for principles`; `decisions` with no data comes back as None, `gate()` skips check 4 and returns `no_data: ["decisions"]`, and both principles-gate and charter-check print `no data for decisions: the logged-break check (a break the decision record logs) was not run` above PASS/FAIL. The architecture-decision SKILL.md tells the report to say so.

### HB-322 · principles-gate: a Decision record id the log doesn't have (a typo, lower case) turns the logged-break check off

- **Anchor:** `scripts/principles-gate.py:73-85` (`ids_in` keeps only tokens that are exact ids in `decisions`; `subject_decisions`).
- **What the code does:** it finds the record a draft is about by matching tokens in the title and on the `**Decision record:**` line against the log's ids, exactly. A token that isn't an exact id is dropped with no message.
- **Failure scenario:** the hidden-break DEC-004 draft, with the id taken out of the title and the line written `- **Decision record:** DEC-04` (a typo) or `dec-004` (lower case). No record matches, check 4 doesn't run, and the gate prints PASS, exit 0 — the P3 break the log records is hidden again.
- **Should:** an id-shaped token on the `**Decision record:**` line that isn't in `decisions` is a FAIL ("the draft names DEC-04 as its decision record, which is not in `decisions`"); ids match case-insensitively, so `dec-004` finds DEC-004 and check 4 fails the hidden break. `none` on that line is fine.
- **Rule broken:** docstring `:12-15` (rule 4); `templates/adr.md` Principles check note ("always includes a break the `decisions` record logs"); `.claude/skills/architecture-decision/SKILL.md:55-57`.
- **Kind:** functional (a checker passes a planted fault).
- **Fix:** in `subject_decisions`, read the id-shaped tokens (`[A-Za-z]+-?\d+`) on the `**Decision record:**` line and upper-case them; known ones are subjects, unknown ones are returned separately and `gate()` adds a problem for each. Match the title case-insensitively too, but don't flag unknown ids there (titles hold other ids, like ADR numbers). Why it works: the line meant to name the record can no longer silently name nothing.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `Decision record`, `subject_decisions`, `ids_in`, `typo`; git log `principles`.
- **Status:** fixed. `subject_decisions` returns (subjects, unknown): ids match the log in any case (title and Decision record line); an id-shaped token (`\b[A-Za-z]{2,}-\d+\b`) on the `**Decision record:**` line that is not in `decisions` is a FAIL "the draft names DEC-04 as its decision record, which is not in `decisions`". Unknown ids in the title are not flagged. `none` on the line is fine. Not run when `decisions` has no data.

### HB-323 · principles-gate: an initiative test "answered" with TBD. / **TBD** / a backticked placeholder / TODO: passes

- **Anchor:** `scripts/principles-gate.py:38` (`PLACEHOLDER`), `:131`.
- **What the code does:** an answer is a placeholder only when the whole answer is exactly `{...}`, `tbd`, `todo`, `?`, `-` or `n/a`.
- **Failure scenario:** in the sample DEC-004 draft, replace the T1 answer with `TBD.` (a full stop), `**TBD**` (bold), `` `{which key result, by how much}` `` (the template placeholder in backticks) or `TODO: fill in`. Each prints PASS, exit 0. The initiative tests are the funding gate; an unanswered one passes.
- **Should:** each fails "initiative test T1 is not answered".
- **Rule broken:** docstring `:16-18` ("a real answer (not empty, not a `{placeholder}`, not TBD)"); `templates/adr.md` and `templates/project-charter.md` ("Answer every initiative test").
- **Kind:** functional (a checker passes a planted fault).
- **Fix:** before matching, strip Markdown wrappers (`*`, `_`, `` ` ``) and trailing punctuation (`.:;!`) from the answer, then match a placeholder at the start rather than the whole answer: `^(\{.*\}|tbd|tbc|todo|\?+|-+|n/?a)\b` on the cleaned text (so "TBD - ask Product" and "TODO: ..." fail too). Why it works: the check reads the words, not the formatting around them.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `PLACEHOLDER`, `TBD`, `placeholder`, `not answered`, `initiative test`; git log `principles`, `placeholder`.
- **Status:** fixed. `is_placeholder()` strips `*`, `_`, backticks and edge punctuation, then fails an answer that is empty or starts with `{...}`, TBD, TBC, TODO, n/a (each as a whole word), `?` or `-`. The docstring says so.

### HB-324 · charter-check: a milestone owner written as a gap, or as "all four squads", passes

- **Anchor:** `scripts/charter-check.py:46` (`NO_OWNER`), `:115`.
- **What the code does:** an owner is missing only when the whole cell is exactly one of `{...}`, `all`, `gap`, `tbd`, `todo`, `unowned`, `none`, `-` or `?`.
- **Failure scenario:** in the sample charter, set the ga-cutover owner to `GAP (ask the director)`, `TBD.`, `unowned.` or `all four squads`. Each prints PASS, exit 0. The project-charter skill writes unknown owners "as gaps for Marc" (SKILL.md:27), so `GAP (who to ask)` is exactly what a draft holds; and the sample's RACI row for ga-cutover already reads "all four squads".
- **Should:** each fails "milestone 'ga-cutover' has no owner".
- **Rule broken:** docstring `:10-11` ("not "all", GAP, TBD or unowned"); `.claude/skills/project-charter/SKILL.md:36, 99` ("'All' is not an owner").
- **Kind:** functional (a checker passes a planted fault).
- **Fix:** clean the cell as in HB-323 (strip `*`, `_`, `` ` ``, trailing punctuation), then fail when it starts with a no-owner word followed by a word boundary (`gap`, `tbd`, `tbc`, `todo`, `unowned`, `none`, `nobody`, `n/a`), starts with `{`, is empty or dashes, or starts with the word `all`. Why it works: the check reads what the owner cell says, not its exact spelling.
- **Ruling needed:** yes, ordinary — which "all ..." phrases are "all". Pick `^all\b` (any cell starting with the word "all"): SKILL.md:36 says a milestone the initiative assigns to "all" is owned by the accountable role, so no real owner cell starts with "all". **Owner decision:** no.
- **Greps:** `NO_OWNER`, `has no owner`, `GAP`, `all four squads`, `owner`; git log `charter`.
- **Status:** fixed. Ruling (given by the loop orchestrator, recorded here): an owner is one named role or team from the fixtures. `charter-check` now reads `org` (already in the skill's "Data it reads") and accepts an owner cell only when, cleaned as in HB-323 (Markdown marks and edge punctuation stripped, spaces collapsed, any case), it equals one `reporting_line[]` role ("Director of Engineering", "VP Engineering", ...), a squad's `name` or `id`, or "<squad name> lead"; else FAIL "milestone 'x' has no owner: 'y' is not one role or team named in `org`". Before that, a cell that is empty, dashes, `?`, starts with `{`, or starts with the word all / gap / tbd / tbc / todo / unowned / none / nobody / n/a fails with the old message "milestone 'x' has no owner" (also the only check when `org` has no data, and the output then says "no data for org"). A personal name ("Priya Raman") now fails too. The project-charter SKILL.md house rule ("neither is a team with no named role") and the template note now say "one role or team named in `org`", to match the ruling; flag for Marc if a bare team should not count. `check()` takes the names as a new optional `owners` argument (None: placeholder check only), so the N7 tests are unchanged.

### HB-325 · release-readiness: a step with empty or null evidence, or an empty skip reason, counts as evidenced or skipped on purpose

- **Anchor:** `scripts/release-readiness.py:92-96` (`"evidence" in step`, `"skipped_reason" in step`).
- **What the code does:** a step counts as evidenced when its record has an `evidence` key, whatever the value; skipped when it has a `skipped_reason` key.
- **Failure scenario:** a copy of `release/checklists.json` where ledger-2026.08.2's "Rollback plan tested" has `"evidence": ""`, "Regression suite passed" has `"evidence": null`, and "Test environment matches the release build" has `"skipped_reason": ""` (what an export with a blank link or a blank reason gives). `release.ledger-2026.08.2.no-evidence` prints **0** (should be 3), and `release.skipped` stays 2 — the blank skip is listed as "skipped on purpose".
- **Should:** an empty or null `evidence` is no evidence; an empty or null `skipped_reason` is not a skip. On a shipped release those required steps count in `no-evidence` (here 3), and `release.skipped` is 1.
- **Rule broken:** docstring `:16-18` ("`evidence` (with the reference), `skipped` (with the reason), or open"); `.claude/skills/release-readiness/SKILL.md:36` ("every required step on a shipped release with neither evidence nor a reason marked **no evidence**").
- **Kind:** functional (a readiness check passes a missing step).
- **Fix:** test the values, not the keys: `if step and str(step.get("evidence") or "").strip(): ...` / `elif step and str(step.get("skipped_reason") or "").strip(): ...`. Why it works: a blank reference is not a reference.
- **Ruling needed:** no. **Owner decision:** no.
- **Greps:** `skipped_reason`, `evidence`, `no evidence`, `no-evidence`; git log `release-readiness`, `evidence`.
- **Status:** fixed. `assess_release` tests the values, not the keys: a step counts as evidenced only when `evidence` is a non-blank value, and as skipped only when `skipped_reason` is; otherwise the item is open (no evidence on a shipped release). The fixture has no blank values, so the sample report and N6 tests are unchanged.

### HB-326 · backlog-health: with no data for `decisions`, a ticket a notice needs is proposed for auto-close and nothing says so

- **Anchor:** `scripts/backlog-health.py:95-98` (`decision_links` returns `set()` for no data), `:107`; the result has no `no_data` entry for it.
- **What the code does:** a backlog ticket linked from a decision is "protected" and goes to revalidate, not auto-close. With `decisions` none or a docs placeholder, the link set is empty and nothing records why.
- **Failure scenario:** `decisions = { kind = "none" }`, or a docs source (the real log is Markdown): PLT-208 (linked from the in-flight notice NOI-003, Medium, idle 112 days) moves from revalidate to auto-close, `backlog.propose.close` goes 5 → 6, and neither the human output nor `--json` mentions `decisions`. For a docs source the skill's own guard (SKILL.md:77-78, "If `decisions` is none, say so") doesn't fire either, because the key isn't none, so the report proposes closing work a decision still needs.
- **Should:** the list stays as the skill defines it, but the output says `no data for decisions` (a human line above the bankruptcy table; `--json` `no_data: ["decisions"]`), so the report can say the auto-close list wasn't checked for decision links.
- **Rule broken:** `CLAUDE.md:57-58`; `.claude/skills/backlog-health/SKILL.md:77-78, 113` ("Protected work (... decision links) is never an auto-close candidate"); `scripts/fact_tool.py:12-14`.
- **Kind:** functional (a close proposal for protected work with no caveat).
- **Fix:** in `compute()`, when `ft.no_data(decisions)`, add `"decisions"` to a `no_data` list in the result, and have `render()` print `no data for decisions: decision links were not checked; the auto-close list may hold tickets a decision still needs`. Why it works: the script passes on what it couldn't check, for every kind, not only `none`.
- **Ruling needed:** yes, ordinary — keep the auto-close list and say so, or blank it. Pick keep and say so: SKILL.md:77-78 already defines it that way. **Owner decision:** no.
- **Greps:** `decision_links`, `auto-close`, `protected`, `no data for decisions`, `PLT-208`; git log `backlog`.
- **Status:** fixed. Ruling taken as picked (keep the auto-close list and say so, as SKILL.md defines it). `compute()` puts `decisions` in the result's `no_data` list when it has no data (any kind), and the human output prints `no data for decisions: decision links were not checked; the auto-close list may hold tickets a decision still needs` above the tables. SKILL.md phase 0 now says "has no data" rather than "is none".

### HB-327 · backlog-health: three alike tickets — the duplicate rule counts 6 for 3 tickets, and one ticket is merged into two others

- **Anchor:** `scripts/backlog-health.py:144-145` (`hits["duplicate"] += [a, b]` per pair), `:158-166` (one merge per pair).
- **What the code does:** for every pair of alike open tickets it appends both keys to the rule's hit list and proposes one merge.
- **Failure scenario:** add GRW-399 to a copy of `work/tickets.json`: a copy of GRW-316 with one letter more in the summary (same component, created later). The three pairs are found, then the `duplicate` rule's count is **6**, keys `GRW-315, GRW-316, GRW-315, GRW-399, GRW-316, GRW-399`; the merges are "GRW-315 into GRW-316", "GRW-315 into GRW-399" and "GRW-399 into GRW-316" — GRW-315 is merged twice, once into GRW-399, which is itself merged away; `backlog.propose.merge` is 3 though only 2 tickets go.
- **Should:** the rule counts tickets (3, each key once), like every other rule; alike tickets form one group with one keeper (the one with acceptance criteria, else the oldest) and every other ticket is merged into it once: 2 merges.
- **Rule broken:** the plan's N5 "Done when" (`plans/riva-todo-features.md:141`, "Counts per rule recomputed by script"); `.claude/skills/backlog-health/SKILL.md:33-35` (counts per rule; the merge direction).
- **Kind:** functional (wrong numbers, contradictory proposals).
- **Fix:** keep the rule's keys unique in first-seen order. For merges, join overlapping pairs into groups (union-find); in each group pick the keeper by the existing rule over the whole group; propose one merge per other member into the keeper. `backlog.duplicate-pairs` can stay the pair count. Why it works: a ticket is either kept or merged, never both, and a count of tickets counts each once.
- **Ruling needed:** yes, ordinary — pairwise vs grouped merges. Pick grouped (a merge into a ticket that is itself merged away can't be carried out). **Owner decision:** no (the planted single pair is unchanged).
- **Greps:** `duplicate`, `merge`, `pairs`, `merged_away`, `duplicate pair`; git log `backlog`, `duplicate`.
- **Status:** fixed. Ruling (given by the loop orchestrator, recorded here): group near-duplicates into clusters. The `duplicate` rule's keys are unique in first-seen order, so its count is the tickets in clusters (3 for 3 alike tickets). A new `clusters(pairs)` joins pairs that share a ticket (union-find); each cluster keeps one ticket (acceptance criteria first, then the oldest, then the first seen) and every other member gets one merge into it, with the member-to-keeper similarity and shared components. `backlog.propose.merge` is then tickets merged away (2 here), and no ticket is both merged and kept. `backlog.duplicate-pairs` / `duplicate-keys` stay the pair count and list. The planted GRW-315 into GRW-316 merge is unchanged; fixture `--json` output is byte-for-byte the same, so the sample report and N5 tests are unchanged. SKILL.md definition of done and the docstring say so.

### HB-328 · backlog-health, okr-scorecard, ai-adoption: with the key none, most fact ids exit 1 "unknown fact"

- **Anchor:** `scripts/backlog-health.py:103-105` (returns only `backlog.open`); `scripts/okr-scorecard.py:72-73` (only `okr.krs`); `scripts/ai-adoption.py:45-48` (5 of its 10 fixed ids, no per-tool ids).
- **What the code does:** with no data the script returns a facts dict with one (or five) ids set to `no data for <key>`; `fact_tool.run` answers any other id with "unknown fact", exit 1.
- **Failure scenario:** `work.tickets = { kind = "none" }`: `backlog-health --fact backlog.stale` prints nothing, exit 1 (`unknown fact 'backlog.stale'. Known: backlog.open`). The same for `okr-scorecard --fact okr.breached` / `okr.O2-KR2.score` with `okrs` none, and `ai-adoption --fact ai.under-used` / `ai.codemate.use-pct` with `tools.ai-adoption` none. Every one of those ids is cited in a sample report's Figures table, so a report written on such a config can't carry "no data for <key>" with a Check that runs — the HB-318 fault in three more scripts. ai-adoption's own docstring says "every fact is 'no data for tools.ai-adoption'".
- **Should:** every fact id the script prints with data (and any per-item id under its prefix: `backlog.`, `okr.`, `ai.`) prints `no data for <key>`, exit 0.
- **Rule broken:** `CLAUDE.md:57-58`; `scripts/fact_tool.py:12-14`; `scripts/ai-adoption.py:22`; HB-318's ruling.
- **Kind:** non-functional (operability: exit 1, empty output) and functional (a report can't state "no data").
- **Fix:** give each script one tuple of its fixed fact ids and fill them all with the no-data text; for per-item ids, let `compute()` return a `no_data_prefix` (e.g. `"okr."`) and have `fact_tool.run` answer any id with that prefix with the no-data text (HB-318 did the same for `ci.*`). Why it works: the fact ids exist on every config, so a Check line runs either way.
- **Ruling needed:** no (HB-318 applies). **Owner decision:** no.
- **Greps:** `unknown fact`, `no_data_text`, `okr.krs`, `backlog.open`, `ai.tools`; git log `no data`, `okr`, `backlog`, `ai-adoption`.
- **Status:** fixed. Each script, when its key has no data, computes on empty data only to list its fact ids and sets every one to `no data for <key>`; it also returns `no_data_prefix` (`backlog.`, `okr.`, `ai.`), and `fact_tool.run` answers an unlisted id with that prefix (a per-KR or per-tool id) with the text, exit 0. Docstrings of okr-scorecard and ai-adoption say so.

### HB-329 · ci-usage: a matrix workflow costs every run at the first usage row's SKU, and the per-workflow table keeps only one row

- **Anchor:** `scripts/repo_rules.py:58-63` (`rate_for` returns the first usage row for the repo/workflow, ignoring `runner_os`); `scripts/ci-usage.py:61-62` (`by_workflow` keyed by repo/workflow, so a second row overwrites the first).
- **What the code does:** to cost a run, it takes the rate of the first usage row with the same repo and workflow. The run's own `runner_os` is used only when no row matches.
- **Failure scenario:** give growth-web/ci.yml a macOS matrix leg: a usage row `{growth-web, ci.yml, macos-3core, 30 min, $2.40}` before its linux-4core row. Every wasted growth-web run is a linux run, so no waste figure should move. Instead `ci.waste-cost` goes **1.33 → 5.17** and `ci.cost-saved` **2.05 → 5.63** (the linux runs are costed at the macOS rate, 5x), and the per-workflow table sums to 485 minutes against a 515-minute total (the macOS row is gone). A build matrix across OSes is a common CI shape; finops-review quotes both figures.
- **Should:** a run is costed at the rate of the usage row for its repo/workflow whose SKU matches its `runner_os` (`linux-*` for linux), else the OS's 2-core rate; the per-workflow table has one row per repo/workflow/SKU, and its minutes sum to the total. Here: waste cost 1.33, cost saved 2.05.
- **Rule broken:** `docs/SOURCES.md:243-245` (`usage[]` rows are per `runner_sku`; `runs[]` carry `runner_os`); `rate_for`'s docstring assumes one row per workflow.
- **Kind:** functional (wrong numbers).
- **Fix:** in `rate_for`, prefer a row whose `runner_sku` starts with `f"{runner_os}-"`; fall back to the first matching row, then to `{runner_os}-2core`. In ci-usage, key `by_workflow` by repo/workflow/SKU (or keep a list of rows per workflow) so no row is overwritten; check the other callers of `rate_for` still pass. Why it works: each run gets the rate of the runner it ran on.
- **Ruling needed:** no. **Owner decision:** no (no fixture has a matrix workflow; the planted 106 minutes / $1.33 are unchanged).
- **Greps:** `rate_for`, `by_workflow`, `matrix`, `runner_sku`, `runner_os`; git log `ci-usage`, `matrix`, `rate`.
- **Status:** fixed. `rate_for` prefers the workflow's usage row whose `runner_sku` starts with `<runner_os>-`, then the first row, then the OS's 2-core rate (ci-usage is its only caller). `by_workflow` has one row per repo/workflow, and a workflow with several SKUs gets one row per SKU, keyed `<repo>/<workflow> (<sku>)`, so the rows sum to the total. Fixture output (`--json`) is byte-for-byte unchanged, so the planted 106 min / $1.33, the finops sample report and E17 are unchanged.

### Areas swept, nothing found

- **decision-status on the fixture:** NOI-003 stale at 112 days (`>= 90`, so a record idle exactly 90 days is flagged, as E12 asks), NOI-002 at 8 days, DEC-004 breaks P3, PR links listed as no data, no-owner 0.
- **principles-gate / charter-check on their samples:** both pass; the planted hidden break (DEC-004) fails with `decisions` present; a stance outside upholds / breaks / n/a, an unknown principle id, a Breaks line that disagrees with the table, a missing T1 line, `{ }` and `-` answers, a `{role}` owner and a missing milestone (with `--initiative`) all fail as they should.
- **release-readiness:** the auth-v2-cutover go/no-go GAP (cross-team) and rollback GAP; the mobile-4.2.0 monitoring GAP; growth's 4 and mobile's 1 no-evidence steps; skipped steps with reasons; freeze window edges (inclusive at both ends; the mock freeze 09-14 → 09-27 holds checkout-2026.09.22 only); stuck (> 10 days) and not-started holds; rollout auth-v2-cutover 0/3 tickets, 0/2 test steps, 9 days.
- **backlog-health:** every rule count and bucket on the fixture re-derived (stale 6, no-owner 15, owner-off-team LED-125, missing-ac 8, planned-no-activity 3, auto-close 5 / revalidate 5 / keep 15 = 25 backlog), the GRW-315 → GRW-316 merge direction, splits, the score order and its ties.
- **okr-scorecard:** progress and hold scoring in both directions, gaps, source lines. **ai-adoption:** use %, idle seats, seat cut, the stage map. **code-pain-match:** the hot / pain / match cells and verdict bands on a hand-built map; an unknown module or cluster is refused; none keys give "no data" for every fact.

### Leads (not proven, or not lane C)

- okr-scorecard rounds a score with Python's `round` (62.5 → 62), while `fact_tool.pct` rounds halves up; no KR in the fixture lands on a half. Needs a ruling on the scorecard's rounding.
- ai-adoption's seat cut keeps at least one seat (`max(1, ...)`), but its docstring says `seats_to = ceil(active / 0.85)` (0 for a tool nobody uses); and a tool with more active users than seats gives negative idle seats, which lower `ai.idle-seats`. No fixture case.
- code-pain-match `--map A=c,A=c` counts cluster c twice for module A (12 tickets read as 24, so "pain"). Input validation on the skill-built map.
- backlog-health `--team plaform` (a typo) gives every count 0, exit 0, instead of "unknown team".
- release-readiness `--freeze` with END before START gives an empty window and no message.
- decision-status: a notice whose only links are PRs is STALE (no ticket), as its docstring says, but that reads "no PR data" as "no activity". Tied to ROADMAP's missing PR-activity key.
