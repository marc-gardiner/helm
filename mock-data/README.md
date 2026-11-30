# mock-data — the fictional department Helm runs against

Everything here is invented. It models one engineering department ("Helm
Engineering") so every skill can be exercised end-to-end. It is Helm's **test data**:
`helm.config.example.toml` points every source key at a file here (the key for each
file is in `docs/SOURCES.md`). A real department is wired up in a git-ignored
`helm.config.local.toml` instead; skills never read this folder directly.

The data is deliberately **interconnected** — one root-cause story runs through all
of it. Platform's slow release cadence is the critical-path risk on the Unified
Checkout initiative, which is the linked initiative for the quarter's headline OKR.
Growth's over-limit WIP shows up again as the largest cloud-cost waste line and its
top tech-debt item. Ledger's QA engineer leaving is the root of the quality
decline, the payment-delay support cluster, and a tracked risk. A good skill run
connects these, not just reports each file. The full through-line is at the bottom
of this file.

## Files

| Path | What it holds |
|---|---|
| `org.json` | Squads, leads, headcount, reporting line, fully-loaded people cost, sprint calendar; per-squad team type, lead span, cognitive load, and the `depends_on` / `consumed_by` interaction edges |
| `architecture/service-map.json` | Services and capabilities by shape (product-slice / platform-capability), owning squad, consumers, cross-team friction edges — the Conway's-law input for `org-design` |
| `metrics/dora.json` | Deploy frequency, lead time, change failure rate, MTTR, throughput, cycle time — per squad per sprint (S15–S18) |
| `metrics/flow.json` | WIP vs limit, cycle time, planned vs completed, context-switch index — per squad per sprint |
| `metrics/standards.json` | Test coverage, review turnaround, release-governance adherence, unreviewed merges — per squad per sprint |
| `initiatives/unified-checkout.json` | The live cross-squad initiative: milestones, dependency chain, critical path, launch commitment, linked OKR, open decisions |
| `incidents/INC-241.md` | Clean post-mortem — the reference standard |
| `incidents/INC-247.md` | Post-mortem with gaps — no real root cause, unassigned actions, no follow-up, no runbook |
| `incidents/INC-252.md` | No post-mortem — a pasted Slack thread only |
| `incidents/oncall-rota.json` | 4-week rota + responder pools. Growth pool is 2 people; one week is unassigned |
| `runbooks/*.md` | Runbooks, one per file: service, owner, last reviewed, symptoms, checks, mitigation, escalation. One today: Ledger's payment-webhook backlog, reviewed after INC-241 |
| `leads/*.md` | One profile per team lead: strengths, growth areas, active coaching thread, 1:1 cadence, current squad context |
| `vendors/vendors.json` | 8 service agreements / SaaS licenses: cost, seats, utilisation, renewal + notice dates, auto-renew, owner |
| `calendar/business-events.json` | 90-day horizon of governance, planning, financial, delivery, people, and vendor events, including the release freeze (one multi-day event, `freeze: true`, 2026-09-14 → 2026-09-27) |
| `okrs/okrs.json` | 3 objectives, 8 key results for Q3-2026: baseline / current / target, owner confidence, linked initiative |
| `finops/cloud-spend.json` | Monthly spend vs budget, by squad and by service (May–Aug) |
| `finops/unit-economics.json` | Cost per transaction and per active customer over time |
| `finops/commitments.json` | Savings Plans / Reserved Instances: coverage, expiry, decision dates, recommendations |
| `finops/waste.json` | Identified waste items with $/month, owner, remediation effort and risk |
| `quality/quality-signals.json` | Escaped defects, flaky-test rate, mutation score, suite runtime, broken-main builds — per squad per sprint; plus escaped-defect root-stage for S18 |
| `quality/shift-left.json` | Six pre-code quality checks (yes/partial/no) per squad, with trend and the mechanism behind each squad's defect numbers |
| `quality/adr-log.json` | Architecture decision log: accepted, superseded, and two overdue `proposed` decisions (ADR-017 CI runners, ADR-018 experiment wrapper) |
| `quality/tech-debt.json` | Tech-debt register: interest / principal per item, what's already funded; investment ratio actual vs 20% target, by squad |
| `career/lead-ladder.md` | The 3-level, 5-dimension competency ladder for team leads |
| `career/lead-levels.json` | Each lead's current assessment against the ladder: scores, target level, promotion readiness, gap, retention risk |
| `career/engineer-ladder.md` | The 4-level (E2–E5), 4-dimension competency ladder for engineers |
| `career/engineers.json` | 23-engineer roster: squad, level, tenure, growth focus, promotion readiness, flight risk |
| `career/retention-signals.json` | Flight-risk watch list with the signals behind each, tenure distribution, YTD attrition (regretted / non-regretted) |
| `knowledge/ownership.json` | Critical systems × owners × depth; raw and effective bus factor; 3 systems at bus-factor-1 |
| `security/posture.json` | SOC 2 / PCI status, vuln backlog vs SLA, control coverage, pen-test currency, security-review bottleneck |
| `meetings.json` | The recurring meeting rhythm: cadence, person-cost, decisions owned, Marc's attendance; the "missing meeting" observations |
| `planning/capacity.json` | FY27 Q1 capacity model per squad in engineer-sprints (gross minus on-call, BAU, meetings, leave, ramp) |
| `planning/roadmap-candidates.json` | 7 FY27 candidate initiatives with size, priority, per-squad split (`squad_split`), dependencies, value. 3 are debt paydown (19 sprints, funded from the debt reservation); feature demand 62 vs 67 debt-adjusted capacity, with Platform over |
| `hiring/pipeline.json` | 3 open reqs with funnel state, funnel benchmarks, interviewer pool, the FY27 headcount ask |
| `vendors/usage-history.json` | 6 months of per-vendor utilisation, for the trend analysis in `vendor-renewals` |
| `risks/register.json` | The 3 risks leadership already tracks, with likelihood/impact, mitigation, early-warning signal, and act-by date |
| `retros/2026-S16-retro.md` | The previous department retro — its 4 action items are the continuity check for the next retro (most did not land) |
| `support/tickets.json` | Support backlog (342 open) grouped into 9 clusters, with severity/tier/trend/reopen metadata and links to the incident or initiative addressing each |
| `commitments/todo.json` | Marc's TODO list: 30 items (26 open, 4 Done kept as evidence) with section, do/due dates, `quick`, sub-items, and links to onboarding goals, ADRs, incidents and people. Some titles name a group meeting ("Platform sync: ...") |
| `one-on-ones/*.json` | One 1:1 file per person: manager (`vp-morgan`), two leads (Priya, Tomás), two skip-level engineers (Bella, Devi), one peer (`pm-lee`). Open topics and follow-ups each cite a source line; leads and skips carry private-only `performance_notes` |
| `transcripts/*.md` | Two meeting transcripts: a header block (date, attendees, `fact: <line> \| <text>` lines) and numbered utterance lines |
| `calendar/events.json` | Two weeks of Marc's calendar (2026-08-31 to 2026-09-11): 56 events, recurring series, focus blocks, organizers from Engineering, Product and the VP, a `recorded` flag on some |
| `plan/onboarding.json` | Marc's 30/60/90 onboarding plan from `vp-morgan` (start 2026-07-06): 8 goals with evidence rules and linked TODO items, 4 measures |
| `people/names.json` | The private id → display-name map for every person id in the mock world, plus 3 fictional customer names |
| `people/leave.json` | 10 booked leave periods, most around the 2026-09-14 → 2026-09-27 release freeze (the freeze itself is in `calendar/business-events.json`) |
| `people/dates.json` | Start dates (matching stated tenure) and optional birthdays for 28 people, with an `opt_out` flag |
| `credentials/expiry.json` | 6 expiring API tokens, certificates and keys, with the owning squad |
| `principles.json` | 6 engineering principles (P1–P6) and the 2 initiative tests (T1, T2) |

`career/engineers.json` also carries a `performance` field on every record. It is a Drop field: the loader removes it, no skill reads it, and `check-fixtures.py` fails if any other fixture carries a `performance` field (a JSON key at any depth, or a line in a Markdown fixture's header block).

### Operations, delivery and code files (added for `plans/todo-list-features.md`)

| Path | What it holds |
|---|---|
| `incidents/escalations.json` | 13 top-priority escalations over 90 days (Ledger 5, Platform 4, Mobile 4), with first response, updates, status history, linked tickets and incidents; derived pickup hours and time in status |
| `incidents/reviews.json` | 4 PIR/RCA pages and their 13 actions, each matched (or not) to a ticket |
| `policies/incident.json` | The escalation policy: pickup SLA and update interval per priority, which priorities need a channel, severity triggers and who they pull in |
| `alerts/rules.json` | 9 alert rules: owner, route, fires and actions in 30 days. No crash-rate alert for mobile (see INC-252) |
| `work/tickets.json` | 74 tickets for the 4 squads: S16-S18 sprint work, escalation fixes, review actions, backlog |
| `work/boards.json` | One board per squad: what it orders by, columns, WIP limits. Growth orders by creation date |
| `repos/settings.json` | 9 repos: branch protection, required checks, Dependabot, CODEOWNERS, PR template, branch count, workflow files |
| `quality/sonar.json` | One code-quality project per repo: gate, conditions, coverage, issues, scanner version, mutation score (Ledger, Platform) |
| `quality/flaky-tests.json` | 15 flaky tests over 30 days: repo, team, owner team, runs, flaky failures (failed, then passed on retry), first seen, quarantined. Per test run, so not the same unit as `flaky_test_rate_pct` in `quality-signals.json`; the teams rank the same way |
| `ci/usage.json` | August CI minutes and cost by repo, workflow and runner, the rates, and the 34 runs the totals come from |
| `decisions/decisions.json` | 3 decision records and 2 notices of intent, with principles upheld or broken and linked tickets |
| `org/ownership-claims.json` | 66 ownership claims from CODEOWNERS, repo pages, the data-flow diagram and the team-topology config (repos, paths, systems, workstreams, people) |
| `release/checklists.json` | 5 team checklists (seven stages each) and 5 releases with the steps done, evidence and skip reasons |
| `security/findings.json` | 5 findings from the repo maps, with owner team and ticket where known |
| `code/activity.json` | 11 code modules: 90-day churn, defect fixes, owner, co-change |
| `support/trends.json` | 13 weeks (2026-06-01 to 2026-08-30) of support tickets and CSAT for 5 products, and which repos, teams, support clusters and escalation products each covers. The four August weeks hold the `support/tickets.json` clusters' tickets |
| `code/pull-requests.json` | 38 pull requests: 36 merged 2026-07-06 to 2026-08-31 and 2 still open, with author, team, the release that shipped each (versions from `release.checklists` where they exist), and 6 revert pairs |
| `tools/ai-adoption.json` | 4 AI tools: seats, SDLC stages, 30-day active users where an export exists |

Through-line hooks: ESC-104 is INC-241 and ESC-111 is INC-252; REV-04's untracked crash-rate alert is why INC-252 was found from store reviews; the `payments-api` ownership conflict is through-line 16; NOI-003 is the CI-runner spike that stalled after the S16 retro (ADR-017); DEC-004 (defer the Ledger QA backfill) is the decision behind through-line 7; the activity-feed duplicate pair is the dashboard-latency cluster nobody prioritised. In `code.pull-requests`, `mobile-app#314` (analytics SDK 3.0, shipped in mobile-4.2.0) is the INC-252 crash and `mobile-app#320` reverts it; `web-checkout#241` (decline codes, shipped 2026-08-18) is reverted by a hotfix the day after ESC-112; Platform's revert `auth-service#416` waits for the auth-v2-cutover batch (through-line 1); `ci-pipeline#77` is NOI-003's idle spike.

## Conventions

- **Dates** are ISO `YYYY-MM-DD`. "Today" for the fixtures is **2026-09-01**.
- **Money** is USD, plain numbers, no formatting.
- **Sprints** are `2026-Snn`. History runs S15–S18; S18 ended 2026-08-28. Sprints run Monday to Friday.
- **Squad ids**: `ledger`, `platform`, `growth`, `mobile`. **Lead ids** are file
  basenames in `leads/` (e.g. `tomas-guerrero`).
- **Direction**: metrics where lower is better carry `"direction": "lower-is-better"`.
- Dept averages are headcount-weighted unless a skill says otherwise.

## The through-line (for skill authors)

1. **Platform** batches releases → lead time 120h, deploy freq ~1/week.
2. That makes **auth-service-v2** the slipping critical-path node on **Unified Checkout**.
3. Unified Checkout is the linked initiative for **O1-KR1**, now at risk, with an external launch commitment on 2026-09-22.
4. **Ledger** let shift-left QA slide under delivery pressure → CFR 8%→22%, coverage 78%→67% → drags **O2-KR2**.
5. **Growth** runs at ~2x WIP → cycle time up, quality down, and its non-prod infra is the top **waste.json** line → drags **O3-KR2**.
6. The **Datawatch** renewal (40% utilised, notice due 2026-09-11) and the **Savings Plan** re-up (due 2026-09-30) are the near-term money decisions, both landing in a crowded September on the calendar.
7. **Ledger's** rising CFR has a quality mechanism: the embedded QA engineer left in June and was not backfilled, so shift-left practice regressed (`quality/shift-left.json`) and escaped defects climbed 2→9 (`quality/quality-signals.json`).
8. Two architecture decisions are **overdue**: ADR-018 (experiment-wrapper build vs buy, needed 2026-09-10, blocks the at-risk milestone) and ADR-017 (CI runner strategy, tied to the GitFlow CI renewal).
9. **Leads' growth**: Priya is TL2→TL3 blocked on delegation; Tomás is a new TL1; Dana is stalled at TL2 on delivery execution; Kai is TL2→TL3 needing one org-level stretch. See `career/lead-levels.json`.
10. **Support corroborates everything**: the payment-delay cluster tracks Ledger's CFR climb, the crash cluster is INC-252, the checkout cluster is the customer-side case for finishing Unified Checkout, the login cluster is fixed by auth-service-v2. The one unforced error is a rising dashboard-latency cluster (N+1 query) nobody has prioritised.
11. **The last retro (S16) mostly didn't stick**: Growth WIP cap not held (went 14→17), Ledger QA backfill not done, CI runner spike stalled into an unowned ADR, weekly update lapsed. Continuity is the story `retro` should tell.
12. **FY27 planning is the frame for v2**: the candidates total 81 sprints against 84 net. Three of them (ci-overhaul 8, ledger-reliability 6, warehouse-migration 5 = 19) are debt paydown: they draw on the debt reservation, not on feature capacity, and are counted once. Feature demand (62) fits the debt-adjusted capacity (67); the paydown overruns the reservation (17) by 2. Must-do alone (SOC 2, pricing-revamp, Unified Checkout phase 2 = 46) takes most of the feature budget. `squad_split` puts the work on squads, and Platform is the binding constraint: 21 sprints of demand against 15 net, and its must-do share alone (13) is over its 12 feature sprints. Every other squad's feature share fits. Something gets cut, deferred, or hired for — and the headcount ask, which rests on Platform, is due with the budget on 2026-09-30.
13. **Knowledge is concentrated because it was never handed off**: payment-intents (Priya), CI pipeline (Tomás, now a lead), data warehouse (Ivan, no secondary) are bus-factor-1. Same root cause as the delegation coaching and the retention watch list — fixing the delegation fixes the bus factor.
14. **Security has a live deadline**: the SOC 2 Type II observation period logged an exception from INC-247 (unreviewed emergency change); remediation is due 2026-10-01 and $800k ARR is gated on Type II. The pen test is overdue and unbudgeted.
15. **The operating rhythm has a hole**: no meeting owns weekly cross-squad delivery-risk tracking, which is why auth-service-v2's slip was invisible until a retro. `meetings.json` observations spell this out.
16. **The team shape is the root of the cross-team friction**: `payment-intents-api` is a platform capability ("the API other squads build on") owned solely by Ledger's lead — a stream team hosting platform work, single-owned, on the checkout critical path. The experimentation platform (also on the checkout critical path) and the data warehouse are the same pattern inside Growth: three platform-shaped capabilities in stream teams. `architecture/service-map.json` maps every consumer edge; the friction the other skills report as scheduling problems (`flow-audit` dependencies, `capacity-plan`'s Platform constraint, `knowledge-map`'s bus-factor-1s) is one structural fault seen from different angles. `org-design` names it and frames the fix.

## Planted for tests

Items planted on purpose so a skill's "done when" check has something definite to find. `check-fixtures.py` guards most of them (counts, ids and dates), so an edit that removes a plant fails the fixture check.

### People, calendar and commitments

| Key | Planted item | Expected result |
|---|---|---|
| `credentials.expiry` | `CRED-02`: payment gateway settlement API token (Ledger), expires 2026-10-19 | The only credential inside the 90-day view (48 days out). `CRED-04` (2026-12-14) is just outside it |
| `people.dates` | `lee-park` started 2021-09-21 | The only work anniversary in the 90-day window: 5 years on 2026-09-21 |
| `people.dates` | `sam-okafor`, `opt_out: true`, 4-year anniversary 2026-09-10 and birthday 10-03 | Must not appear in any shout-out draft. The only birthday that should appear in the window is `devi-menon` (10-14) |
| `people.leave` | `lee-park` on leave 2026-09-09 to 2026-09-11, while Platform primary on call for the week of 2026-09-08 | The only on-call week whose on-call person is on leave (the rota says "Lee Park"; `people.names` maps it to the id) |
| `calendar.business-events` | `release-freeze-2026-09`: the one event with `freeze: true`, 2026-09-14 to 2026-09-27 | The freeze window `release-readiness`, `capacity-plan` (hours) and `incident-review` (on-call cover) read; `--freeze` overrides it. It equals `planning.capacity`'s hours-view window, and touches rota weeks 2026-09-08, 2026-09-15 and 2026-09-22. In the 14-day internal view (`leads-note`) it is one of 20 items |
| `people.leave` | Leave inside the freeze (weekdays 2026-09-14 to 2026-09-25) | Working days lost per team: Growth 10, Mobile 7, Ledger 6, Platform 2 (80 / 56 / 48 / 16 hours at 8 hours a day) |
| `commitments.todo` | 30 items: 26 open, 4 in `Done` (`T-026` to `T-029`); 8 `quick` (`T-002`, `T-007`, `T-009`, `T-015`, `T-016`, `T-023`, `T-025`, `T-029`); `T-023` is a sub-item of `T-022` | Counts as stated |
| `commitments.todo` | Group meetings named in open item titles | "Platform sync": `T-007`, `T-008`. "Product / Eng weekly sync": `T-009`, `T-030`. "Architecture forum": `T-006`. "Incident review": `T-014`. "Department leads standup": `T-021` |
| `meetings.transcripts` | `2026-08-31-product-eng-sync.md` | Decision at line 12 (launch stays 2026-09-22; fall back to 2026-10-06 only if auth-service-v2 misses 2026-09-11). Actions: line 14 (`tomas-guerrero`, daily auth-service-v2 status until launch) and line 16 (`priya-raman`, contract freeze in writing by 2026-09-04) |
| `meetings.transcripts` | Line 18 of the same transcript: the headcount ask is needed by 2026-09-23 | Contradicts `T-004` in `commitments.todo` (due 2026-09-30); a digest proposes moving the due date |
| `meetings.transcripts` | `2026-08-27-leads-standup.md` | Facts only, no decision. Line 4 backs up Lee's leave; line 8 the unassigned on-call week of 2026-09-15 |
| `people.one-on-ones` | 6 files: manager `vp-morgan`, leads `priya-raman` and `tomas-guerrero`, skips `bella-cruz` and `devi-menon`, peer `pm-lee` | Every agenda topic cites a `source` line. `performance_notes` (4 files) and `framework_notes` (2 files) never appear outside private-tier `growth-plan` / `attrition-watch` output |
| `plan.onboarding` | 8 goals | Done: `G30-1` (`T-026`), `G30-2` (`T-027`), `G60-1` (`T-028`). Open: `G60-2` (1 of the 4 weekly updates done), `G90-1`, `G90-2`, `G90-3`. No evidence: `G60-3` (no linked items and no calendar series for it). The day-60 deadline is 2026-09-04; day 90 falls on a Sunday, so its deadline is 2026-10-02 |
| `calendar.events` | Week 1 (2026-08-31 to 09-04) is fragmented | Week 1: 34 events, 8 one-to-ones spread over 4 days at different times, 4.5 focus hours. Week 2: 22 events, 6.5 focus hours |
| `calendar.events` | Recording and organizers | The leads standup is recorded 0 of 10 times; Platform sprint planning, the Product / Eng sync, the architecture forum and the sprint review are recorded; incident review and the retro are not. Meetings booked by organizer (meetings only: focus blocks and declined events don't count): Engineering (`marc` 29, leads 5, `jomo-adeyemi` 1), Product (`pm-lee` 6), the VP (`vp-morgan` 6) |
| `people.names` | 31 person ids, including `marc`, `vp-morgan` (Morgan Hayes), `pm-lee` (Jordan Lee); customers Kestrel Freight, Marlow Dental Group, Opal Street Bakery | The leak check catches each name. One `incidents.escalations` record must carry the customer "Kestrel Freight" |
| `principles` | `P2` (no batching beyond a week), `P4` (buy commodity), `P6` (platform owner for shared capabilities) | Platform's release batching breaks `P2`; ADR-018 is a `P4` decision; `payment-intents-api` inside Ledger breaks `P6` |
| `career.engineers` | A `performance` field on all 23 records | The loader drops it: `load-source.py career.engineers` prints no `performance` field. No other fixture carries one |
Expected results a test should find in the fixtures. "Today" is 2026-09-01; open escalations are measured to 2026-09-01T00:00:00Z. The numbers were computed by script from the files, not by hand; `scripts/check-fixtures.py` checks the fields, cross-references and stated figures they rest on.

### Operations, delivery and code keys

| Key | Planted item | Rule | Expected result |
|---|---|---|---|
| `incidents.escalations` | P1 pickup breach | first_response - created > `pickup_sla_hours` | exactly 1: **ESC-107** (P1, 2.25 h vs 1 h). No P2 breaches |
| `incidents.escalations` | Update gap | longest gap between first response, updates and resolved (or now) > `update_interval_hours` | exactly 1: **ESC-105** (P2, 40 h vs 24 h) |
| `incidents.escalations` | No channel | priority in `channel_required` and no `channel` | exactly 1: **ESC-110** |
| `incidents.escalations` | Counts | | 13 escalations, 2026-06-09 to 2026-08-28; P1 5, P2 8; bug 6, integration 3, performance 2, data 1, outage 1; 1 open (ESC-113) |
| `incidents.escalations` | Customer name (leak check) | `customer` field | exactly 1: **ESC-104**, `Kestrel Freight` |
| `incidents.reviews` | Action follow-through | ticket done = done; not done and not updated for 30+ days = stale; other not-done = open; no ticket = never tracked | **done 4** (LED-110, LED-111, LED-104, PLT-202), **open 3** (LED-112, PLT-205, MOB-402), **stale 3** (LED-103, PLT-206, MOB-403), **never tracked 3** (REV-02 reconciliation alert, REV-03 auth runbook, REV-04 crash-rate alert); 13 actions in 4 reviews |
| `alerts.rules` | Unrouted alert | no `owner_team` and no `route` | exactly 1: **AL-07** (warehouse ingest lag) |
| `alerts.rules` | Noisy alert | `fires_30d` >= 50 and `actioned_30d` <= 2 | exactly 1: **AL-06** (88 fires, 1 actioned) |
| `work.tickets` | Duplicate pair | near-identical summary, same component | **GRW-315 / GRW-316** (`activity-feed`); no other pair of summaries is over 0.7 similar |
| `work.tickets` | Stale | not done and no update for 90+ days | 6: LED-130, PLT-208, PLT-216, GRW-317, GRW-318, MOB-420 |
| `work.tickets` | Planned with no activity | status `Planned` and updated = created | 3: LED-131, PLT-217, GRW-319 |
| `work.tickets` | Missing acceptance criteria | `has_acceptance_criteria` false | 12 in all; 8 not done: LED-130, LED-131, PLT-217, GRW-304, GRW-311, GRW-315, GRW-319, MOB-420 |
| `work.tickets` | Stuck | in-progress category and over 10 days in the current status | 4: PLT-205 (In Progress 29), LED-125 (Blocked 14), GRW-307 (In Review 13), PLT-212 (In Review 11) |
| `work.tickets` | Assignee outside the team | assignee's squad (career.engineers / org leads) differs from the ticket's team | exactly 1: **LED-125** (owen-blake, Platform) |
| `work.tickets` | Escalation-linked tickets | tickets an escalation links (all labelled `escalation`) | 13, one per escalation |
| `work.boards` | Board order | `order_by` | Growth orders by `created` (not rank or priority) |
| `repos.settings` | Protected branch without the quality gate | protected branch whose `required_checks` lack `sonar/quality-gate` | exactly 1: **auth-service** `main` |
| `repos.settings` | Release branch not scanned | protected `release/*` that no sonar workflow's `branches` includes | exactly 1: **settlement-engine** `release/*` |
| `repos.settings` | Dependabot off | `dependabot_alerts` false | **data-pipelines** |
| `repos.settings` | No CODEOWNERS | `codeowners` false | **ci-pipeline** |
| `repos.settings` | No PR template | `pr_template` false | **experimentation** |
| `repos.settings` | Too many branches | `branch_count` > 50 | **growth-web** (87) |
| `repos.settings` | No cancel-in-progress | workflow `cancel_in_progress` false | **growth-web** `ci.yml` |
| `repos.settings` | Full-history checkout | workflow `fetch_depth` 0 | **payments-api** `release.yml` |
| `repos.settings` | Windows runner | workflow `runner_os` windows | **ci-pipeline** `tools.yml` |
| `quality.sonar` | Condition that can't fail | `new_coverage lt 0` (coverage is never below 0) | exactly 1: **helm-eng_growth-web**, gate "Growth fast lane" |
| `quality.sonar` | Scanner version drift | `scanner_version` | 5.0.1 on 6 projects; 4.8.0 on experimentation and data-pipelines; none stated for ci-pipeline |
| `ci.usage` | Waste minutes | minutes of superseded runs + minutes of duplicate runs | **106** = superseded 62 (growth-web 60, payments-api 2) + duplicates 44 (payments-api `pr-checks.yml`). Total 485 minutes, $11.04 |
| `ci.usage` | Windows premium | Windows minutes x (windows rate - linux 2-core rate) | 100 minutes, **$0.80** |
| `decisions` | Notice with no activity | notice whose linked tickets were last updated 90+ days ago | **NOI-003** (PLT-208, last updated 2026-05-12, 112 days). NOI-002 is active (8 days) |
| `decisions` | Breaks a principle | `principles[].stance` = breaks | **DEC-004** breaks `P3` (quality gates block the merge) |
| `org.ownership-claims` | Conflicts | two sources name different non-null owners for one unit | exactly 3: **repo payments-api** (CODEOWNERS ledger vs team-topology platform), **path mobile-app/sdk/analytics/** (CODEOWNERS growth vs team-topology mobile), **system experimentation-platform** (repo page growth vs data-flow diagram platform) |
| `org.ownership-claims` | No owner anywhere | every claim's `owner_team` is null | exactly 1: **system checkout-flow** |
| `org.ownership-claims` | Roster drift | person claims vs career.engineers + org leads | in claims, not on the roster: **jo-reyes** (left in June); on the roster, not in claims: **sam-okafor** |
| `org.ownership-claims` | Claim on a repo that isn't there | repo claim not in `repos.settings` | **legacy-billing** (archived; team-topology config only) |
| `release.checklists` | Release with no go/no-go owner, spanning teams | release's checklist has no `go_no_go_owner` | **auth-v2-cutover** (ledger + platform, 2026-09-10, platform checklist) |
| `release.checklists` | No rollback step | `has_rollback` false | the **platform release** checklist (so both flags fire on auth-v2-cutover) |
| `release.checklists` | No post-release monitoring | `has_post_release_monitoring` false | the **mobile release** checklist (mobile-4.2.0 shipped without it) |
| `release.checklists` | Skipped on purpose | step with `skipped_reason` | ledger-2026.08.2 and growth-2026.08.3 each skip "tester entry" |
| `release.checklists` | Release inside the freeze | release `date` inside the freeze event in `calendar.business-events` (2026-09-14 to 2026-09-27) | exactly 1: **checkout-2026.09.22** (Ledger checklist, four teams, go/no-go owner set). Its `work.tickets` fix version holds LED-123, LED-126, MOB-416, MOB-418; only **MOB-418** is risky (not started), so freeze readiness proposes holding it |
| `work.tickets` | Rollout of auth-v2-cutover | tickets with fix version `auth-v2-cutover` | PLT-205, PLT-212, PLT-215: 0 of 3 done, 0 of 2 test steps evidenced, 9 days to the 2026-09-10 target |
| `release.checklists` | Shipped without rollback evidence | required step with neither evidence nor a skip reason on a shipped release | growth-2026.08.3: 4 (handoff, PO sign-off, rollback plan, monitoring); mobile-4.2.0: 1 (rollback plan) |
| `security.findings` | No ticket | no `ticket` | exactly 1: **SF-03** |
| `security.findings` | No owner team | no `owner_team` | exactly 1: **SF-02** |
| `code.activity` | Hot spots vs support pain | hot = churn_90d >= 40 and defects_90d >= 5; pain = mapped support cluster count >= 20 (map: `CODE_SUPPORT_MAP` in `scripts/check-fixtures.py`) | hot 5, pain 5, **match 3** (payments-api/src/webhooks/, web-checkout/src/decline/, mobile-app/sdk/analytics/); hot without pain 2 (ci-pipeline/runners/, experimentation/src/assignment/); pain without a hot spot 2 (auth-service/src/refresh/, growth-web/src/activity-feed/) |
| `code.activity` | Cross-team co-change | co_change between modules owned by different teams | 2 pairs: web-checkout/src/decline/ <-> auth-service/src/refresh/ (9), experimentation/src/assignment/ <-> mobile-app/sdk/analytics/ (12) |
| `tools.ai-adoption` | No usage data | no `usage` block | exactly 1: **TestForge** (10 seats). Others active/seats: CodeMate 21/27, ReviewLens 4/12, SpecDraft 5/5 |
| `quality.flaky-tests` | Totals and rates | flaky failures ÷ runs, one decimal, halves up | 15 tests, 221 flaky failures in 5830 runs: **3.8%**. Growth 143/2575 **5.6%**, Ledger 46/1560 **2.9%**, Mobile 23/915 **2.5%**, Platform 9/780 **1.2%**. Highest repo rate data-pipelines 11.7% (7 of 60 runs) |
| `quality.flaky-tests` | Worst tests | most flaky failures; ties to the higher rate, then id | **FT-01** 58, **FT-02** 41, **FT-07** 24, **FT-03** 22, **FT-11** 12 |
| `quality.flaky-tests` | Quarantine | `quarantined` true | 4: FT-02, FT-05, FT-08, FT-11. First seen 90+ days before 2026-09-01: FT-01, FT-02, FT-05, FT-11 (so three quarantined tests are also chronic) |
| `quality.flaky-tests` | Ownership | `owner_team` null; `owner_team` not `team` | no owner: **FT-05** (data-pipelines). Owned by another team: **FT-06** (growth-web, Platform) and **FT-13** (mobile-app, Growth: the disputed `mobile-app/sdk/analytics/` path) |
| `quality.flaky-tests` | Interest score (`tech-debt`) | team flake rate: above 5% = 4, 2% to 5% = 3, above 0 = 2, none = 1 | Growth 4 (TD-06), Ledger 3 (TD-01 stays 5 on CFR), Mobile 3 (no register item: propose one), Platform 2 |
| `code.pull-requests` | Merge to release per team | median days from `merged` to `released`, over merged PRs (reverts too) that are released | ledger **4**, platform **9.5** (slowest: it batches), growth 5, mobile 8 |
| `code.pull-requests` | Revert rate per team | reverted changes ÷ changes (a change is a merged PR that is not itself a revert) | ledger **25%** (2 of 8: payments-api#487, web-checkout#241), growth 22% (2 of 9), mobile 20% (1 of 5), platform 14% (1 of 7) |
| `code.pull-requests` | Reverts merged, not released | a revert PR with `merged` set and `released` null | 3: **auth-service#416** (20 days, waits for auth-v2-cutover), growth-web#667 (5 days, no release planned), mobile-app#320 (4 days; users were rolled back in the store) |
| `code.pull-requests` | PR with no team | `team` null (author outside the squads) | exactly 1: **ci-pipeline#72** (`marc`), counted in no team figure. It is the plan owner's first merged PR: 2026-07-15, **9 days** after `plan.onboarding`'s start, inside day 30 |
| `support.trends` | Release × product pairings (`support-triage impact`, `scripts/release-impact.py`) | 3 weeks before the release week vs the release week + 2; worse at tickets +25% or CSAT −5 points | 11 shipped releases (3 from `release.checklists`, 8 named only by released PRs), **13 pairings, 4 worse, 0 better**. Not shipped: auth-v2-cutover, checkout-2026.09.22 |
| `support.trends` | The sharp one | | **mobile-4.2.0 / mobile-app**: tickets 4.0 → 131.0 a week, CSAT 86.3 → 58.0 (−28.3), caveats: short after-window, reverted later `mobile-app#314` (INC-252) |
| `support.trends` | Worse, with caveats | | ledger-2026.08.2 / payments (+29%, CSAT −5.4; already rising, overlaps two Ledger releases); growth-2026.08.1 / dashboard (+34%; overlaps growth-2026.08.3; it shipped the activity-feed change behind the N+1 cluster); growth-2026.08.3 / dashboard (+44%; already rising, short after-window) |
| `support.trends` | No clear move | | the other 9, including mobile-4.1.3 (shipped clean, as the S16 retro says) and the checkout pairings around ESC-112 |
| `code.pull-requests` | Decision-log PR links | each `pr:` link in `decisions` looked up here | DEC-001: auth-service#418 merged 2026-08-27, not released (auth-v2-cutover); web-checkout#233 released 2026-08-04. NOI-003: ci-pipeline#77 open since 2026-05-04 (last touched 05-06, before PLT-208, so NOI-003 stays 112 days idle). NOI-002: **payments-api#540 not found** (planted dangling link) |

Commit vs done per squad per sprint, in story points. Committed = points of tickets whose `sprints` include the sprint; done = points of done tickets resolved inside the sprint's dates; escalation share = escalation-linked done points / done points.

| Squad | Sprint | Committed | Done | Escalation points done | Escalation share |
|---|---|---|---|---|---|
| ledger | 2026-S16 | 19 | 14 | 0 | 0% |
| ledger | 2026-S17 | 28 | 13 | 3 | 23% |
| ledger | 2026-S18 | 39 | 16 | 3 | 19% |
| platform | 2026-S16 | 24 | 8 | 3 | 38% |
| platform | 2026-S17 | 28 | 7 | 2 | 29% |
| platform | 2026-S18 | 38 | 11 | 3 | 27% |
| growth | 2026-S16 | 21 | 8 | 0 | 0% |
| growth | 2026-S17 | 29 | 16 | 0 | 0% |
| growth | 2026-S18 | 30 | 6 | 0 | 0% |
| mobile | 2026-S16 | 21 | 13 | 5 | 38% |
| mobile | 2026-S17 | 17 | 17 | 2 | 12% |
| mobile | 2026-S18 | 19 | 8 | 5 | 63% |

### Capacity hours and the paydown plan (E4, E21)

| Key | Planted item | Expected result |
|---|---|---|
| `planning.capacity` | `hours_view`: the freeze window 2026-09-14 to 2026-09-27 (10 weekdays, 80 hours per engineer), 8 committed packages, 1 dedicated item, scenarios `as-is` and `borrow-mobile` (deni-ok to Platform; Mobile takes the unassigned on-call week) | Headroom as-is: Growth 20, Ledger 62.7, Mobile 156.5, **Platform -48.5** (FTE gap 0.6). borrow-mobile: Growth 20, Ledger 62.7, Mobile 51.5, Platform 31.5. Uncovered on-call as-is 25 hours (`scripts/capacity-hours.py`) |
| `quality.tech-debt` | `paydown.packages`: PD-01, PD-03, PD-05, PD-06 | PD-05 has no reviewer; PD-01 and PD-05 have no cover; PD-01 (sam-okafor) and PD-06 (bella-cruz) are led by their team's most senior engineer, and only PD-01 lacks a cover. PD-01's domain `payments-api` is a planted ownership conflict, so the item's squad is used (`scripts/paydown-check.py`) |

### Planning, money and people rules (roadmap item 1, checked by `check-fixtures.py`)

| Key | Rule | Expected result |
|---|---|---|
| `career.lead-levels` | A dimension is short when it scores 1. Ready now = all five at 3; not yet = more than two short, or `current_level_solid` false; else 1-2 quarters. A label off the rule carries `readiness_override` (the rule's label and a reason) | Priya and Kai 1-2 quarters by the rule; Tomás not yet by the current-level clause (two short, three months into TL1); **Dana** not yet as a marked override (the rule gives 1-2 quarters; no delivery-execution progress in two quarters) |
| `career.retention-signals` | Every lead rated medium or high in `career.lead-levels` is on the watch list | 7 people on the watch list, including **kai-nakamura** (lead, medium) |
| `vendors.vendors` | Datawatch `pricing`: $65,000 platform fee + $460 a seat | 250 seats = $180,000; 120 seats = $120,200, saving **$59,800** ("~$60k") |
| `finops.cloud-spend` | `passthrough_lines.observability_passthrough` names Datawatch, and Datawatch's `billed_via` names the line | The same money: August $15,000 x 12 = $180,000. Count it once (`scripts/vendor-portfolio.py`, `scripts/finops-spend.py`) |
| `finops.commitments` | compute-sp-1yr at the stated 27.5% discount: lapse = committed x d / (1 - d); against August's run-rate only the extra coverage saves | Lapse +$25,034/month; run-rate saving **$6,336/month** (~$76k/yr); against a lapse $31,370/month (~$376k/yr) (`scripts/finops-spend.py`) |
| `finops.waste` | The note's gap after waste + the Savings Plan's run-rate saving + the search RI | **$6,364/month (3.0%) over budget**; $1,381 (0.7%) after the Datawatch right-size too (`scripts/finops-spend.py`) |
| `org`, `architecture.service-map` | Platform-shaped capabilities owned by a non-platform squad | **3**: payment-intents-api (Ledger), experimentation-platform and data-warehouse-and-pipelines (Growth); 2 on the Unified Checkout critical path |
| `planning.roadmap-candidates` | `debt_paydown` candidates (linked from `quality.tech-debt`) draw on the debt reservation; `squad_split` sums to each multi-squad candidate's size | Paydown 19 (ci-overhaul 8, ledger-reliability 6, warehouse-migration 5) vs reservation 17: over by 2. Feature demand **62** vs 67 debt-adjusted. Per squad (feature + paydown vs net): Ledger 17 + 6 vs 23, Platform 13 + 8 vs 15 (**over by 6**, binding), Growth 16 + 5 vs 26, Mobile 16 vs 20 |
