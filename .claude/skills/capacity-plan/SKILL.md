---
name: capacity-plan
argument-hint: "[horizon]"
description: >
  Reconcile the committed roadmap against real team capacity. Builds the capacity model in
  engineer-sprints (headcount minus on-call, BAU, meetings, leave, ramp), totals roadmap demand by
  priority, and shows where demand exceeds capacity and which squad is the binding constraint —
  ending with options (cut, defer debt, hire, resequence) and a recommendation with the one decision
  needed from Product. Reads the planning, capacity, and org sources directly. Activate on
  "capacity plan", "/capacity-plan", "does the roadmap fit", "capacity vs demand", "FY27 planning",
  "can we commit to <initiative>". Produces a report in the configured output_dir.
---

# capacity-plan

The artifact planning kickoff needs: does what the business wants fit in the
team-weeks that exist. Saved to `<output_dir>/capacity-plan-<date>.md`.

## Does / does not

**Does:** compute net capacity, total demand, reconcile, lay out options, recommend.

**Does not:** commit the plan, change headcount, or negotiate with Product — it
gives Marc the numbers and the decision to take into the room.

## Definition of done

- [ ] Capacity table per squad: gross → each draw (on-call, BAU, meetings, leave, ramp) → net feature sprints, plus actual vs target debt allocation.
- [ ] Debt-adjusted feature capacity stated (net minus the debt reservation, `debt_allocation_target_pct`).
- [ ] Demand table: every roadmap candidate with priority, size, squads, dependencies, value.
- [ ] Reconciliation: demand vs capacity, the ratio, what fits at each priority tier, the binding-constraint squad.
- [ ] Options table: cut / defer-debt / hire / resequence, each with effect and cost.
- [ ] Recommendation: the committed set, what's cut or deferred, the headcount ask, the one decision for Product/VP.
- [ ] Report → `<output_dir>/capacity-plan-<date>.md` using `templates/capacity-plan.md`.

## Data it reads

- `planning.capacity` — the capacity model and draws
- `planning.roadmap-candidates` — demand, priorities, sizes, dependencies
- `org` — headcount, sprint calendar
- `quality.tech-debt` — the debt items competing for the reserved allocation
- `hiring.pipeline` — open reqs and realistic start dates for the "hire" option

## Phases

0. **Horizon** — `$ARGUMENTS` or the capacity source's `planning_horizon`.
1. **Capacity** — per squad, walk gross → draws → net. Note where a draw is
   self-inflicted (e.g., in the mock data, Growth BAU from flaky tests) because that changes the option set.
2. **Demand** — total the candidates by priority tier. Flag dependency chains that
   force sequencing (e.g., in the mock data, pricing-revamp needs Unified Checkout GA). Candidates list
   their squads but not a per-squad size: split each multi-squad candidate evenly,
   say that it is an assumption, and ask the sponsors for the real split before
   naming a binding constraint. Mark candidates that are tech-debt paydown
   (linked from `quality.tech-debt`; in the mock data: ledger-reliability,
   ci-overhaul, warehouse-migration) and say whether they are counted in demand or funded from
   the debt reservation — not both.
3. **Reconcile** — demand vs debt-adjusted capacity. State the ratio. Walk the
   priority tiers: must-do fits? must + should? Name the squad that runs out first.
4. **Options** — for each lever, the sprints it frees or adds and what it costs.
   The "hire" option must use realistic ramp and start dates from the pipeline.
5. **Recommend** — the specific committed plan, the cuts, the headcount ask, and
   the single decision Product/VP must make at kickoff.
6. **Write** — put the `Config:` line under the title, then the report. End with that one decision and its date.

## House rules

- Capacity is net, always. Gross headcount is not a plan.
- A dependency chain is a sequencing constraint, not just a size — surface it.
- Every "we can't fit X" comes with an option to make it fit and that option's cost.
- If a squad's BAU is self-inflicted, the recommendation names the debt fix that reduces it.
