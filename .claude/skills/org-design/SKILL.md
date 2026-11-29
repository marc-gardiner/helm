---
name: org-design
argument-hint: "review | draft <change>"
description: >
  Audit whether the department's team shape is right, and design changes to it. review = the
  current-state map (teams by type, span, cognitive load, cost), the seams and misplaced
  capabilities, a Conway's-law check of the architecture against the org chart, and 2-3 target
  shapes with a recommendation. draft <change> = a full org-change proposal for a named move
  (extract a team, transfer a service, stand up an enabling function) with options, disruption
  cost, and the decision for the VP. Reads the org structure, service map, knowledge ownership,
  initiatives, capacity, and lead levels directly. Activate on "org design", "/org-design",
  "is this the right team structure", "org review", "team topology", "should we reorg",
  "Conway's law check", "team boundaries", "who should own <service>". Produces a report or
  proposal in the configured output_dir.
---

# org-design

Every other Helm skill takes the org chart as fixed. This one asks whether the
shape is right — team boundaries, what each team is asked to hold, and whether the
architecture and the org agree. Output to `<output_dir>`.

## Does / does not

**Does:** map the current team shape, find misplaced capabilities and unowned
seams, run a Conway's-law check, and frame target shapes with their disruption
cost and dollar delta.

**Does not:** move anyone, change reporting lines, or announce a reorg. It hands
Marc a decision-ready proposal; the VP and CTO approve, and the leads run the
transition.

## Modes & definition of done

### `review` (default)
- [ ] Current-state table: each squad by `type`, headcount, `lead_span`, `cognitive_load`, monthly people cost, and its worst cross-team friction.
- [ ] Misplaced-capability list: every `platform-capability` in `architecture.service-map` owned by a stream-aligned squad, with who depends on it and what it gates.
- [ ] Unowned-seam list: services with `owning_squad: none` or a friction edge that no team is accountable for end to end.
- [ ] Conway check: the cross-team friction edges from `architecture.service-map` set against the team boundaries — where the architecture wants a boundary the org chart doesn't have (or vice versa).
- [ ] Cognitive-load read: which teams are carrying more distinct domains than one team should, with the evidence (WIP, debt load, domain count).
- [ ] Lead fit: where a structural change lines up with a lead's growth gap or retention risk (`career.lead-levels`) — a move that fixes structure and a career at once.
- [ ] 2-3 target shapes, each with what it fixes, disruption (low/med/high), and the $ delta from `monthly_people_cost_usd`.
- [ ] A recommendation that names the one decision, its owner, and its deadline (tie to the next planning date where it fits — e.g., in the mock data, FY27 planning on 2026-09-30).
- [ ] Report → `<output_dir>/org-design-review-<date>.md`.

### `draft <change>`
- [ ] An org-change proposal from `templates/org-change.md`: why now, current shape, 2+ options with fixes / costs / risks / disruption, a recommendation with sequencing, a transition plan (step / owner / by-when / done-when), and the decision being asked for.
- [ ] The dollar delta is real — computed from squad `monthly_people_cost_usd` and headcount, not hand-waved.
- [ ] Every affected named person from `career.engineers` / `career.lead-levels` gets a line: what changes for them and whether it helps or hurts their trajectory.
- [ ] Reversibility called: one-way or two-way door.
- [ ] Proposal → `<output_dir>/org-change-<slug>-<date>.md`.

## Data it reads

- `org` — squads, `type`, `lead_span`, `cognitive_load`, `depends_on` / `consumed_by` edges, people cost
- `architecture.service-map` — services by shape, owners, consumers, cross-team friction edges, the observations
- `knowledge.ownership` — bus factor on the services a move would touch (a transfer that creates a bus-factor-1 is a worse move)
- `initiatives` — what's on the critical path now; a reorg mid-initiative has a cost
- `planning.capacity` + `planning.roadmap-candidates` — the binding constraint and the FY27 demand the shape has to serve
- `career.lead-levels` + `leads.profiles` — lead growth gaps and retention risk, for the lead-fit read
- `career.engineers` — who a move would relocate, and their level and focus

## Phases

### 0 — Mode
Parse `$ARGUMENTS`: `review` (default) or `draft <change>`.

### 1 — Map the current shape
Build the current-state table from `org`. For each squad state its type,
span, cognitive load with the one-line reason, and cost. Flag any span outside
4-8 and any `cognitive_load: high` — but be honest about which one is the real
pressure — in the mock data it is load breadth, not span.

### 2 — Find the structural faults (review) / frame the change (draft)
- **review:** walk `architecture.service-map`. List every `platform-capability` owned by a
  `stream-aligned` squad — that is the misplacement finding. List services with no
  owning team — that is the seam finding. Set the `cross_team_edges` with
  `friction: high` against the team boundaries: each one is a place the
  architecture is pulling against the org chart. In the mock data, the payment-intents-api edge
  (Growth and Mobile both blocked on Ledger's backlog, on the checkout critical
  path) is the worked example. Cross-check every proposed boundary move against
  `knowledge.ownership` — do not recommend a move that strands a system at bus-factor-1.
- **draft:** fill `templates/org-change.md`. Options must be real alternatives at
  different disruption levels — typically (A) formalise a service contract / SLA
  without moving people, (B) extract or transfer ownership, (C) rebalance remits.
  Cost each in dollars and in disruption.

### 3 — Lead fit
Cross the structural options with `career.lead-levels`. Where a change gives a lead
the scope their next level needs (e.g., in the mock data, Priya wants staff-shaped
scope and is the sole owner of the misplaced payment-intents-api; Kai needs a
department-level system to own), say so — that move fixes two problems. Where a
change would overload a lead still ramping (in the mock data, Tomás), say that too.

### 4 — Target shapes / recommendation
- **review:** 2-3 target shapes. For each: the boundary change, what friction or
  risk it removes, the disruption level, the dollar delta, and what it costs to
  get there. Then one recommendation — usually the low-disruption move now plus
  the bigger move flagged for FY27 planning — with the decision named.
- **draft:** the recommendation with sequencing and a transition table.

### 5 — Write
Put the `Config:` line under the title, then save to the path for the mode. End every run with the single most time-sensitive
decision and its deadline.

## House rules

- **A reorg is a one-way door dressed as a two-way one.** Bias toward the lightest
  change that fixes the fault — a service contract and an SLA before a team move, a
  team move before a reporting-line change.
- **Conway's law is the diagnostic, not the slogan.** Name the specific friction
  edge and the specific boundary that would remove it. "Align teams to
  architecture" is not a finding.
- **Cognitive load is structural.** A team at 2x WIP that owns three unrelated
  domains has a shape problem, not a discipline problem. Say which.
- **Every people move is costed** — headcount delta against `monthly_people_cost_usd`,
  ramp time, and the coordination cost of the new boundary.
- **Never strand knowledge.** A boundary move that takes a system to bus-factor-1,
  or splits a bus-factor-2 pair, is a worse move — check `knowledge.ownership` first.
- **Don't reorg mid-initiative without saying what it costs.** A move during a live initiative
  pays a delivery tax (in the mock data, Unified Checkout is on the line until
  2026-09-22).
- **Tie the timing to a real gate** — the next planning cycle (in the mock data,
  FY27 planning on 2026-09-30), a launch, or a renewal. A structural change with no forcing date does not happen.
