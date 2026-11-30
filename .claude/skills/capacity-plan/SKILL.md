---
name: capacity-plan
argument-hint: "[horizon] | hours [start end] [--move person:<id>=<team> | duty:<id>=<team>]"
description: >
  Reconcile the committed roadmap against real team capacity. Builds the capacity model in
  engineer-sprints (headcount minus on-call, BAU, meetings, leave, ramp), totals roadmap demand by
  priority, and shows where demand exceeds capacity and which squad is the binding constraint —
  ending with options (cut, defer debt, hire, resequence) and a recommendation with the one decision
  needed from Product. Reads the planning, capacity, and org sources directly. Activate on
  "capacity plan", "/capacity-plan", "does the roadmap fit", "capacity vs demand", "FY27 planning",
  "can we commit to <initiative>". Mode `hours` = capacity in hours over a window (default: the
  booked window, e.g. a release freeze): headcount minus leave, on-call, escalation load and
  dedicated project work, against committed packages, with a scenario compare ("move person X /
  responsibility Y") showing headroom or shortfall per team. Activate `hours` on "hours over the
  freeze", "freeze capacity", "what if we move <person> to <team>", "who covers <duty>".
  Produces a report in the configured output_dir.
---

# capacity-plan

The artifact planning kickoff needs: does what the business wants fit in the
team-weeks that exist. Saved to `<output_dir>/capacity-plan-<date>.md`.

Two modes:

- **plan** (default, `[horizon]`) — the quarter model in engineer-sprints, below.
- **hours** (`hours [start end] [--move ...]`) — the same question over a short
  window, in hours, with a scenario compare. Saved to
  `<output_dir>/capacity-plan-hours-<window-start>.md`. See "Mode: hours".

## Does / does not

**Does:** compute net capacity, total demand, reconcile, lay out options, recommend.

**Does not:** commit the plan, change headcount, or negotiate with Product — it
gives Marc the numbers and the decision to take into the room.

## Definition of done

- [ ] Capacity table per squad: gross → each draw (on-call, BAU, meetings, leave, ramp) → net feature sprints, plus actual vs target debt allocation.
- [ ] Debt-adjusted feature capacity stated (net minus the debt reservation, `debt_allocation_target_pct`).
- [ ] Demand table: every roadmap candidate with priority, size, squads and the split across them (`squad_split`, or "even split, assumed"), debt paydown or feature, dependencies, value.
- [ ] Reconciliation: feature demand vs debt-adjusted capacity and debt paydown vs the debt reservation, department and per squad (paydown counted once); what fits at each priority tier; the binding-constraint squad.
- [ ] Options table: cut / defer-debt / hire / resequence, each with effect and cost.
- [ ] Recommendation: the committed set, what's cut or deferred, the headcount ask, the one decision for Product/VP.
- [ ] Report → `<output_dir>/capacity-plan-<date>.md` using `templates/capacity-plan.md`.

## Mode: hours — definition of done

- [ ] Window stated (start, end, weekdays, label) and the assumptions used (hours per day, on-call hours per weekday, hours per escalation, lookback) — from `planning.capacity`'s hours view, or the defaults, said so.
- [ ] One table per scenario, **per team only**: gross → leave → on-call → escalations → dedicated → committed → **headroom** (negative = shortfall) → FTE gap. At least two scenarios: as booked, and the move being asked about.
- [ ] The moves each scenario makes, in words (person or duty → team), listed above its table; no hours next to a person.
- [ ] Uncovered on-call (an unassigned rota week inside the window) stated in hours, and which scenario covers it.
- [ ] Escalation load per team over the lookback (count, P1s, hours) — the input E8's business case cites.
- [ ] Read: which team is short, by how much, what the move fixes and what it costs the lending team; the decision asked for.
- [ ] Every number comes from `python scripts/capacity-hours.py` and is in the Figures table with its `--fact` Check; `claims-check.py` and `drift-check.py` pass.
- [ ] Report → `<output_dir>/capacity-plan-hours-<window-start>.md` using the hours section of `templates/capacity-plan.md`.

## Data it reads

- `planning.capacity` — the capacity model and draws; its hours view (window, assumptions, committed packages, dedicated work, scenarios)
- `people.leave` — booked leave (hours mode)
- `calendar.business-events` — the release freeze, the hours window when neither the arguments nor the hours view give one (hours mode)
- `incidents.oncall-rota` — the on-call weeks and who carries them (hours mode)
- `incidents.escalations` — escalation history, for escalation load (hours mode)
- `career.engineers` — who is on which team, for headcount and person moves (hours mode)
- `planning.roadmap-candidates` — demand, priorities, sizes, dependencies
- `org` — headcount, sprint calendar
- `quality.tech-debt` — the debt items competing for the reserved allocation
- `hiring.pipeline` — open reqs and realistic start dates for the "hire" option

## Phases

0. **Horizon** — `$ARGUMENTS` or the capacity source's `planning_horizon`.
1. **Capacity** — per squad, walk gross → draws → net. Note where a draw is
   self-inflicted (e.g., in the mock data, Growth BAU from flaky tests) because that changes the option set.
2. **Demand** — total the candidates by priority tier. Flag dependency chains that
   force sequencing (e.g., in the mock data, pricing-revamp needs Unified Checkout GA). Put each
   candidate's size on its squads: use its `squad_split` when present. A
   multi-squad candidate without one is split evenly: say that it is an
   assumption and ask the sponsor for the real split before resting a binding
   constraint on it. Mark candidates that are tech-debt paydown (`debt_paydown`,
   or linked from `quality.tech-debt`; in the mock data: ledger-reliability,
   ci-overhaul, warehouse-migration) and fund them from the debt reservation, not
   from feature capacity — never both.
3. **Reconcile** — feature demand (total minus debt paydown) vs debt-adjusted
   capacity, and debt paydown vs the debt reservation, each stated separately;
   department and per squad. Walk the priority tiers: must-do fits? must +
   should? Name the squad that runs out first: the one whose demand (its feature
   share plus its paydown) is furthest over its net sprints. A department total
   that fits can still hide a squad that doesn't — say which.
4. **Options** — for each lever, the sprints it frees or adds and what it costs.
   The "hire" option must use realistic ramp and start dates from the pipeline.
5. **Recommend** — the specific committed plan, the cuts, the headcount ask, and
   the single decision Product/VP must make at kickoff.
6. **Write** — open with the header from `templates/_header.md` (Config, As of,
   Tier, Sources, Summary), then the report. End with that one decision and its
   date, and a Figures table for the numbers you computed.

## Mode: hours — phases

0. **Window and scenarios** — the window is `start end` from `$ARGUMENTS`, else
   the hours view's window in `planning.capacity`, else the release freeze in
   `calendar.business-events`. With none of these the script stops and asks for a
   window: never guess one. Scenarios are the ones booked in the hours view (always
   including as booked) plus "custom" from any `--move`. A move is
   `person:<id>=<team>` (their leave and dedicated work move with them) or
   `duty:<id>=<team>` (a package id, a dedicated id, `oncall:<week_of>`, or
   `escalations:<team>`). A move or scenario id that names nothing in the data
   stops the script with a message naming it: fix the id and re-run; never report
   a move that wasn't made.
1. **Compute** — run `python scripts/capacity-hours.py` with the same window and
   moves (`--json` for everything). **Every number in the report comes from this
   script**; do not add, scale or round any yourself. A key with no data is
   counted as 0 by the script and named in its notes: copy each note into the
   report as "no data for <key>".
2. **Read the shortfall** — name the team that is short in the as-booked case,
   the size (hours, FTE gap), and which draw drives it (committed packages,
   leave, on-call, escalations, dedicated work).
3. **Compare** — for each other scenario: does the short team's headroom turn
   positive, and what does the move cost the team that gives (its headroom after
   the move)? An unassigned on-call week is a cost someone must carry: say which
   scenario covers it.
4. **Recommend** — the scenario to take, or "neither fits" with the extra hours
   needed; the decision asked for, who makes it and by when.
5. **Write** — header from `templates/_header.md` (Tier is private: `people.leave`
   and `career.engineers` are private; add `calendar.business-events` to Sources when
   the script's notes say the window came from it), then the hours section of
   `templates/capacity-plan.md`, then the Figures table: one row per number, the
   Fact id from the script, Check `python scripts/capacity-hours.py --fact <id>`
   (with the same `--start/--end/--move` arguments). Run `claims-check.py` and
   `drift-check.py` on the report; fix any mismatch before it is final.

## House rules

- Capacity is net, always. Gross headcount is not a plan.
- A dependency chain is a sequencing constraint, not just a size — surface it.
- Every "we can't fit X" comes with an option to make it fit and that option's cost.
- If a squad's BAU is self-inflicted, the recommendation names the debt fix that reduces it.
- Hours mode is **team-level only**: no table, line or sentence pairs a person with
  an hours figure. A person appears only in a move ("move deni-ok to platform").
- A scenario that fixes one team by emptying another is not a fix — show both.
