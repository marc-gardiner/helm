---
name: org-design
argument-hint: "review | draft <change> | move <unit> <team> [--people <ids>]"
description: >
  Audit whether the department's team shape is right, and design changes to it. review = the
  current-state map (teams by type, span, cognitive load, cost), the seams and misplaced
  capabilities, a Conway's-law check of the architecture against the org chart, and 2-3 target
  shapes with a recommendation. draft <change> = a full org-change proposal for a named move
  (extract a team, transfer a service, stand up an enabling function) with options, disruption
  cost, and the decision for the VP. Reads the org structure, service map, knowledge ownership,
  initiatives, capacity, and lead levels directly. Activate on "org design", "/org-design",
  "is this the right team structure", "org review", "team topology", "should we reorg",
  "Conway's law check", "team boundaries", "who should own <service>", "should this become a
  platform team", "what if we move <service> to <team>". move <unit> <team> = the autonomy and
  capacity effect of one ownership move, every number from a script, ownership from the
  world-model snapshot. Produces a report or proposal in the configured output_dir.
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
- [ ] Ownership from the world-model snapshot: units in dispute or unowned are named as such, never given an owner by this skill.
- [ ] Platform-team question: for each platform-shaped service held by a stream team, whether it should move to a platform team, stay with a service contract, or seed a new platform team — with the `move` numbers for the move option.
- [ ] Co-change domains: the cross-team co-change pairs from `code.activity` (code that changes together but sits with different teams), each with the boundary move that would make it internal and that move's numbers.
- [ ] Team composition vs the AI roadmap, where `tools.ai-adoption` has data: which teams the AI tools reach by SDLC stage, and any team shape the roadmap needs that no team has. "No data for tools.ai-adoption" when it has none.
- [ ] Job descriptions and skill rubrics for a new or reshaped team are handed to `hiring-kit rubric` with the team's remit, not written here.
- [ ] Report opens with `templates/_header.md` and ends with a Figures table; every move number has a `python scripts/org-move.py ... --fact <id>` Check; `claims-check.py` and `drift-check.py` pass.
- [ ] Report → `<output_dir>/org-design-review-<date>.md`.

### `draft <change>`
- [ ] An org-change proposal from `templates/org-change.md`: why now, current shape, 2+ options with fixes / costs / risks / disruption, a recommendation with sequencing, a transition plan (step / owner / by-when / done-when), and the decision being asked for.
- [ ] The dollar delta is real — computed from squad `monthly_people_cost_usd` and headcount, not hand-waved.
- [ ] Every affected named person from `career.engineers` / `career.lead-levels` gets a line: what changes for them and whether it helps or hurts their trajectory.
- [ ] Reversibility called: one-way or two-way door.
- [ ] When the change moves a unit (system, repo or path), the "Move effect" section of the template filled from `python scripts/org-move.py` for each option that moves something.
- [ ] Proposal → `<output_dir>/org-change-<slug>-<date>.md`.

### `move <unit> <team> [--people <ids>]`
- [ ] The unit's current owner from the world-model snapshot (latest `world-model-*.json` in `<output_dir>`; with none, the script rebuilds it and the report says "no snapshot; rebuilt"). A unit in dispute is not costed until Marc names the current owner (`--from`) or records an answer.
- [ ] Autonomy effect per team, before and after: other teams it waits on, services it consumes from other teams, consumer pairs it serves, high-friction edges in and out, cross-team co-change commits.
- [ ] Capacity effect per team, before and after: engineers, net feature sprints (`planning.capacity`), headcount and monthly cost — moved with the people named in `--people` at the losing team's average; with no people, the receiving team takes the serving load on the same capacity, and the report says so.
- [ ] Knowledge effect: primary and secondary holders of the moved system in the receiving team after the move; a move that leaves 0 primary holders strands the knowledge.
- [ ] Department effect: platform-shaped services held by non-platform teams, before and after.
- [ ] Every number from `scripts/org-move.py`, each in the Figures table with its `--fact` Check.
- [ ] Report → `<output_dir>/org-move-<unit-slug>-<team>-<date>.md`.

## Data it reads

- `org` — squads, `type`, `lead_span`, `cognitive_load`, `depends_on` / `consumed_by` edges, people cost
- `architecture.service-map` — services by shape, owners, consumers, cross-team friction edges, the observations
- `knowledge.ownership` — bus factor on the services a move would touch (a transfer that creates a bus-factor-1 is a worse move)
- `initiatives` — what's on the critical path now; a reorg mid-initiative has a cost
- `planning.capacity` + `planning.roadmap-candidates` — the binding constraint and the FY27 demand the shape has to serve
- `career.lead-levels` + `leads.profiles` — lead growth gaps and retention risk, for the lead-fit read
- `career.engineers` — who a move would relocate, and their level and focus
- `org.ownership-claims` + `repos.settings` + `people.names` — the ownership claims the world-model snapshot is built from, when the script has to rebuild it (`people.names` only checks ids; no name is shown)
- `code.activity` — code that changes together (co-change), for the domain-fit question and a move's co-change effect
- `tools.ai-adoption` — which teams the AI tools reach, by SDLC stage, for team composition vs the AI roadmap

## Phases

### 0 — Mode
Parse `$ARGUMENTS`: `review` (default), `draft <change>`, or `move <unit> <team>
[--people <ids>]`.

### 0b — Ownership
Read the latest `<output_dir>/world-model-*.json` (the `world-model` skill writes
it). If there is none, `scripts/org-move.py` rebuilds it in memory; say "no
snapshot; rebuilt from the ownership claims" in the report. Use its owners as the
current shape; list its conflicts and unowned units that touch a team you discuss.
`org-move.py` refuses a snapshot that fails `check-snapshot.py` (exit 1, naming the
file): report that and ask for `world-model build`, never cost from it.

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

### 2b — Move numbers (review, draft, move)
For every move you put forward (a target shape, a draft option, or the `move` mode
itself), run `python scripts/org-move.py --unit <unit> --to <team> [--people <ids>]`
(add `--from <team>` only when Marc has said who owns a disputed unit). With no
arguments it prints the current per-team shape. Copy its before / after numbers;
do not compute any yourself; a number that reads "no data for <key>" goes in the report
as that, never as 0. Read them as:
- **Autonomy:** fewer teams waited on and fewer high-friction edges out = more
  autonomy for that team. A move usually moves dependence rather than removing it:
  say who gains and who now waits.
- **Capacity:** serving load (consumer pairs, high-friction edges in) landing on a
  team whose net sprints don't change is the capacity cost. In the mock data,
  Platform is the binding constraint, so any move onto it without people is a
  capacity question first.
- **Knowledge:** 0 primary holders in the receiving team strands the system — pair
  the move with a transfer plan (`knowledge-map`) or move a holder.
- **Co-change:** a cross-team co-change pair that becomes internal is a boundary
  the code already wants (e.g., in the mock data, the analytics SDK path that
  changes with experimentation assignment).
Run each option separately (e.g., with and without the people who would move) so
the proposal compares them on the same numbers.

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
Open with `templates/_header.md` (Config, As of, Tier — private, since it reads the
lead levels and roster — Sources, Summary), then save to the path for the mode. End
with the Figures table: one row per number from `org-move.py`, fact ids
`org-move.<unit-slug>.<to-team>[+<people>].<team>.<metric>.<before|after>` (each option of a
proposal gets its own ids: `<to-team>` is the receiving team, `+<people>` the person ids joined
with `+`, left out when nobody moves; a `before` row has no move, so it leaves out `<to-team>`
and `+<people>`), Check
`python scripts/org-move.py --unit <unit> --to <team> [--people <ids>] --fact <team>.<metric>.<before|after>`.
End every run with the single most time-sensitive decision and its deadline.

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
- **Don't settle ownership here.** A unit the world-model snapshot has in dispute is costed only after its owner is named; org-design never picks the owner of a conflict.
- **A move moves dependence.** Report who stops waiting and who starts, not just the team that looks better.
