---
name: tech-debt
argument-hint: "[squad|all]"
description: >
  Tech-debt register analysis: the department's debt-investment ratio (actual vs the agreed target)
  by squad, each debt item scored by interest (ongoing cost of not fixing) against principal (cost
  to fix), which items are already funded by an initiative, and a ranked paydown order tied to the
  FY27 plan. Reads the tech-debt, capacity, quality, and roadmap fixtures directly. Activate on
  "tech debt", "/tech-debt", "debt register", "are we paying down debt", "investment ratio", "what
  debt should we fix". Produces a report in .untracked/.
---

# tech-debt

Is the department investing in its own health at the agreed rate, and if not,
which debt to pay first. Saved to `.untracked/tech-debt-<date>.md`.

## Does / does not

**Does:** report the investment ratio, score and rank debt items, flag what's
already funded, tie the paydown order to the FY27 capacity plan.

**Does not:** schedule the work or change allocations — it produces the paydown
order and the case for each item.

## Definition of done

- [ ] Investment ratio: department actual vs target, and the by-squad breakdown, with the read (which squad is the gap, and why the debt compounds there).
- [ ] Debt register table: item, squad, principal (sprints to fix), interest (ongoing cost, concrete), risk if unaddressed, already-funded?
- [ ] Ranked paydown order by (interest ÷ principal), with already-funded items tracked separately.
- [ ] Tie-in to `capacity-plan`: which paydown items fit in the FY27 debt reservation, which need to be a funded initiative instead.
- [ ] Report → `.untracked/tech-debt-<date>.md`.

## Data it reads

- `mock-data/quality/tech-debt.json` — the register, investment ratio, per-item interest/principal/links
- `mock-data/planning/capacity.json` — the debt allocation target and per-squad actuals
- `mock-data/planning/roadmap-candidates.json` — initiatives that fund a debt item (ledger-reliability, ci-overhaul, warehouse-migration)
- `mock-data/quality/quality-signals.json` + `mock-data/finops/waste.json` — corroborating cost of the interest
- `mock-data/metrics/dora.json` — where debt interest shows up as a delivery metric

## Phases

0. **Scope** — `$ARGUMENTS`: a squad or `all`.
1. **Investment ratio** — actual vs target, by squad. Name the gap squad (Growth at 5%) and explain the compounding: high BAU from flaky tests → no time for debt → more BAU.
2. **Score the register** — per item: principal (fix cost), interest (the ongoing cost — quote the real number: CFR points, $/month, broken builds, support tickets), risk if unaddressed.
3. **Rank** — interest ÷ principal. Interest in the register is prose, so score it 1–5 first and show the score: 5 = customer-visible harm now (incidents, rising support cluster, CFR above 15%); 4 = compliance / outage exposure or a large recurring capacity drain; 3 = a recurring dollar cost or a flat support cluster; 2 = developer friction with no external effect; 1 = cosmetic. An item with high interest and zero principal (already being paid down by an initiative) comes off the "new work" list but stays visible as value delivered.
4. **Capacity tie-in** — which items fit the FY27 debt reservation (~20% of net), which are too big and must be a funded initiative. Name them (ledger-reliability, ci-overhaul, warehouse-migration).
5. **Write** — save. End with the single highest-leverage debt item (Growth's flaky suite — 3 sprints breaks the BAU spiral) and the one that must become a funded initiative.

## House rules

- Interest is a concrete number, not "slows us down". CFR points, dollars, broken builds, tickets.
- An item being paid down by an initiative is value delivered — show it, don't hide it.
- The investment-ratio gap is a leadership finding, not just a number — explain the compounding.
- Match each item to the right funding vehicle: debt reservation vs funded initiative.
