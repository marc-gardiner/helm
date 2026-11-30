# Changelog

## [Unreleased]

### Docs review, 2026-11-30

The docs now describe Helm as it is after the UI work: what a UI run is allowed to do, how the test suite is made up, and where the UI fits. Each claim was checked against the code (skills, source keys, script names, fixture files, the run command).

#### Fixed

- **`README.md`**: a UI run's allow list is each script by name, not `python scripts/*`; the token lasts until the server stops (it was called one-time); config edits are picked up without a restart (only switching files needs one); the `tests/` line lists every test folder; the status line no longer names a "v2.3" that was never released.
- **`docs/ARCHITECTURE.md`**: the UI can run skills (it was called read-only); the test-suite step and the `tests/` line list all 24 steps' folders.
- **`CLAUDE.md`**: a paragraph on the local UI, which it didn't mention.
- **`docs/FEATURES.md`**: Fact history also shows the figure scripts' cached values.
- **`mock-data/README.md`**: the file table lists `runbooks/*.md`.
- **`plans/helm-ui.md`**: the run command block shows the `.helm-ui/` deny rule.
- **`ui/server.py`**: the docstring's token and config wording, as in the README.

### UI low findings, 2026-11-30

The 41 low findings from the UI test pass are settled: 32 fixed, 8 already fixed by earlier work, and 1 left as is with the reason written down. The fixes make the UI say what happened in more places: a dropped connection, a report built with another config, a report a run deleted, a link to something that doesn't exist, a copy that didn't reach the clipboard. Hostile Markdown can no longer slow or crash the report view, and a folder link inside the report folder can no longer show files from outside it.

#### Fixed

- **Markdown** (`ui/helm_ui/markdown.py`): a long run of unclosed `*` or `_` renders in linear time (it was quadratic: 30 000 openers took 25–40 s); quotes nested deeper than 32 render the rest as text (1 200 levels was a 500); `/\host` and `\/host` links are refused like `//host`.
- **Folder links** (`reports.py`, `checks.py`, `scripts/drift-check.py`): a junction or symlink in `output_dir` that points outside it is skipped by the report list and by drift, in the UI and on the command line.
- **Run input** (`runs.py`, `checks.py`): a skill, arguments, model or share audience that isn't text, an events `from` that isn't a whole number, Unicode line breaks or control characters in the arguments, and a budget that is a boolean, not finite, or outside $0.01–$50 each give a 400 that says why (they were 500s or were accepted). Events for an unknown run are a 404 before the stream starts. A run record with no valid id uses its file name.
- **Run results** (`runs.py`, `views/run.js`): reports a run deleted are listed; a report whose header names another config says "other config, not re-checked" (it said "claims ok"); `--share board`, a missing audience or bad quoting is reported, not skipped silently.
- **Run form** (`views/run.js`): editing any input takes the approval card away, Enter asks for one, a link to an unknown skill says so instead of drawing a form, the config path shows once, and a lost connection says so with a Reload button.
- **Screens and routes** (`app.js`): an unknown address says "No such screen"; a missing report, skill or run names what was asked for and links back; report and fact pages light up Reports in the nav, run pages Runs.
- **Skills** (`views/skills.js`): "Run this skill…" is one link styled as a button (it was a button inside a link); the trigger phrases written for the model are behind "When Claude uses it"; script chips link to the Figure explorer and look like links.
- **Home** (`views/home.js`): code spans render as code; Decisions shows five with the rest behind "Show N more"; whole numbers of 10 000 or more get thousands separators (display only).
- **Report view** (`views/report.js`): the claims line reads "All 18 figures match" (it said "ok 18 ok"); code spans in the Source column render; Copy says "Copied" only when the clipboard took it; the share result follows the file, so Copy turns off once the file changes; Mermaid draws labels as SVG text, so a label can't add HTML to the page.
- **Fact page** (`views/fact.js`, `figures.py`): a fact no report cites shows its value from the Figure explorer's cache, with a link to the script (nothing runs).

#### Not changed

- **An unwritable `output_dir` isn't refused at plan time** (runs #12): proving the folder is writable means writing in it, and the UI writes only under `.helm-ui/`. The run fails at its first write, under its budget cap.
- **Spend figures carry no currency** (U17): the script's facts have no unit, and the UI adds no data of its own.

#### Added

- **`tests/ui/test_lows_reports.py`**, **`tests/ui/test_lows_runs.py`** and **`tests/e2e/test_lows_journey.py`**: a regression test per finding, each checked to fail on `main` before the fix (two guard tests, that emphasis and in-folder junctions still work, pass on both).

### UI runs: one allow rule per script, 2026-11-30

A skill run from the UI can no longer run a Python file outside `scripts/`. The old rule, `Bash(python scripts/*)`, let `python scripts/../x.py` through in a real Claude Code run; the run command now allows each script in `scripts/` by name, and every escape tried is denied.

#### Changed

- **`ui/helm_ui/runs.py`**: `script_rules()` builds one `Bash(python scripts/<name>.py *)` rule per script in `scripts/` (sorted; a file name with any character outside `A-Za-z0-9_-` gets none), in place of `Bash(python scripts/*)`. Checked with three real Haiku runs in a scratch project ($0.011, Claude Code 2.1.332): the wildcard let `scripts/../x.py` run; the per-script rule denied it and `scripts\..\x.py`, `./scripts/../x.py`, absolute paths, `;`, `&&`, pipes, `$(…)`, `python -c` and `scripts/ok.py/../../x.py`, while `python scripts/ok.py` with or without arguments still ran.
- **`tests/ui/test_runs.py`**: the command-shape test checks the per-script rules and that the wildcard is gone; a new test checks the rules come from the folder and skip odd file names.
- **`plans/helm-ui.md`**: "The command" allowed-tools table, a "Verified at build time" row with every variant's outcome, and "After testing".

### Local UI, Phase 2 (run skills), 2026-11-30

Skills can now be run from the UI: pick a skill, see what it may read and what it may cost, approve, and watch it work. The run is Claude Code on Opus with a $3 cap, allowed to read, run Helm's own scripts and write only to the report folder; the reports it writes are checked the same way as any other. The first real run (`ops-calendar`) cost $0.79 and both its reports passed their checks.

#### Added

- **`ui/helm_ui/runs.py`**: plan and refusals (no `claude`, signed out, a run already going, config errors, a W1 on a key the skill reads, an MCP source, an unwritable `output_dir`), the `claude -p` command (`dontAsk`, project settings only, no MCP servers, an `Edit(...)` rule for `output_dir`, `--max-budget-usd`, `--session-id`, Opus), progress over SSE, a time limit and Cancel that kill the whole process tree on Windows, `interrupted` / orphaned runs after a restart, and claims/drift/share checks on every report a run wrote. Records in `<output_dir>/.helm-ui/runs/`.
- **Run form and approval card** (`views/run.js`) and a **Runs** screen (`views/runs.js`); Run links on the Skills screen.
- **`tests/ui/test_runs.py`** with a fake `claude` (`tests/ui/fake_claude.py`): success, denial, no report, check failure, budget, timeout, cancel, signed out, W1 and MCP refusals, the exact command.
- **`tests/e2e/test_run_journey.py`**: a fake-claude run from the Skills screen to its result in a real browser, and the signed-out form.

#### Fixed

Four testing agents (security, numbers, runs, usability) tried to break the UI before merge and found 71 problems. These are the 6 high and 24 medium ones, each with a regression test:

- **Sign-in no longer leaks to other programs on your machine.** The session token is sent as a header, not a cookie (cookies on 127.0.0.1 reach every port), and requests started by any other web page, another local port included, are refused.
- **Editing the config while the UI runs takes effect on the next request.** If it starts reading real data, nothing runs on page load any more and the REAL DATA banner appears. With no `today` in the config, the date moves on at midnight.
- **A run always ends with a status.** Before, something failing while a run was wrapped up (a record file held open, a bad setting, an odd result) left it "running" forever and blocked every new run. Bad settings now fall back to the defaults.
- **Cancel and the time limit kill everything a run started**, including processes whose parent already exited, using a Windows Job Object. A run also ends as soon as Claude Code exits, even if something it started still holds its output open.
- **Cancel never kills an unrelated program** that reused an old run's process id: a run record keeps the process's start time, and a process that can't be shown to be the same one is marked "interrupted". After a restart, a run still going counts as running, so a second one can't start beside it.
- **A run can't fake the UI's own check results.** It is denied writes under `.helm-ui/`, and anything it changed there anyway is deleted and the run flagged.
- A run is refused if the config changed between planning and approving it; a change during the run is noted. An unexpected line in a run's output is shown as raw text instead of breaking the run or its page. The Runs list survives parallel loads and damaged records.
- Skill mode buttons fill in only the mode's literal words; a plan whose arguments still hold `<…>` or `[…]` is refused.
- **Home's "Checks failing" tells the truth:** it queues missing checks with test data, says "Checking N reports…", marks results from an older version as stale, lists reports not yet checked, and refreshes when the checks finish. Its drift status notices edits to any Markdown file drift-check reads.
- **Drift is one pass over the reports:** 300 reports take seconds instead of a minute or more per page.
- A report's Figures rows are matched to their check results by fact id and value, and results from an older version are greyed as stale, so a changed number can't show a green `ok`.
- A share-check pass counts only for the config it ran under; changing the config turns Copy Markdown off until it is checked again.
- **Opening a report no longer runs a Check that points outside the repo and output folder**, or at a network or drive-relative path; it shows as refused with the reason.
- A report not saved as UTF-8 is listed as a report with a "not UTF-8" error and shows on Home.
- The Figure explorer refuses network paths without reaching for them, says which argument a script needs instead of opening on a usage error, and explains that `--fact` belongs in the fact filter.
- Every screen fits a phone-width or narrow window; dark mode is readable (every text-on-fill pair at least 4.5:1); the Reports Config column shows a short name; empty folders say "No reports yet — run a skill"; a stray "null" after a passing share-check is gone.
- The server reads and drops a refused request's body before answering, so Windows doesn't reset the connection before the 403 arrives, and its own error pages carry the same security headers.

#### Changed

- **`plans/helm-ui.md`**: task 2.0's findings ("The command", allowed tools, "Verified at build time") and "As built: Phase 2"; the security section for the header token; "After testing" for what the fixes changed.

### Local UI, Phase 1 (read-only), 2026-11-30

`python ui/server.py` opens a local web page over everything Helm already produces: what needs you this week, every report with its sharing tier and whether its numbers still check out, the sources and skills, live figures from the scripts, and one fact's history across reports. It runs only on this machine, adds no numbers of its own, and never changes a source or a report (`plans/helm-ui.md`, tasks 1.1–1.7).

#### Added

- **The server** (`ui/server.py`, standard library only). Binds `127.0.0.1` only; the browser opens a one-time token link that is swapped for an `HttpOnly; SameSite=Strict` cookie, and a request without it, from another `Host`, or a POST from another `Origin` gets 403. A strict CSP, no outbound connection, and writes only under `<output_dir>/.helm-ui/` (never a `.md`). `--smoke` starts it on a free port with copies of the baselines and calls every endpoint. Mermaid 11.12.0 is vendored with its sha256 pinned.
- **Home**: the "Decisions asked for" line of each skill's latest report, the next 14 days from `ops-dates.py`, the latest risk scan, failing checks from the cache, stale reports (older than 14 days, or a source file changed after the report), config health, and pinned figures from `ui/home.toml` (flow, OKRs, risk signals, spend). Every line links to its report or script; an unknown script or fact shows "unknown".
- **Reports browser and report view.** Every Markdown file in `output_dir` with skill, as of, tier, config, claims and drift status, filtered by skill, tier and pillar; files without a header sit under "Other files". The report body is rendered on the server with all HTML escaped except line breaks, and Mermaid diagrams are drawn by the vendored file (shown as code if a diagram fails). Private reports get a red band; reports built with another config get a grey badge and are not re-checked.
- **Trust checks in the UI.** Claims re-checks run in a background worker, cached by report hash and config, with each row's live value and status; drift comes from `drift-check.py`'s `compare()`; "Check for leads / manager" runs `share-check.py`, and Copy Markdown works only while the file is the version that passed. With a config that reads real data nothing runs on page load; checks run when you press Re-check.
- **Sources and Skills screens.** Every key with its kind, path, tier, dropped fields, renames, files, the skills that read it, the report that last read it, and check-config's findings; one card per skill by pillar with its modes, keys, the strictest tier it may read, scripts and latest reports. New keys, skills, modes and scripts appear with no UI change.
- **Figure explorer and fact history.** Any script that offers `--json` runs with an argument list (no shell): facts with links to their history, its tier ("unknown, treated as private" when absent) and the sources it read. Write flags, redirects, `--config` and file arguments outside the repo and `output_dir` are refused. Results are cached for 5 minutes. `#/fact/<id>` lists every report that states a fact, with drift's CONTRADICTION / CHANGED.
- **`check-config.py --json`**: each finding as `{code, key, skill, message}`. The text output and exit codes are unchanged.
- **`tests/ui/`** (run by `tests/run-tests.py`): security, inventory, reports, checks (the UI's claims, drift and share results match the three CLIs on every baseline), figures, Home, and the smoke mode, with outbound connections blocked.
- **`tests/e2e/`** (run by `tests/run-tests.py`): browser journeys against the real `ui/server.py` process in a headless Chrome or Edge, driven over the DevTools protocol with the standard library: the token link lands on Home, every nav screen loads, a report's figures re-check to `ok`, a leads share-check enables Copy, a figure run links to its fact history, a Mermaid diagram draws, no cookie means 403, and with real data nothing runs on page load. Any uncaught JavaScript error, console error or failed request fails the journey. Skipped, and named so in the summary, when no browser is installed.

#### Changed

- **`docs/ARCHITECTURE.md`** has a UI layer, and "Not a dashboard" now says what the UI is: a way to find, check and share reports that ranks or scores nothing.

#### Fixed

- Found by the first browser pass: Home's **Checks failing** panel always looked empty (the API sent a list where the page read an object), Mermaid diagrams drew faint text on light boxes in dark mode (they now draw on a light panel), and every page load logged a 404 for `/favicon.ico` (the page now links `ui/static/favicon.svg`).
- A slow screen could finish after you had moved on and draw over the new one (seen as Home covering the run form). Each navigation now draws into its own box.

### Before the UI, 2026-11-30

Two script changes the local UI needs (`plans/helm-ui.md` tasks 0.1 and 0.2). Every figure script now says how widely its output can be shared, and cloud spend has a figure script, so the finops sample's numbers can be re-checked like every other report's.

#### Added

- **Every figure script's `--json` states `tier` and `sources_read`.** The loader records each key a run actually reads (`scripts/read_log.py`), and the tier is the strictest tier of those keys, so the same script gives `private` when it read a private key and `internal` when it didn't (`ops-dates.py --max-tier internal`). A key set to `none` is not counted as read; a key with no known tier counts as private. A feature test runs every script that offers `--json` and fails one that lacks either field, so a new script is covered with no change to the test.
- **FinOps spend figures come from a script.** `scripts/finops-spend.py` works out actual vs budget and variance (by month, year to date, squad and service), the run-rate and full-year forecast, unit costs, waste and the ranked fix list, Savings Plan and RI savings against today's bill, and what's left over budget after each step. It has `--json` and `--fact`, and a source with no data reads "no data for <key>", never 0.
- **finops-review cites its numbers.** The skill takes every spend figure from `finops-spend.py`. Its sample report now has the standard header, a Summary, and a 70-row Figures table that passes claims-check and drift-check. Datawatch is still counted once and the Savings Plan saving is still ~$6.3k/month against August.

#### Fixed

- **DesignHub counted at engineering's share.** The finops-review sample counted Design's half of DesignHub too. Vendors are now $267k a year, not $276k (total ~$940,250 a month), matching `vendor-portfolio.py`.
- **`release-readiness.py --json` no longer crashes** on a date in its result.

### Roadmap build, 2026-11-30

Every item on the build list decided on 2026-11-30 is done except the UI, which now has a spec. The mock department's numbers add up: debt paydown is counted once, the Savings Plan saving is measured against today's bill, and Datawatch is counted once. Helm can also read pull requests and flaky tests, line releases up against customer pain, and gather review evidence with no rating. The employer's name is gone from the repo.

#### Added

- **`code.pull-requests`** — a source key (internal) with a 38-PR fictional fixture: each PR's merge, release and revert. `architecture-decision reconcile` says whether each linked PR exists, is merged and is released, and PR activity counts as decision activity. `flow-audit` reports merge-to-release time and revert rate per team (team level only), including reverts merged but not yet released; both are in the dated baseline. `ramp-tracker` reports time to the plan owner's first merged PR.
- **`support-triage impact`**, the customer-impact loop — shipped releases and their PRs lined up against weekly tickets, CSAT and escalations per product, under a test fixed before the data is read (`scripts/release-impact.py`). Every pairing is labelled correlation, not cause, with what would confirm it. A new key, `support.trends` (internal), holds weekly tickets and CSAT per product.
- **`quality.flaky-tests`** — a source key (internal) with a fictional fixture and `scripts/flaky-tests.py`: flake rate per team and repo, the worst tests, quarantined and long-running flaky tests, and tests with no owner or owned by another team. `quality-review` gains a flaky-test section and a `flaky` mode. `tech-debt` prices flaky tests on the 1–5 interest scale (above 5% = 4, 2–5% = 3, under 2% = 2; never 5 on flakes alone).
- **`growth-plan evidence <person>`** — a private evidence pack for a performance review: sourced, dated items per ladder dimension, and the dimensions with no evidence in the review period. It gives no rating, score, readiness, promotion call or review prose. `scripts/evidence-pack.py` gathers the items, and `--check` fails a pack that breaks those rules.
- **`leads-note all-hands`** — all-hands prep: themes, the numbers worth saying (each a script fact) and likely questions with suggested answers, from shareable keys only. It passes the share check for the leads and the manager, and is a draft only.
- **`vendor-renewals portfolio`** — the whole tool estate: cost per engineer per category, overlapping tools, utilisation and trend, with Datawatch counted once (`scripts/vendor-portfolio.py`).
- **Manager README template** (`templates/manager-readme.md`), with a fictional filled-in example in `docs/manager-readme-example.md`.
- **On-call cover names the freeze** — `escalation-stats.py` adds `oncall.freeze-window` and `oncall.freeze-weeks`; `release-readiness.py` adds `freeze.window`.
- **`check-fixtures.py`** checks the lead readiness rule and its overrides, Datawatch pricing and the passthrough link, the Savings Plan savings and the gap left in the waste note, the count of platform-shaped capabilities, the paydown total against the reservation, `squad_split` sums and the binding squad, the headcount-ask rationale, the freeze event, and the new keys' fields.
- **`plans/helm-ui.md`** — the spec for a local Helm UI (a read-only phase, then running skills), with open questions for Marc.

#### Changed

- **The release freeze is a dated event in `calendar.business-events`.** `release-readiness` reads it by default (`--freeze` still overrides), `capacity-plan`'s hours view falls back to it, and `incident-review` reads it for on-call cover. With no data the window is "unknown", never guessed. `people.leave` no longer carries `freeze_window`, and the leads' 14-day "Coming up" now shows the freeze (20 items, was 19).
- **`capacity-plan`** uses each candidate's `squad_split` (an even split only when it is missing, and it says so). It reconciles feature demand against debt-adjusted capacity, and paydown against the debt reservation, separately per squad.
- **`finops-review` and `vendor-renewals`** count a vendor billed through the cloud bill once. `finops-review` states commitment savings against today's bill.
- **`growth-plan`** checks each readiness label against the ladder rule, and reports a marked override as an override.
- **The FY27 headcount-ask rationale** rests on Platform's gap (21 sprints of demand against 15 net), not on a department-wide ratio.
- **Employer name removed.** The TODO-list plan is now `plans/todo-list-features.md` (renamed), and the employer's name, internal tool names and the priority-level name are replaced with generic terms in docs, skills, tests and bug-hunt write-ups. Git history still holds the old text.

#### Fixed

- **Debt paydown is no longer counted as feature demand.** It is 62 vs 67, with the debt reservation over by 2 (was "~1.2x").
- **The Savings Plan saving is stated against August's run-rate** (~$6.3k/month, was ~$15k), and `waste.json` no longer claims that waste plus commitments get back to budget (~$6.4k/month, about 3%, is left).
- **Three platform-shaped capabilities sit in stream teams, not two.**
- **Lead readiness labels follow the ladder rule**, and Dana's is a marked override. Kai is on the retention watch list, which clears the last check-fixtures warning.
- **Datawatch's right-size saving adds up**: a $65k platform fee plus $460 a seat, so cutting 130 seats saves $59.8k.
- **The finops-review sample no longer counts Datawatch twice** in total cost (vendors $456k → $276k a year).
- **`decision-status.py --fact`** on a per-record id whose source has no data no longer crashes after printing the no-data text.

### TODO-list features and bug loops, 2026-11

Built `plans/todo-list-features.md` on mock data: 8 new skills, 21 skill extensions,
27 new source keys, and a trust layer that every report goes through. Helm can now
read the kinds of records a department's TODO list, 1:1 files, calendar, escalation
tickets, repo settings and decision logs hold, and every report says how widely it
can be shared, checks its own numbers, and refuses to be shared if it carries private
sources or names. Real data still connects only through a git-ignored local config.

#### Added

- **Trust layer.** `templates/_header.md` opens every report (config, as-of date, sharing tier, sources read) with a findings summary and ends with a Figures table whose fact ids and check commands `scripts/claims-check.py` re-runs. `scripts/drift-check.py` flags a fact that contradicts an earlier report. `scripts/share-check.py --share leads|manager` refuses a report built from a private source or one that names a person or customer (`scripts/leak-check.py`, reading `people.names`). (F2, F3)
- **`scripts/load-source.py`** — reads a key through the config, applies the source's `fields` rename map and the key's `Drop fields` (e.g. `performance` on `career.engineers`), loads UTF-8 with or without a byte-order mark, refuses a command with a write word. (change C)
- **`scripts/check-snapshot.py`** — validates the `world-model` snapshot: an owner is set only when every claim agrees or an answer is recorded; otherwise the unit is listed as a conflict.
- **27 source keys with fictional fixtures**, each with a tier and drop list in `docs/SOURCES.md` and a field-list check in `check-fixtures.py`: `commitments.todo`, `people.one-on-ones`, `meetings.transcripts`, `calendar.events`, `plan.onboarding`, `people.names`, `people.leave`, `people.dates`, `credentials.expiry`, `principles`, `checks.leak`, `checks.claims`, `incidents.escalations`, `incidents.reviews`, `policies.incident`, `alerts.rules`, `work.tickets`, `work.boards`, `repos.settings`, `quality.sonar`, `ci.usage`, `decisions`, `org.ownership-claims`, `release.checklists`, `security.findings`, `code.activity`, `tools.ai-adoption`. Every test plant is listed in `mock-data/README.md` "Planted for tests".
- **New skills:** `world-model` (N3, ownership snapshot, conflicts, unowned units, roster drift), `repo-standards` (N4, per-repo scorecard and changes since the last run), `backlog-health` (N5, stale/duplicate/bankruptcy rules and a ranked backlog), `release-readiness` (N6, checklist evidence, go/no-go owner, freeze readiness, rollout tracking), `project-charter` (N7, first version, with the principles gate), `meeting-digest` (N1, sourced facts, actions and proposed edits), `leads-note` (N2, the weekly note to the leads, drafts only), `ramp-tracker` (N8, 30/60/90 goals against evidence). Each has a template in `templates/`.
- **One script per computed number** (`escalation-stats`, `flow-stats`, `timeline-check`, `capacity-hours`, `bus-factor`, `paydown-check`, `goal-check`, `rhythm-stats`, `ops-dates`, `agenda-items`, `transcript-digest`, `leads-note-inputs`, `world-model`, `org-move`, `repo-standards`, `sonar-baseline`, `ci-usage`, `decision-status`, `principles-gate`, `release-readiness`, `charter-check`, `risk-signals`, `security-findings`, `backlog-health`, `ramp-tracker`, `manager-insights`, `okr-scorecard`, `ai-adoption`, `code-pain-match`). Each prints a table, `--json`, or one `--fact` value.
- **Tests:** `tests/features/` (one file per feature id, run by `run-tests.py`) and a short sample report per new mode in `tests/baseline/`, each passing the claims and drift checks, and the share check where the plan asks for it.

#### Changed

- **`check-config.py`** — E8: a key in `docs/SOURCES.md` without a valid `Tier:` or `Drop fields:` line (change B); E9: a config that reads real data (the local config, a command or MCP source, or a path outside `mock-data/` and `tests/`) with an `output_dir` inside the repo, even a git-ignored one (change A); E1 now also covers a malformed `fields` map.
- **`CLAUDE.md` resolution rule** — keys with a `fields` map or drop list are read through the loader; every report uses the header, summary and Figures table; `--share` runs the share check; high-stakes reports get a challenge step.
- **Extended skills:** `incident-review` (E2, escalations as incidents: policy compliance, action follow-through, alert routing, escalation path, on-call cover vs leave), `flow-audit` (E3, dated team-level baseline and change, stuck tickets, commit vs done, board order), `capacity-plan` (E4, hours over a window and scenario compare), `one-on-one-kit` (E5, manager / skip-level / peer / meeting-prep modes), `growth-plan` (E6, HR-shape goal with milestones), `knowledge-map` (E7, loader, teaching pairs, hand-run compare), `hiring-kit` (E8, requisition case), `org-design` (E9, `move`), `quality-review` (E10, Sonar baseline), `security-posture` (E11, findings at the private tier), `architecture-decision` (E12, decision-log reconcile and principles gate), `exec-brief` (E13, `--audience manager`), `okr-review` (E14, source line per KR, retro mode), `ops-calendar` (E15, credentials, due dates, opt-out-aware shout-out draft), `operating-rhythm` (E16, personal fragmentation and a needs-their-OK layout), `finops-review` (E17, CI minutes), `vendor-renewals` (E18, AI tool adoption), `retro` (E1, timeline mode), `support-triage` (E19, code health vs customer pain), `risk-scan` (E20, leads version), `tech-debt` (E21, paydown staffing).
- **Groups** — skills that read `incidents.*` or `quality.*` now list their keys by name, so the new keys in those groups don't silently widen what they read.
- **`tests/test_equivalence.py`** — keys added after the config change are allowed widenings; files of new keys no longer count as "dropped" by an old folder glob.
- **Fixtures** — `career.engineers` records carry `performance` (dropped by the loader); `planning.capacity` has an `hours_view`; `quality.tech-debt` has paydown packages; `release.checklists` and `work.tickets` carry the freeze-window release.

#### Fixed

Bug loop round 2 (2026-11-29/30): 101 bugs proven by failing tests and fixed, across the shared checks, the loader and the new skills' scripts. Each has a regression test in `tests/bughunt/` and a write-up in `tests/bughunt/REMEDIATION*.md`.

The four items parked for an owner decision, settled 2026-11-30:

- **`operating-rhythm` "who books the meetings" counts meetings only (HB-214).** `rhythm-stats.py` counted every calendar event by organizer, so Marc's solo focus blocks and an event he declined showed up as meetings booked: engineering 44 + outside 12 = 56, in a report whose own table said 47 meetings. It now counts only what its rule calls a meeting (other attendees, not declined), so engineering 35 (marc 29, leads 5, jomo-adeyemi 1) + outside 12 = 47. `mock-data/README.md`, the sample report and the E16 test carry the new figures.
- **A system nobody owns is its own risk tier in `knowledge-map` and `risk-scan` (HB-222, HB-333).** A system with bus factor 0 (no named primary) was called "one departure away" and ranked below the bus-factor-1 systems with no teaching pair (`bus-factor.py`), and was in no risk fact at all (`risk-signals.py`). `bus-factor.py` now gives it tier "none", ranked first, with teacher "gap" and a learner from the same squad (or "gap"), counted in the new fact `knowledge.no-owner`; `risk-signals.py` lists it in the new facts `risk.no-owner`, `risk.no-owner-ids` and `risk.no-owner-critical-or-high`. `knowledge.hard-bf1` and `risk.bus-factor-1` still mean exactly one owner. No fixture system has bus factor 0, so no sample figure moves.
- **A bare team is not a charter milestone owner again (HB-324 follow-up).** The HB-324 fix had reworded the `project-charter` house rule so "Platform" passed as an owner. The original rule is back: "neither is a team with no named role". `charter-check.py` fails a bare squad name or id and passes a role such as "Platform lead" or "Director of Engineering"; "GAP", "TBD", "all ..." and person names still fail.

- **okr-review declares `planning.capacity`, and the equivalence test sees short fixture paths (HB-013, HB-014).** Draft mode read `planning_horizon` from `planning.capacity` without listing it in "Data it reads", so a real config never loaded it; `test_equivalence.py` missed the dropped input because it skipped lines without `mock-data/`. It now also reads folder-qualified names (`planning/capacity.json`) that exist under `mock-data/`.
- **`run-tests.py` gives the same result whatever config is active (HB-015).** The skills-bad case ran check-config without `--config`, so a set `HELM_CONFIG` or a real `helm.config.local.toml` added its own errors and failed the suite. The case now pins the example config, and `HELM_CONFIG` is removed from every step's environment.
- **`run-tests.py` proves `command-confirm.toml` only warns (HB-016).** The case checked only that `--strict` fails, so a config with a second, real error still passed. Every config case now checks its error count (one for an error case, none otherwise), and the warning case is also run without `--strict`, where it must pass.
- **Adding a fixture file no longer fails the equivalence test (HB-017).** The allowed widenings listed today's files, so a fourth post-mortem or a second initiative failed the suite with no skill changed. `test_equivalence.py` now allows widenings by source key, one mechanism with the plan-key allowance: a new file under an allowed key passes, a new file under any other key still fails, and an allowance that widens nothing still fails.
- **check-fixtures catches an attrition rate one point off (HB-018).** `annualised_rate_pct` was checked with a ±1 tolerance on top of rounding, so 16 or 18 passed where the rows give 17. It is now compared exactly.
- **check-fixtures reads every valid meeting cadence (HB-019).** A quarterly meeting exited 2 as a "broken fixture", a 1:1 written in hours crashed with a traceback, and a monthly 1:1 was counted as weekly, so a wrong "~7.5 hours/week" claim passed. Meeting and 1:1 cadences now share one reader that knows daily, weekly, fortnightly/biweekly, monthly and quarterly, and minutes or hours; text it can't read is a coded exit 2 naming the meeting.
- **W1 and the loader catch more write commands (HB-020).** SQL `DROP`/`INSERT`/`TRUNCATE`, curl with a request body (`-d`, `--data*`, `--json`, `-F`, `-T`), `gh api` with a field (`-f`, `-F`, `--input`), `gh issue comment` and `gh secret set` all passed as read-only. W1 now warns on them, and `load-source.py` refuses them; curl with `-G`, `gh api` with GET, and GraphQL queries stay quiet.
- **The share check reads every source key a report names (HB-100, HB-104).** A private key on a wrapped or second `Sources:` line, or only in the Figures table's Source column, was never checked, so `share-check.py` said "safe to share" for a report built from a private source. It now reads every `Sources:` line and its wrapped lines, adds the keys the Figures rows cite, and fails a Figures key the header doesn't list.
- **The leak check finds a name however it is wrapped or spelled (HB-101, HB-102).** A name broken across a line break, or written with a decomposed or dropped accent (`Tomas` for `Tomás`) or a curly apostrophe (`O’Neill`), passed `leak-check.py` and so the share step. Names and report text are now folded to one plain form (accents dropped, look-alike apostrophes and dashes made plain, case-folded) and matched across line breaks, still on whole words.
- **The leak check refuses names it can't read (HB-103).** A `people.names` entry whose value wasn't a plain display name (a record, or a list item with another field name) was skipped, so a report naming that person was "clean"; a top-level list crashed with a traceback. Any entry without a readable name, or any other shape, is now a `can't read people.names` message and exit 2, so the share step fails closed.
- **A report that isn't UTF-8 is a message, not a traceback (HB-105).** `share-check.py`, `claims-check.py` and `drift-check.py` crashed with a `UnicodeDecodeError` traceback on a report saved in another encoding (e.g. cp1252 from PowerShell 5.1), so share-check never printed `NOT SAFE to share`. `report_parts.read_report` now raises a readable error, and all three print `can't read <report>: not UTF-8 text ...` and exit 1.
- **The loader no longer reads one file of several, or lets key order decide a rename (HB-106, HB-107).** A `file` source whose pattern matched two files (say a monthly `names-*.json` export) silently read only the first, so the leak check missed everyone in the second; it is now an error naming the files and telling you to use `glob`. A `fields` rename onto a field the record already had (`team = "team_id"` in a record that also has its own `team`) gave a different value depending on which came first in the file; the renamed field now always wins and the original is left out.
- **The loader never passes a command's raw text with a dropped field in it, or patches its encoding (HB-108, HB-110).** A `command` source that printed JSON Lines, or a log line before its JSON, came back as raw `stdout` with `performance` still in it; output in another encoding (cp1252) had its accented letters silently turned into `�`, so `José Ramón` in `people.names` stopped being caught by the leak check. JSON Lines is now read as a list of records with the drops applied; other text is refused when the key has dropped fields; output that isn't UTF-8 is refused with a message naming the byte.
- **A `Drop fields:` line the loader can't read stops the load (HB-109).** A line with text after the list, no backticks, or deleted outright was read as "drop nothing", so `load-source.py career.engineers` returned every engineer's `performance` until check-config was next run. The loader now refuses the key with a message naming the line, the same fault check-config reports as E8.
- **Commands and Checks that write a file are refused (HB-111, HB-112).** A `command` source with a `>` / `>>` redirect, `tee`, or a `--write*` / `--save` flag (`flow-stats.py --write-baseline`, `world-model.py --write`) passed W1 and ran, leaving a file behind; claims-check ran a Check with `--write-baseline`, wrote a baseline into `output_dir` and said `OK`. One shared check now finds these writes: W1 warns, the loader refuses the command, and claims-check prints `REFUSED`. `2>/dev/null`, `2>&1` and curl's `--write-out` stay quiet.
- **claims-check reads every Figures table, and fails one it can't read (HB-113).** A table whose Check column was renamed (`Check command`), one written without outer pipes (valid GitHub Markdown), or a second table after a note was skipped, so a planted wrong figure passed with exit 0. Every table in the section is now read under its own header, and a table without a Fact id, Value or Check column is an `ERROR` in claims-check and drift-check.
- **share-check fails a report built with another config (HB-114).** The leak check read `people.names` from whatever config was in force, never the one the report's `Config:` line names, so a report built from real data and checked with `--config` (or a leftover `HELM_CONFIG`) pointing at a test config was "safe to share" while naming a real person. share-check now resolves the report's `Config:` (`example`, `local`, or a path) and fails when it is missing or names another config, saying which `--config` to use.
- **check-snapshot lists a wrong-typed name instead of crashing (HB-115).** A hand-edited snapshot with a list or object where an id, team type, person's team or conflict unit belongs crashed with `TypeError: unhashable type` and listed none of its problems. Each one is now an `ERROR ... should be str` line, and the run exits 1 with every problem listed.
- **The share check finds a source key however the report writes it (HB-116, HB-117).** A key on the `Sources:` line without backticks, a Figures table with its Source column headed `Sources` or left out, and a Check that runs `load-source.py career.engineers` were all invisible to `share-check.py`, so a report built from a private source was "safe to share". Every known key on the Sources line now counts with or without backticks, every cell of the header and the Figures table is scanned for known keys (whole words; a dotless key like `meetings` only in backticks), and a Figures table with no Source column fails the share.
- **A key defined twice in `docs/SOURCES.md` is an error, not the last copy (HB-118).** A copied section whose heading wasn't renamed silently replaced the first section's `Tier:` and `Drop fields:`, so `career.engineers` could become internal with nothing dropped and `performance` reached the skill. check-config now fails E8 naming the key, and the loader and share-check refuse the key instead of picking a copy.
- **A `fields` map can give one source field two Helm names (HB-119).** `{ squad = "team", owning_team = "team" }` passed check-config but the loader delivered only the last name, so `knowledge-map` saw no `squad` for any system. Each Helm name now gets a copy of the field.
- **check-config sees a real config however it is disguised (HB-120, HB-121, HB-122).** A folder link inside `mock-data/` to real exports counted as test data, a `context` file outside the repo didn't count as real data, and a real config saved in the repo under another name (`company.config.toml`) passed while `git add .` would commit it. E9 now follows links and counts `context` files, and E7 fails a config in force that reads real data, sits in the repo outside `tests/` and `mock-data/`, and isn't git-ignored (or is tracked).
- **check-fixtures looks for `performance` in Markdown fixtures too, and the data dictionary's counts match the data (HB-123, HB-124).** A `performance:` line in a lead profile's header passed, because only JSON fixtures were read; it now fails. `mock-data/README.md` said 30 person ids and 4 releases where the fixtures hold 31 and 5 (`jo-reyes` and `checkout-2026.09.22` are deliberate plants); the README is corrected and check-fixtures pins both counts.
- `agenda-items.py --meeting`, `escalation-stats.py` and `flow-stats.py` read a `today` written as an unquoted TOML date instead of crashing with a traceback (HB-200).
- `transcript-digest.py` names a transcript that isn't UTF-8 instead of crashing; `--list` and the default pick skip it and still show the others (HB-202).
- `escalation-stats.py` reads a timestamp with no UTC offset as UTC instead of crashing on an open escalation (HB-206).
- `transcript-digest.py --transcript <stem>` picks the file with that exact stem even when another file name starts with it, instead of failing "matches 2" (HB-201).
- `agenda-items.py` no longer counts a topic with no source, which can't go on the agenda, in its topic figures (HB-204).
- `escalation-stats.py` shows a rota name that `people.names` doesn't know as "unmatched" instead of printing the person's display name (HB-207).
- `escalation-stats.py` leaves out `oncall.leave-clashes`, `oncall.leave-clash-weeks` and `oncall.short-pool-weeks` when `people.names` is `none`, instead of a false "0 clashes" (HB-208).
- `agenda-items.py`, `transcript-digest.py`, `leads-note-inputs.py`, `ops-dates.py` and `escalation-stats.py` treat a `docs`, non-JSON or `mcp` source as "no data for <key>" and leave out the figures that need it, instead of reading it as empty and printing 0 (topics, TODO items, disagreements, decisions, escalations); `agenda-items.py --list` says "no data for people.one-on-ones" instead of printing nothing (HB-203).
- `team_data.py` (bus-factor, capacity-hours, paydown-check, goal-check) treats an `mcp` source or a command's non-JSON output as no data, as it already did a `docs` source, instead of reading it as an empty list (`knowledge.hard-bf1 = 0`) (HB-210).
- `escalation-stats.py` measures a resolved escalation with no first response to its resolution, not to today, so its pickup no longer grows every day or shows a false breach (HB-205).
- The incident-review, knowledge-map and tech-debt feature tests no longer fail after the world-model skill writes its snapshot to `.untracked/`: they run with an empty temporary `output_dir` (`helm_test_support.clean_config()`) (HB-209).
- `flow-stats.py` and `rhythm-stats.py` treat a `docs`, non-JSON or `mcp` source as "no data for <key>" and leave out the figures that need it, instead of printing 0 outside-team tickets, 0% escalation share, no flagged board, or 0 moves and 0 meetings booked; with no data for `org` or `career.engineers`, rhythm-stats says engineering can't be told apart from outside and leaves out the split instead of counting squad leads as outside (HB-211, HB-213).
- `ops-dates.py` leaves out a figure whose key has no data (credentials expiring, unassigned on-call weeks, anniversaries, birthdays, opted-out, TODO due) instead of printing 0, and `--shout-outs` without `people.dates` exits 1 instead of saying "Nothing to celebrate" (HB-215).
- `escalation-stats.py` no longer gives a negative pickup to an escalation created after the as-of time (today 00:00Z): it is listed with a note and left out of the pickup and update-gap figures; and a status update posted after resolution no longer counts as an open update gap (ESC-104 showed 185.67 h and a false P1 breach) (HB-216, HB-217).
- `timeline-check.py` reports a cited file it can't read as UTF-8 (a UTF-16 chat export) as one FAIL line, and a `--source` path that doesn't exist as a message with exit 1, instead of crashing with a traceback (HB-220).
- `bus-factor.py`, `paydown-check.py` and `escalation-stats.py` match the snapshot `world-model.py --write` writes (unit ids `system:x`, `repo:x`; the system when both match) instead of calling every system "unclaimed" and most alert services "missing", and read only the newest `world-model-<date>.json` directly in `output_dir` that `check-snapshot.py` passes — never one in a subfolder — naming any file they pass over (HB-218, HB-219).
- `flow-stats.py`'s baseline takes commit/done and escalation share from the latest sprint that has finished (ended before `today`), not one still under way, so a sprint one day old no longer saves 0% done into the baseline and shows a false swing on the next run; the sprint under way is still listed, marked "(under way)" (HB-212).
- `goal-check.py` and `bus-factor.py --compare` name a ladder or report file that isn't UTF-8 text (exit 1) instead of crashing with a traceback; `escalation-stats.py` reads a leave record written as an ISO datetime as its date instead of failing every run; `flow-stats.py` passes over an earlier baseline it can't read (with a note) and uses the next older one instead of failing every run, and a `--against` file that is missing or unreadable is an error (exit 1) instead of "No earlier baseline to compare with" (HB-225, HB-226, HB-230).
- `capacity-hours.py` stops with a message naming a `duty:` move (package, dedicated item, rota week or team) or a `--scenario` id that matches nothing in the data, instead of printing a "custom" scenario identical to as booked, or no scenario, with exit 0; `agenda-items.py --meeting` refuses a blank name (exit 2) instead of matching 17 TODO items and printing `agenda.meeting..items` (HB-221, HB-228).
- `agenda-items.py --meeting` treats a `docs` or `mcp` `calendar.events` source as "no data for calendar.events" (Next: unknown) instead of saying the meeting has no next occurrence ("Next: none found") (HB-227).
- `paydown-check.py` gives "most senior: unknown" and a flag for a package lead who is on no roster (a typo, or someone who has left), instead of a confident "no" that let the cover rule never fire (HB-224).
- `bus-factor.py` keeps a teaching pair the source names (`systems[].learner`) only when the learner isn't the teacher, another primary or high flight risk; otherwise it picks the learner as usual and says why, instead of printing pairs like `bella-cruz -> bella-cruz` (HB-223).
- `transcript-digest.py` refuses a transcript that numbers two lines the same (a restarted recording), naming the number, instead of keeping only the last line with that number and silently dropping a decision; a header fact citing a line the transcript doesn't have is named on stderr and left out of the facts and deadlines (HB-229).
- **Fixed (HB-300, HB-301, HB-302):** `risk-signals`, `security-findings`, `ramp-tracker` and `manager-insights` report "no data for <key>" when a source is `none` or can't be read as JSON (a `docs` source, a Markdown file, `mcp`), instead of a zero, a bare KeyError or exit 1; `security-findings` keeps owner and severity facts when `work.tickets` is none.
- **Fixed (HB-303, HB-304):** `manager-insights` no longer crashes when no sprint has finished before today (the three sprint facts say so); `ramp-tracker` marks a measure "no evidence", not "open", when none of its linked items is in `commitments.todo`.
- **Fixed (HB-305):** `world-model`, `org-move`, `repo-standards`, `sonar-baseline` and `ci-usage` use an unquoted TOML date `today` (e.g. `today = 2026-09-01`) instead of the real date.
- **Fixed (HB-306, HB-307):** `world-model` stops (exit 1, naming the file) when the earlier snapshot exists but cannot be read, so recorded answers are never dropped or overwritten; with `org` set to none it reports "no data for org", and `--write` never writes a snapshot that fails `check-snapshot`.
- **Fixed (HB-308, HB-309, HB-311):** `world-model` no longer calls every repo gone when `repos.settings` has no data, or puts most of the department in roster drift when `career.engineers` or `org.ownership-claims` has none (those facts read "no data for <key>"); every person claim is now compared with the roster, not only the first.
- **Fixed (HB-313, HB-314):** `org-move` reports "no data for <key>" for every number counted from a key with no data (net sprints, teams waited on, co-change, misplaced services, holders) instead of 0, and refuses (exit 1, naming the file) a world-model snapshot that fails `check-snapshot`.
- **Fixed (HB-315, HB-316):** `repo-standards` no longer reports a clean "0 fails" scorecard (or saves an empty one) when `repos.settings` has no data, or "no Sonar project" when `quality.sonar` has none — those facts read "no data for <key>"; a sonar workflow filtered on a glob such as `release/**` now counts as scanning `release/*`.
- **Fixed (HB-317, HB-318, HB-319):** `ci-usage` no longer crashes when `ci.usage` has no usage rows; `ci-usage` and `sonar-baseline` report "no data for <key>" (exit 0) when `ci.usage`, `quality.sonar` or `repos.settings` is none or a `docs` source, instead of an empty value with exit 1, a 0, or a smaller saving; a CI run that is both superseded and a duplicate counts as waste once.
- **Fixed (HB-310):** `world-model` lists workstreams whose sources name different teams (the new `workstream_conflicts` field and `world-model.workstream-conflicts` fact, in the Conflicts table with who to ask), and a workstream no source gives an owner as unowned; `world-model.conflicts` still counts units.
- **Fixed (HB-312):** `org-move` counts a moved unit as the current owner's before the move (the snapshot's owner, else `--from`), so moving a disputed service or path shows the real change instead of whatever the service map or code activity happened to name.
- **Fixed (HB-320, HB-326, HB-328):** `decision-status`, `release-readiness`, `backlog-health`, `okr-scorecard` and `ai-adoption` treat a key that is none, missing, or not readable as JSON (a `docs`, Markdown or `mcp` source) as "no data for <key>" for every fact that depends on it, exit 0 — instead of reading it as an empty list (0 in flight, 0 gaps, a fresh notice marked stale), stopping with exit 1, or answering most fact ids "unknown fact"; facts from the other key still print. `backlog-health` also says when `decisions` has no data, so a ticket a decision links is never proposed for auto-close without a caveat.
- **Fixed (HB-321, HB-322, HB-323):** `principles-gate` (and `charter-check`, which runs it) says "no data for decisions: the logged-break check ... was not run" instead of silently passing a draft that hides a logged break; a `principles` source it can't read is exit 2 "no data for principles", not a false FAIL; a decision-record id the log doesn't have (a typo) fails, and ids match in any case; an initiative-test answer such as "TBD.", "**TBD**", a backticked `{placeholder}` or "TODO: ..." fails as not answered.
- **Fixed (HB-325):** `release-readiness` no longer counts a checklist step with an empty or null `evidence` as evidenced, or one with an empty `skipped_reason` as skipped on purpose; on a shipped release such a required step is "no evidence".
- **Fixed (HB-329):** `ci-usage` costs each run of a matrix workflow (one usage row per runner SKU) at the rate for the run's own OS, not the first row's, and its per-workflow table keeps one row per SKU, so its minutes add up to the total.
- **Fixed (HB-324):** `charter-check` accepts a milestone owner only when it is one role named in `org` (a reporting-line role or "<squad> lead"; a bare squad was briefly accepted, see the HB-324 follow-up above); "GAP (ask the director)", "TBD.", "unowned.", "all four squads" and a person's name now fail. With `org` missing it checks only for gaps and placeholders and says "no data for org".
- **Fixed (HB-327):** `backlog-health` groups alike tickets into clusters: the duplicate rule counts each ticket once, and each cluster keeps one ticket (acceptance criteria, else the oldest) with every other ticket merged into it once — no ticket is merged twice or into one that is itself merged away.
- **Fixed (HB-330):** `release-readiness` prints "no data for release.checklists" and exits 0 for a per-release, freeze or rollout fact when `release.checklists` has no data, instead of printing it and then crashing with a KeyError.
- **Fixed (HB-335):** a TOML date-time `today` (`today = 2026-09-01T09:00:00`, which check-config accepts) now means its day in `decision-status`, `release-readiness`, `risk-signals`, `backlog-health`, `ramp-tracker` and `manager-insights`, instead of crashing them; one rule in `fact_tool.today`, which the three script `today_of`s now call.
- **Fixed (HB-336):** `principles-gate` and `charter-check` print a one-line message naming the file ("not UTF-8 text; save it as UTF-8") and exit 2 for a draft saved as cp1252 or unreadable, instead of a UnicodeDecodeError traceback with the same exit 1 as a gate FAIL.
- **Fixed (HB-337):** `charter-check` prints "no data for initiatives" (exit 0) for every `charter.*` fact when `initiatives` is none or a `docs`/Markdown source, and checks a charter with `--initiative` without the milestone-coverage rule (saying so), instead of exit 1 or a false "no initiative <id>".
- **Fixed (HB-334):** `org-move` reports "no data for org" for `misplaced.*`, `cross-team-waits.*` and every per-team fact (and in its human output) when `org` has no data, instead of 0; a move stops with "no data for org" rather than "not a team".
- **Fixed (HB-338):** `world-model` and `repo-standards` stop (exit 1, naming the file) when `--previous` names a file that doesn't exist, instead of reading it as "no earlier file": `world-model --write` no longer overwrites a recorded answer, and `repo-standards` no longer reports a false first run.
- **Fixed (HB-339):** `backlog-health --team all` is every team (same figures as no `--team`), and a team id no ticket has stops the run (exit 1, naming it) instead of printing all 0s.
- **Fixed (HB-331):** the org-design skill's Figures fact-id pattern now names the receiving team and the people who move (`org-move.<unit-slug>.<to-team>[+<people>].<team>.<metric>.<before|after>`), so the two options of one proposal no longer share an id and fail `claims-check` as DUPLICATE; the sample report already used this scheme.
- **Fixed (HB-332):** a one-team `backlog-health` report scopes its Figures rows by team (Fact id `backlog.<team>.<fact>`, Check with `--team <team>`; only the all-teams report uses the bare `backlog.<fact>`), so it no longer states the department's count or contradicts the all-teams report in `drift-check`.

- `check-config.py` E2 stops at the first file it finds in a `docs` folder or pattern instead of walking the whole tree to learn it isn't empty; `resolve_files` still returns every file for the equivalence test. (HB-012)
- `check-config.py` no longer gives a false `E2 does not exist` for a real file or docs folder whose path has a `[` (for example `Q3 [draft]`): a path that exists is used as it is, and only a `glob` source (or a path that doesn't exist) is read as a pattern. (HB-010)
- `check-config.py` no longer crashes when its output goes to a Windows pipe or file and a path or message holds a character outside cp1252 (Cyrillic, a tick, an arrow); such a character is printed as an escape code. (HB-009)
- `check-config.py` reports a coded error (E1 for the config, E3 for a skill, E5 for a template) instead of crashing when a config, skill or template isn't UTF-8 text (for example saved as cp1252 by PowerShell 5.1). (HB-006)
- `check-config.py` E5 reports the leftover `mock-data/` path instead of crashing when `--skills` points at a folder outside the repo. (HB-011)
- `check-config.py` accepts a config saved with a UTF-8 byte-order mark (Windows Notepad, PowerShell `Out-File`) instead of a false `E1 does not parse`. (HB-007)
- `check-config.py` reports `E1 config can't be read` instead of crashing when `--config` / `HELM_CONFIG` names a folder or a file it can't open. (HB-008)
- `check-config.py` reports `E1 unknown kind` instead of crashing when a source's `kind` is a list or table. (HB-005)
- `check-config.py` E7 now also fails when `helm.config.local.toml` is git-ignored but already tracked by git (the ignore rule alone doesn't stop it being committed). (HB-001)
- `check-config.py` W1 now finds write words inside names (`create_issue`, `updateCard`), knows more of them (`post`, `merge`, `rm`, `commit`, `apply`, `close`, ...), and checks `mcp` sources' `server` and `notes`, not just `command` sources. (HB-002, HB-003, HB-004)

#### Removed

Roadmap items dropped in the 2026-11-30 review with Marc:

- **Mutation testing in CI** (`quality-review` / `tech-debt`): few teams run it and it is costly in CI. The flaky-test tracker stays on the roadmap.
- **Engineer-level OKR cascade** (`okr-review draft`): the cascade stops at squad. Engineer goals belong in `growth-plan`, not OKRs.
- **A separate `board-pack` skill**: nothing in this repo can show that the board audience mode is too thin. Reopen it if a real pack shows a gap.
- **The `world-model` workstream diagram**: the Conflicts table carries the substance.
- **A leads-to-engineers comms step**: that message is each lead's to write. The all-hands mode stays on the roadmap.
- **The plan's open questions on team-level workload and `project-charter` timing**: both are settled by what was built (team-level figures only; a first version of `project-charter`).
- **The "Real sources" list**: folded into the source map, tracked on the work side. Skills don't change for real data; each source is a local config entry.

## [v2.2.0] — 2026-11-29

Skills now read **named sources** through a config file instead of hard-coded
`mock-data/` paths, so Helm can be pointed at a real department without editing any
skill. The committed example config points every source at `mock-data/`, which
becomes the test data; a git-ignored local config points sources at real docs, a
read-only CLI, an MCP service, or `none`. Plan: `plans/config-sources.md`.

### Added

- **`helm.config.example.toml`** — every one of the 36 source keys → its `mock-data/` file, plus `today = 2026-09-01`, `output_dir`, `context` and `private`. The default config and the test config.
- **`docs/SOURCES.md`** — the interface: each source key, what it represents, and the fields skills rely on (what a `docs`, `command` or `mcp` source must be able to supply). Groups (`finops.*`, `metrics.*`, `quality.*`, `incidents.*`) for skills that read a whole folder.
- **Resolution rule in `CLAUDE.md`** — which config wins (`HELM_CONFIG` → local → example), how each kind is read, `none` means "say there's no data and skip", never fill a gap from memory or mock data, "today" from the config, reports to `output_dir`, and a `Config:` line at the top of every report.
- **`scripts/check-config.py`** (standard library only) — validates a config and the skills against it: unknown kinds and missing fields (E1), paths that don't exist (E2), unknown keys (E3), keys left out of the config (E4), `mock-data/` left in a skill or template (E5), an `output_dir` git would commit (E6), the local config not git-ignored (E7); warns on write words in `command` sources, private paths inside the repo, and skills whose every source is `none`. Prints a skill → sources table.
- **`tests/`** — six baseline reports taken on the skills before the change, with `key-numbers.md`; eleven test configs (eight that must fail, three that must pass); four broken skill files (`skills-bad/`) the checker must catch; a fictional `docs`-kind sample; `test_equivalence.py`, which proves each skill reads the same files and keys as before; `run-tests.py`, which runs all the mechanical checks; and `RESULTS.md`, the results of this change's test runs, including the misses.
- **`Config: {config}`** line in every template.

### Changed

- **All 22 skills** — "Data it reads" names source keys, not paths; report paths are `<output_dir>/...`; descriptions say "sources", not "fixtures"; fixture file names in phases are source keys; mock people, systems, incidents, dates and amounts used as worked examples are marked "in the mock data" so they don't read as facts about a real department; the report starts with the `Config:` line.
- **`knowledge-map`** — if retention data is missing, the report says so and skips the flight-risk adjustment.
- **Two skills read a whole source where they used to name one mock file.** `security-posture` reads all post-mortems (`incidents.postmortems`) and finds the one behind a compliance exception, instead of `INC-247.md`; it and `operating-rhythm` read `initiatives` and find the relevant initiative, instead of `unified-checkout.json`. Naming the mock file wouldn't work on real data. These are the only widened inputs; `tests/test_equivalence.py` lists them and fails on any other.
- **Docs** — `docs/ARCHITECTURE.md` "Going from mock to real" is now "write a local config entry per source", replacing the build-an-adapter plan; `README.md`, `docs/FEATURES.md` and `mock-data/README.md` describe `mock-data/` as test data behind the example config; `ROADMAP.md` "Live connectors" is now "Real sources (one local config entry per source)".
- **`.gitignore`** — ignores `helm.config.local.toml`.

## [v2.1.4] — 2026-11-03

### Changed

- **Sprints run Monday → Friday** (were Tuesday → Saturday). S15 is now 07-06 → 07-17 and S18 is 08-17 → 08-28. No incident or event moves to a different sprint.

### Fixed

- **No deadline falls on a weekend.** Each one moved to the nearest weekday: auth-service-v2 original due 08-15 → 08-14 (the "slipped four weeks" note is now exact), payment-intents-api 09-05 → 09-04, INC-241 actions 08-22 → 08-21 and 09-05 → 09-04, and S16 retro actions A1–A3 by one day. The GitFlow CI and DesignHub renewals move one day later (12-02, 12-01), so their notice deadlines land on Monday (11-02, 11-16) and still equal renewal − notice period; the calendar and ADR-017 follow.
- **`scripts/check-fixtures.py` also checks retro action tables for weekend dates.** It missed the three S16 retro dates.

## [v2.1.3] — 2026-11-03

### Fixed

- **O2-KR2 and O2-KR3 `current` values now match the metrics they're built from.** CFR 17 → 18 (S18 headcount-weighted 17.6%) and lead time 60h → 58h (58.4h). Both KRs stay breached. `scripts/check-fixtures.py` now exits 0.

## [v2.1.2] — 2026-11-03

Smoke test of all 22 skills after v2.1.1. Eight skills hit a case their own
instructions didn't cover; each now has a defined answer. A new script catches the
kind of summary-vs-detail mismatch that v2.1.1 fixed by hand. No fixture data
changed.

### Added

- **`scripts/check-fixtures.py`** (standard library only) — re-derives the summary totals in `mock-data/` from the detail rows (engineer levels, tenure bands, attrition, headcount and cost, capacity and demand, spend variance, unit economics, waste, ticket counts, mirrored dependency edges, bus factors, vendor notice dates, OKR `current` values) and exits non-zero on any mismatch. Weekend deadlines are reported as warnings; `--strict` fails on them too.

### Fixed

- **`okr-review`** — the hold-KR list missed O2-KR3 (baseline 45h already under the 48h ceiling), which would have been scored as 500% to target. The test is now applied to every KR. `draft` says how to use a roadmap whose horizon is a quarter later than the draft.
- **`support-triage`** — "quick wins: score above the median" now says which score (score ÷ effort). The two readings gave different lists.
- **`finops-review`** — no longer asks for budget variance by squad and service; only a department budget exists. Commitment savings must say what they're measured against.
- **`hiring-kit`** and **`retro`** — defined behaviour with no argument (`pipeline`; the last completed sprint).
- **`incident-review`** — a weak post-mortem no longer ranks below a pasted Slack thread: "absent" means no document.
- **`knowledge-map`** — includes every bus-factor-1 system regardless of criticality, and discounts a high-flight-risk *primary*, not just a secondary.
- **`vendor-renewals`** — scopes by notice deadline as well as renewal date (DataPipe and PagerAlert decisions fall inside the default horizon), flags weekend notice dates, and calls out non-auto-renew vendors that would lapse.
- **`capacity-plan`** — splits multi-squad candidates evenly (stated as an assumption) before naming a binding constraint, and counts debt-paydown candidates once.
- **`tech-debt`** — a 1–5 interest scale, so the interest ÷ principal ranking is repeatable.
- **`growth-plan`** — checks the readiness label against the ladder rule and says which target-level dimensions the evidence supports.

## [v2.1.1] — 2026-11-03

Consistency pass after a full review. The skills now get the same answer from the
data no matter which file they read first, and three skills no longer hit cases their
instructions couldn't handle. No new capabilities.

### Changed

- **`okr-review`** — "hold" key results (baseline already meets the target: O2-KR1, O2-KR2, O3-KR2) are scored holding / breached instead of a % that divided by zero or read as over 100%.
- **`growth-plan`** — the engineer path now works without per-dimension scores (none are on file): Helm writes an evidence read per ladder dimension instead of inventing numbers. Template generalised for leads and engineers.
- **`exec-brief`** reads the risk register and security posture (board risks include the SOC 2 exception). **`risk-scan`** reads security, knowledge ownership, retention, support, and hiring. **`ops-calendar`** reads the SOC 2 deadline and ADR due dates.
- **`support-triage`** — `tier_factor` defined (÷ ticket count) and the escalation rule made concrete.
- `retro`, `incident-review`, `ops-calendar`, `growth-plan` now point at their templates (previously unused).
- **O3-KR2** now tracks the latest month (Aug +18%) instead of YTD, which hides the trend.

### Fixed

- Cloud YTD variance was stated as 12%; its own figures give ~2% (Jan–Apr ran under budget). Waste recovery now totals $22.8k/month and is stated as reaching ~7% over budget, not "on budget".
- `experiment-wrapper` is on the Unified Checkout critical path in every file (the milestone and service map said otherwise).
- Calendar notes claimed same-week clashes the dates don't support (vendor notices vs planning kickoff; board meeting vs launch). FeatureGate's notice date was labelled as its renewal date.
- The S16 retro (4 Aug) praised INC-241, which happened on 12 Aug.
- Wrong summary counts: engineer levels (13 E3 / 4 E4), critical/high systems (6), tenure bands (3/12/10/2), annualised attrition (17%), debt investment ratio (13%), Marc's meeting load (~7.5 h/week), open reqs in the headcount ask (3), demand vs capacity (~1.2x, not 1.3x).
- `org.json` dependency edges now mirror each other and match the service map. Dana's target level is TL3. Tom Ridley and Greg Olsen have signals behind their flight-risk rating. 1:1 cadence matches the lead profiles.
- Placeholder engineer ids replaced (`pris-vahl`, `mia-toivonen`, `carl-nguyen`, `deni-ok`). `pricing-revamp` depends on `payment-intents-api` (was a non-existent "pricing-intents API"). ADR-009 no longer claims ADR-011 replaced it; the missing Unified Checkout ADR is logged as a coverage gap.
- Weekend dates moved to Fridays (auth-service-v2 ETA 2026-09-11, all-hands 2026-11-13); CloudBase notice date off by one.

## [v2.1] — 2026-09-01

Added org design as a first-class capability. Helm can now be asked whether the
department is the right *shape* — not just whether the roadmap fits it. **22 skills.**

### Added

- **`org-design` skill** (Pillar 1). `review` maps the current team shape (type,
  span, cognitive load, cost), lists platform capabilities stranded inside
  stream-aligned squads and seams no team owns end to end, runs a Conway's-law
  check of the service dependency graph against the org chart, and frames 2-3
  target shapes with disruption cost and a dollar delta. `draft <change>` produces
  a full org-change proposal — options, costed people moves, a transition plan,
  and the decision for the VP.
- **`mock-data/architecture/service-map.json`** — services by shape, owning squad,
  consumers, and the cross-team friction edges. Encodes the structural fault under
  the existing through-line: `payment-intents-api` and the experimentation
  platform are platform-shaped capabilities owned by stream teams, both on the
  Unified Checkout critical path.
- **`templates/org-change.md`** — the org-change proposal skeleton.

### Changed

- **`org.json`** — each squad gains `type` (stream-aligned / platform / enabling),
  `lead_span`, `cognitive_load` with a reason, and `depends_on` / `consumed_by`
  interaction edges. New `team_types` legend at the top.
- **`docs/FEATURES.md`**, **`CLAUDE.md`**, **`mock-data/README.md`** — inventory
  row, pillar list, fixture table, and a new through-line note (#16) for the
  structural read.

## [v2] — 2026-09-01

Built out the remaining roadmap: 8 new skills, ~10 new fixtures, and the project
documentation that inventories every feature. Helm now has **21 skills**. Live
connectors remain the one deferred item (they need the real systems).

### Added

- **8 new skills:**
  - `capacity-plan` — reconciles roadmap demand against net team capacity in engineer-sprints; options (cut / defer debt / hire / resequence) and a recommendation. The FY27 planning hub.
  - `vendor-renewals` — per-vendor utilisation trend, right-sizing savings, consolidation and build-vs-buy flags, negotiation leverage, a dated recommendation per contract.
  - `hiring-kit` — `rubric` / `onboarding` / `pipeline` / `plan` modes: interview rubrics from the ladder, 90-day onboarding plans, funnel-health review, phased headcount plan vs roadmap demand.
  - `attrition-watch` — flight-risk watch list ranked by risk × impact with bus-factor exposure and dated actions; org tenure distribution and YTD attrition.
  - `knowledge-map` — raw and effective bus factor per critical system; ranked risk list and a knowledge-transfer plan using already-planned work as the vehicle.
  - `security-posture` — `--audience eng|board`: SOC 2 / PCI status and ARR gated, vuln backlog vs SLA (unowned criticals flagged), control coverage, pen-test currency, FY27 budget lines.
  - `operating-rhythm` — meeting cost in person-hours, a decision-to-meeting map (the gaps are the finding), overlaps to merge, status meetings to make async, a proposed rhythm.
  - `tech-debt` — investment ratio (actual vs target, by squad), debt register scored by interest ÷ principal, paydown order tied to the capacity plan.
- **Extended:** `growth-plan` now covers engineers as well as leads (new engineer ladder + roster); `okr-review` gains a `draft` mode that proposes next-quarter OKRs from the roadmap, risks, and standards gaps.
- **New fixtures:** `planning/` (capacity model, roadmap candidates), `career/` additions (engineer ladder + roster, retention signals), `knowledge/ownership.json`, `security/posture.json`, `meetings.json`, `quality/tech-debt.json`, `vendors/usage-history.json`, `hiring/pipeline.json`. The FY27 planning frame ties them together: demand ~1.3x capacity, a SOC 2 exception gating $800k ARR, three bus-factor-1 systems.
- **New templates:** `capacity-plan.md`, `hiring-rubric.md`, `onboarding-plan.md`.
- **Project documentation** (`docs/`):
  - `FEATURES.md` — the full inventory: all 21 skills by pillar with trigger phrases, inputs, outputs; how they compose; the mock-data through-line.
  - `ARCHITECTURE.md` — the four layers, the pattern for adding a skill, and the mock-to-real connector plan.

### Changed

- `CLAUDE.md` skill section restructured by pillar and pointed at `docs/FEATURES.md` for detail (21 skills is too many for an inline table).
- `ROADMAP.md` trimmed to what actually remains: connectors, extensions, deeper capabilities, the product decision.

## [v1] — 2026-09-01

### Added

- **Helm persona** (`CLAUDE.md`) — always-on operating companion for the Director
  of Engineering, organised around four pillars: Delivery & Architecture, People
  Management, Stakeholder & Operational Governance, and Strategy & Finance.
- **Thirteen skills** (`.claude/skills/`):
  - `flow-audit` — DORA + flow health + cross-team dependency / critical-path map + ranked interventions.
  - `one-on-one-kit` — per-lead 1:1 agenda seeded from current squad data, coaching framework, optional SBI feedback draft.
  - `exec-brief` — upward status brief with `--audience vp|cto|board`; board mode leads with the OKR scorecard and cost-vs-growth story and composes `okr-review` + `finops-review`.
  - `incident-review` — post-mortem scoring against a rubric with gaps cited, on-call coverage and SPOF check, runbook health, chase list.
  - `ops-calendar` — 90-day forward operating calendar, decision windows (incl. auto-renew vendors), collision detection, prep checklists.
  - `okr-review` — scorecard with baseline→current→target, at-risk tracing to cause, confidence-vs-reality check, board narrative.
  - `finops-review` — budget variance by squad/service, unit economics, costed and ranked optimization list, committed-spend decisions.
  - `quality-review` — quality-signal trends (escaped defects, flaky tests, mutation score, build health), shift-left scorecard, escaped-defect root-stage analysis, ranked quality interventions.
  - `growth-plan` — per-lead professional development plan against a 3-level / 5-dimension competency ladder: assessment, gap to target, quarter milestones, stretch assignment, promotion readiness.
  - `architecture-decision` — ADR-log audit (overdue / uncovered / unenforced decisions), ADR drafting from a house template, and pre-sprint shift-left gate checklists per initiative.
  - `risk-scan` — proactive project risk analysis: re-scores the standing register and surfaces unregistered risks (single-threaded critical paths, key-person, decision latency, threshold-crossing trends, timing collisions, sunk external commitments, silent defaults), each with a leading indicator and an act-by date.
  - `retro` — data-grounded retrospective on a sprint / initiative / quarter: reconstructs what happened from the metrics, blameless root causes, a mandatory continuity check against the previous retro's actions, and forward hand-offs.
  - `support-triage` — clusters the support backlog by root cause and ranks clusters by customer impact ÷ fix effort; separates quick wins from strategic fixes and attributes work already covered by an initiative or incident.
- **Mock department** (`mock-data/`) — a coherent fictional engineering department
  with an interconnected root-cause story:
  - `org.json`, 4 squads, 4 leads, 4 sprints of history.
  - `metrics/` — DORA, flow, and standards per squad per sprint (S15–S18).
  - `initiatives/unified-checkout.json` — the live cross-squad initiative with a slipping critical path and an external launch commitment.
  - `incidents/` — a reference post-mortem (INC-241), one with gaps (INC-247), one absent (INC-252), plus the on-call rota with a two-person pool and an unassigned week.
  - `leads/` — four team-lead profiles with strengths, growth areas, and active coaching threads.
  - `vendors/vendors.json` — 8 agreements / licenses with renewal and notice dates.
  - `calendar/business-events.json` — 90-day horizon across all event types.
  - `okrs/okrs.json` — 3 objectives, 8 key results for Q3-2026.
  - `finops/` — cloud spend vs budget, unit economics, commitments, and waste.
  - `quality/` — quality signals per squad per sprint, the shift-left practice scorecard, and the architecture decision log with two overdue decisions.
  - `career/` — the team-lead competency ladder and each lead's assessment against it.
  - `risks/register.json` — the standing risk register (3 tracked risks).
  - `retros/2026-S16-retro.md` — the prior department retro, for the continuity check.
  - `support/tickets.json` — a 342-ticket backlog in 9 clusters.
  - `runbooks/payment-webhook-backlog.md` — the one runbook that exists.
- **Templates** (`templates/`) — exec brief (with board mode), 1:1 agenda,
  coaching framework, post-mortem, ops calendar, OKR scorecard, ADR, growth plan,
  risk register, retro, support triage.
- `.gitignore` excluding `.untracked/`.
