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
