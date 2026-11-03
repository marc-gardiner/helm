# Changelog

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
