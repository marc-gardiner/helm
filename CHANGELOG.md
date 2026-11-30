# Changelog

## [Unreleased]

Built `plans/riva-todo-features.md` on mock data: 8 new skills, 21 skill extensions,
27 new source keys, and a trust layer that every report goes through. Helm can now
read the kinds of records a department's TODO list, 1:1 files, calendar, escalation
tickets, repo settings and decision logs hold, and every report says how widely it
can be shared, checks its own numbers, and refuses to be shared if it carries private
sources or names. Real data still connects only through a git-ignored local config.

### Added

- **Trust layer.** `templates/_header.md` opens every report (config, as-of date, sharing tier, sources read) with a findings summary and ends with a Figures table whose fact ids and check commands `scripts/claims-check.py` re-runs. `scripts/drift-check.py` flags a fact that contradicts an earlier report. `scripts/share-check.py --share leads|manager` refuses a report built from a private source or one that names a person or customer (`scripts/leak-check.py`, reading `people.names`). (F2, F3)
- **`scripts/load-source.py`** — reads a key through the config, applies the source's `fields` rename map and the key's `Drop fields` (e.g. `performance` on `career.engineers`), loads UTF-8 with or without a byte-order mark, refuses a command with a write word. (change C)
- **`scripts/check-snapshot.py`** — validates the `world-model` snapshot: an owner is set only when every claim agrees or an answer is recorded; otherwise the unit is listed as a conflict.
- **27 source keys with fictional fixtures**, each with a tier and drop list in `docs/SOURCES.md` and a field-list check in `check-fixtures.py`: `commitments.todo`, `people.one-on-ones`, `meetings.transcripts`, `calendar.events`, `plan.onboarding`, `people.names`, `people.leave`, `people.dates`, `credentials.expiry`, `principles`, `checks.leak`, `checks.claims`, `incidents.escalations`, `incidents.reviews`, `policies.incident`, `alerts.rules`, `work.tickets`, `work.boards`, `repos.settings`, `quality.sonar`, `ci.usage`, `decisions`, `org.ownership-claims`, `release.checklists`, `security.findings`, `code.activity`, `tools.ai-adoption`. Every test plant is listed in `mock-data/README.md` "Planted for tests".
- **New skills:** `world-model` (N3, ownership snapshot, conflicts, unowned units, roster drift), `repo-standards` (N4, per-repo scorecard and changes since the last run), `backlog-health` (N5, stale/duplicate/bankruptcy rules and a ranked backlog), `release-readiness` (N6, checklist evidence, go/no-go owner, freeze readiness, rollout tracking), `project-charter` (N7, first version, with the principles gate), `meeting-digest` (N1, sourced facts, actions and proposed edits), `leads-note` (N2, the weekly note to the leads, drafts only), `ramp-tracker` (N8, 30/60/90 goals against evidence). Each has a template in `templates/`.
- **One script per computed number** (`escalation-stats`, `flow-stats`, `timeline-check`, `capacity-hours`, `bus-factor`, `paydown-check`, `goal-check`, `rhythm-stats`, `ops-dates`, `agenda-items`, `transcript-digest`, `leads-note-inputs`, `world-model`, `org-move`, `repo-standards`, `sonar-baseline`, `ci-usage`, `decision-status`, `principles-gate`, `release-readiness`, `charter-check`, `risk-signals`, `security-findings`, `backlog-health`, `ramp-tracker`, `manager-insights`, `okr-scorecard`, `ai-adoption`, `code-pain-match`). Each prints a table, `--json`, or one `--fact` value.
- **Tests:** `tests/features/` (one file per feature id, run by `run-tests.py`) and a short sample report per new mode in `tests/baseline/`, each passing the claims and drift checks, and the share check where the plan asks for it.

### Changed

- **`check-config.py`** — E8: a key in `docs/SOURCES.md` without a valid `Tier:` or `Drop fields:` line (change B); E9: a config that reads real data (the local config, a command or MCP source, or a path outside `mock-data/` and `tests/`) with an `output_dir` inside the repo, even a git-ignored one (change A); E1 now also covers a malformed `fields` map.
- **`CLAUDE.md` resolution rule** — keys with a `fields` map or drop list are read through the loader; every report uses the header, summary and Figures table; `--share` runs the share check; high-stakes reports get a challenge step.
- **Extended skills:** `incident-review` (E2, escalations as incidents: policy compliance, action follow-through, alert routing, escalation path, on-call cover vs leave), `flow-audit` (E3, dated team-level baseline and change, stuck tickets, commit vs done, board order), `capacity-plan` (E4, hours over a window and scenario compare), `one-on-one-kit` (E5, manager / skip-level / peer / meeting-prep modes), `growth-plan` (E6, HR-shape goal with milestones), `knowledge-map` (E7, loader, teaching pairs, hand-run compare), `hiring-kit` (E8, requisition case), `org-design` (E9, `move`), `quality-review` (E10, Sonar baseline), `security-posture` (E11, findings at the private tier), `architecture-decision` (E12, decision-log reconcile and principles gate), `exec-brief` (E13, `--audience manager`), `okr-review` (E14, source line per KR, retro mode), `ops-calendar` (E15, credentials, due dates, opt-out-aware shout-out draft), `operating-rhythm` (E16, personal fragmentation and a needs-their-OK layout), `finops-review` (E17, CI minutes), `vendor-renewals` (E18, AI tool adoption), `retro` (E1, timeline mode), `support-triage` (E19, code health vs customer pain), `risk-scan` (E20, leads version), `tech-debt` (E21, paydown staffing).
- **Groups** — skills that read `incidents.*` or `quality.*` now list their keys by name, so the new keys in those groups don't silently widen what they read.
- **`tests/test_equivalence.py`** — keys added after the config change are allowed widenings; files of new keys no longer count as "dropped" by an old folder glob.
- **Fixtures** — `career.engineers` records carry `performance` (dropped by the loader); `planning.capacity` has an `hours_view`; `quality.tech-debt` has paydown packages; `release.checklists` and `work.tickets` carry the freeze-window release.

### Fixed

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
