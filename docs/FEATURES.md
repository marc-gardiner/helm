# Helm — feature inventory

Every capability Helm has, what it reads, what it produces, and how to trigger it.
22 skills across the four pillars. All reports are written to the config's
`output_dir` (`.untracked/` in the example config; Markdown by default, HTML on request).

For how the project is built and how to add a skill, see `ARCHITECTURE.md`.
For the source keys skills read, see `SOURCES.md`; for the mock test data the
example config points at, see `../mock-data/README.md`.

---

## Pillar 1 — Delivery & Architecture Strategy

| Skill | What it produces | Trigger phrases | Reads |
|---|---|---|---|
| **flow-audit** | DORA + flow-health tables with trends, a cross-team dependency/critical-path Mermaid map, top-3 ranked interventions with owners | "flow audit", "where are we slow", "dependency map", "DORA review" | `metrics/*`, `initiatives/*`, `org.json` |
| **capacity-plan** | Capacity model in engineer-sprints, roadmap demand by priority, demand-vs-capacity reconciliation, options (cut/defer/hire/resequence), a recommendation | "capacity plan", "does the roadmap fit", "FY27 planning", "can we commit to X" | `planning/*`, `org.json`, `quality/tech-debt.json`, `hiring/pipeline.json` |
| **retro** | Data-grounded retrospective: what the metrics say happened, well/badly with blameless root causes, a mandatory check on the previous retro's actions, new checkable actions | "run a retro on X", "retrospective", "what did we learn from" | `metrics/*`, `quality/*`, `initiatives/*`, `incidents/*`, `retros/*` |
| **risk-scan** | Re-scored risk register plus newly surfaced risks (single-thread critical path, key-person, decision latency, threshold trends, timing collisions, sunk commitments, silent defaults), each with a leading indicator and act-by date | "what could go wrong with X", "project risk analysis", "risks we're not tracking" | `risks/register.json`, `initiatives/*`, `metrics/*`, `quality/*`, `career/*`, `vendors/*`, `calendar/*`, `finops/*`, `security/posture.json`, `knowledge/ownership.json`, `support/tickets.json`, `hiring/pipeline.json` |
| **architecture-decision** | `review` (ADR-log audit: overdue, uncovered, unenforced), `draft <slug>` (a full ADR with a shift-left gate), `gate <initiative>` (pre-sprint shift-left checklist per milestone) | "ADR review", "draft an ADR", "shift-left gate for X", "what architecture decisions are pending" | `quality/adr-log.json`, `quality/shift-left.json`, `initiatives/*`, `vendors/*` |
| **tech-debt** | Investment ratio (actual vs target, by squad), debt register scored by interest ÷ principal, what's already funded, paydown order tied to the capacity plan | "tech debt", "debt register", "are we paying down debt", "investment ratio" | `quality/tech-debt.json`, `planning/*`, `quality/quality-signals.json`, `finops/waste.json`, `metrics/dora.json` |
| **org-design** | `review`: current-state map (team type, span, cognitive load, cost), misplaced capabilities, unowned seams, a Conway's-law check, 2-3 target shapes with disruption cost and a recommendation. `draft <change>`: a full org-change proposal with options, costed people moves, a transition plan, and the decision for the VP | "is this the right team structure", "org review", "team topology", "should we reorg", "who should own X", "Conway's law check" | `org.json`, `architecture/service-map.json`, `knowledge/ownership.json`, `initiatives/*`, `planning/*`, `career/lead-levels.json`, `career/engineers.json` |

## Pillar 2 — People Management & Leadership Development

| Skill | What it produces | Trigger phrases | Reads |
|---|---|---|---|
| **one-on-one-kit** | Per-lead 1:1 agenda seeded with this fortnight's squad signals, a coaching framework (one growth area, 2-week experiment, Marc's part), optional SBI feedback draft | "prep my 1:1 with X", "coaching agenda", "growth feedback for X" | `leads/<id>.md`, `org.json`, `metrics/*`, `incidents/*`, `initiatives/*` |
| **growth-plan** | Development plan for a **lead or engineer**: ladder assessment, gap to target, quarter milestones, a stretch paired with dropped BAU, promotion-readiness call | "development plan for X", "promotion case for X", "is X ready for the next level", "IDP" | `career/*ladder.md`, `career/lead-levels.json`, `career/engineers.json`, `career/retention-signals.json`, `knowledge/ownership.json`, `leads/*` |
| **attrition-watch** | Flight-risk watch list ranked by risk × impact, each with signals + bus-factor exposure + a dated action; org tenure distribution and YTD attrition | "retention risk", "who might leave", "flight risk", "am I about to lose anyone" | `career/retention-signals.json`, `career/engineers.json`, `career/lead-levels.json`, `knowledge/ownership.json`, `leads/*` |
| **knowledge-map** | Systems by raw and **effective** bus factor (adjusted for lead status and flight-risk secondaries), ranked risk list, a knowledge-transfer plan using already-planned work as the vehicle | "bus factor", "knowledge map", "single points of failure", "what if X leaves" | `knowledge/ownership.json`, `career/engineers.json`, `career/retention-signals.json`, `career/lead-levels.json`, `initiatives/*`, `planning/*` |
| **hiring-kit** | `rubric <req>` (interview rubric + loop from the ladder), `onboarding <name> <req>` (90-day plan), `pipeline` (funnel health, interviewer load), `plan` (phased headcount plan vs roadmap demand) | "interview rubric for X", "onboarding plan for X", "pipeline health", "headcount plan", "how's hiring going" | `hiring/pipeline.json`, `career/engineer-ladder.md`, `career/engineers.json`, `planning/*`, `career/retention-signals.json` |

## Pillar 3 — Stakeholder & Operational Governance

| Skill | What it produces | Trigger phrases | Reads |
|---|---|---|---|
| **exec-brief** | Upward status brief, `--audience vp\|cto\|board`. VP/CTO: headline, initiative table (business consequence), reliability, decisions needed, metrics appendix. Board: OKR scorecard first, cost-vs-growth, 3 strategic risks with asks. Jargon-free above the appendix | "status for the VP", "board pack", "stakeholder update", "translate this for leadership" | everything |
| **incident-review** | Post-mortems scored against a rubric with gaps cited by line, on-call coverage + SPOF check, runbook health, a chase list (who Marc asks, by when) | "audit our post-mortems", "on-call coverage check", "runbook health" | `incidents/*`, `incidents/oncall-rota.json`, `runbooks/*`, `metrics/dora.json` |
| **ops-calendar** | 90-day forward calendar across all event types, decision windows (renewals inside notice, savings-plan expiry, launch go/no-go), collision detection, prep checklists | "what's coming up", "renewals due", "prep for the board meeting" | `calendar/*`, `vendors/*`, `initiatives/*`, `incidents/oncall-rota.json`, `finops/commitments.json`, `security/posture.json`, `quality/adr-log.json`, `leads/*` |
| **operating-rhythm** | Meeting cost in person-hours, decision-to-meeting map (**the gaps are the finding**), overlaps to merge, status meetings to make async, a proposed rhythm with the net hours change | "meeting audit", "too many meetings", "do we have the right meetings" | `meetings.json`, `initiatives/*`, `finops/*`, `incidents/oncall-rota.json` |
| **quality-review** | Quality-signal trends (escaped defects, flaky, mutation, build health), a shift-left scorecard tied to each squad's defect numbers, escaped-defect root-stage analysis, ranked interventions | "quality engineering audit", "shift-left check", "why is CFR up", "escaped defects" | `quality/*`, `metrics/standards.json`, `metrics/dora.json`, `incidents/*` |
| **security-posture** | `--audience eng\|board`. SOC 2 / PCI status and ARR gated, vuln backlog vs SLA (unowned criticals flagged), control-coverage grid, pen-test currency, review bottleneck, ranked risks, FY27 budget lines | "security posture", "are we SOC 2 ready", "vuln backlog", "compliance status" | `security/posture.json`, `incidents/INC-247.md`, `initiatives/*`, `calendar/*`, `hiring/pipeline.json` |
| **vendor-renewals** | Per-vendor utilisation trend, right-sizing savings, consolidation/overlap, build-vs-buy flags (tied to ADRs), negotiation leverage, a recommendation per vendor with its deadline and total annual saving | "renewal analysis", "are we overpaying for X", "vendor consolidation", "should we renew X" | `vendors/vendors.json`, `vendors/usage-history.json`, `finops/cloud-spend.json`, `quality/adr-log.json`, `calendar/*` |
| **support-triage** | Ticket clusters ranked by customer impact ÷ fix effort, top fixes with a business case, quick wins vs strategic fixes, attribution of work already in flight | "support backlog", "most impactful fixes", "what should we fix from support" | `support/tickets.json`, `incidents/*`, `initiatives/*`, `quality/quality-signals.json`, `metrics/dora.json` |

## Pillar 4 — Strategy & Finance

| Skill | What it produces | Trigger phrases | Reads |
|---|---|---|---|
| **okr-review** | `review`: scorecard (baseline→current→target, % to target), at-risk KRs traced to cause, confidence-vs-reality check, board narrative. `draft`: next quarter's OKRs from the roadmap plan + risks + standards gaps, with a squad-level cascade | "how are we tracking on OKRs", "okr scorecard", "draft next quarter's OKRs" | `okrs/okrs.json`, `initiatives/*`, `metrics/*`, `finops/unit-economics.json`, `planning/*`, `risks/register.json` |
| **finops-review** | Budget variance by squad and service with the top 3 drivers, unit economics (cost per transaction/customer), a costed and ranked optimization list, committed-spend decisions, a board paragraph | "cloud cost review", "where's the spend going", "budget variance", "savings plan decision" | `finops/*`, `vendors/vendors.json`, `org.json` |

---

## How skills compose

- **`exec-brief --audience board`** composes `okr-review` and `finops-review`.
- **`capacity-plan`** is the hub for planning: `tech-debt`, `hiring-kit plan`, and `okr-review draft` all feed it or read from it.
- **`risk-scan`** aggregates signals the specialist skills surface (`quality-review`, `attrition-watch`, `knowledge-map`, `architecture-decision`, `ops-calendar`) into one register.
- **`retro`** hands findings forward to `risk-scan`, `one-on-one-kit`, and `okr-review`.
- **`flow-audit`** (speed) and **`quality-review`** (what speed costs) are meant to be read together.
- **`attrition-watch`** and **`knowledge-map`** compound — a flight risk on a bus-factor-1 system is the top finding in both.
- **`support-triage`** brings the customer's view; its clusters corroborate `quality-review` and `risk-scan`.
- **`org-design`** reads the structural layer under `capacity-plan` (the binding constraint is a team-shape fact), `knowledge-map` (a misplaced capability and a bus-factor-1 share a root cause), and `flow-audit` (cross-team friction edges are Conway signals). A recommended team move is checked against `growth-plan` — does it give a lead the scope their next level needs.

## The through-line

The mock data encodes one root-cause story so the skills can be seen working together:

1. Platform batches releases → auth-service-v2 is the slipping critical path on **Unified Checkout** → the at-risk headline **OKR** → a booked campaign at stake.
2. Ledger traded away shift-left QA (a **retention** event — the QA engineer left) → CFR 8%→22% → the payment-delay **support** cluster → **RISK-02**.
3. Growth runs at 2x WIP → cycle time up, quality down → its non-prod infra is the top **FinOps** waste line → drags the cost **OKR** → its flaky suite is the top **tech-debt** item feeding its own BAU.
4. Knowledge is concentrated (Priya on payment-intents, Tomás on CI) because it was never handed off — the same root cause as the **delegation coaching** threads and the **bus-factor** findings.
5. FY27 roadmap demand is ~1.2x debt-adjusted **capacity**; the **security** posture has a SOC 2 exception gating $800k ARR and an unbudgeted pen test — both land in the same crowded late-September window on the **calendar** (budget 2026-09-30, SOC 2 remediation 2026-10-01).
6. Under all of it is a **team-shape** fault: `payment-intents-api` and the experimentation platform are platform-shaped capabilities owned by stream squads, both on the checkout critical path. The dependency friction, the Platform capacity constraint, and the bus-factor-1s are one structural problem seen three ways — `org-design`'s subject.
