---
name: tech-debt
argument-hint: "[squad|all]"
description: >
  Tech-debt register analysis: the department's debt-investment ratio (actual vs the agreed target)
  by squad, each debt item scored by interest (ongoing cost of not fixing) against principal (cost
  to fix), which items are already funded by an initiative, and a ranked paydown order tied to the
  FY27 plan. Reads the tech-debt, capacity, quality, and roadmap sources directly. Activate on
  "tech debt", "/tech-debt", "debt register", "are we paying down debt", "investment ratio", "what
  debt should we fix", "paydown plan", "who leads the paydown". Also checks the paydown plan: each
  package's lead, reviewer and escalation cover (or "gap"), and whether the lead is the most senior
  person on the owning team. Produces a report in the configured output_dir.
---

# tech-debt

Is the department investing in its own health at the agreed rate, and if not,
which debt to pay first. Saved to `<output_dir>/tech-debt-<date>.md`.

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
- [ ] **Paydown plan check**: one row per package — package, debt item, domain, owning team (and how it was found), lead, reviewer, cover, "lead is the most senior?" — with **"gap"** wherever a lead, reviewer or cover is missing (or the reviewer or cover is the lead). Flag the rule: when the lead is the most senior engineer on the owning team, escalations go to them, so a named cover is required; a gap there is a finding.
- [ ] Domain owner from the world-model snapshot in `<output_dir>` when one exists, else from `org.ownership-claims` (say "no snapshot"). A disputed or ownerless domain is named, and the debt item's squad is used.
- [ ] Every number (counts of gaps, packages, seniority) comes from `python scripts/paydown-check.py`, in the Figures table with its `--fact` Check; `claims-check.py` and `drift-check.py` pass.
- [ ] Report → `<output_dir>/tech-debt-<date>.md`, opening with the header from `templates/_header.md`.

## Data it reads

- `quality.tech-debt` — the register, investment ratio, per-item interest/principal/links, and the paydown plan (packages with lead, reviewer, cover)
- `career.engineers` — engineer levels, for "is the lead the most senior person"
- `org.ownership-claims` — who owns each package's domain (or the world-model snapshot, when one is in the output folder)
- `org` — squad leads (not compared on the engineer ladder)
- `planning.capacity` — the debt allocation target and per-squad actuals
- `planning.roadmap-candidates` — initiatives that fund a debt item (in the mock data: ledger-reliability, ci-overhaul, warehouse-migration)
- `quality.quality-signals` + `finops.waste` — corroborating cost of the interest
- `quality.flaky-tests` — flaky tests per team, priced as interest (through `python scripts/flaky-tests.py`)
- `metrics.dora` — where debt interest shows up as a delivery metric

## Phases

0. **Scope** — `$ARGUMENTS`: a squad or `all`.
1. **Investment ratio** — actual vs target, by squad. Name the gap squad (e.g., in the mock data, Growth at 5%) and explain the compounding: high BAU from flaky tests → no time for debt → more BAU.
2. **Score the register** — per item: principal (fix cost), interest (the ongoing cost — quote the real number: CFR points, $/month, broken builds, support tickets), risk if unaddressed.
3. **Rank** — interest ÷ principal. Interest in the register is prose, so score it 1–5 first and show the score: 5 = customer-visible harm now (incidents, rising support cluster, CFR above 15%); 4 = compliance / outage exposure or a large recurring capacity drain; 3 = a recurring dollar cost or a flat support cluster; 2 = developer friction with no external effect; 1 = cosmetic. An item with high interest and zero principal (already being paid down by an initiative) comes off the "new work" list but stays visible as value delivered.
   **Flaky tests as interest.** Run `python scripts/flaky-tests.py`. Each team's flaky tests earn a score on the same scale from the team's flake rate (flaky failures ÷ runs over the source's window): **4** above 5% (a large recurring capacity drain: reruns, red builds, nobody trusts CI); **3** from 2% to 5% (a recurring cost in retried runs and CI minutes); **2** above 0 and under 2% (developer friction, no effect outside the team); **1** no flaky failures. Flaky tests alone never score 5: that needs harm a customer sees, which flake counts can't show. The register item that covers a team's test suite (in the mock data: TD-06 for Growth, TD-01 for Ledger) takes the higher of its own score and the team's flaky score, and quotes the flaky failures as its concrete interest. A team scoring 3 or more with no register item for its tests gets a proposed new item (in the mock data, Mobile). Copy the score from the script's `interest` figure; don't rescore by hand. If `quality.flaky-tests` has no data, write "no data for quality.flaky-tests" and score from the register's prose alone.
4. **Capacity tie-in** — which items fit the FY27 debt reservation (the `debt_allocation_target_pct` of net), which are too big and must be a funded initiative. Name them (in the mock data: ledger-reliability, ci-overhaul, warehouse-migration). A paydown initiative still draws on the debt reservation, not on feature capacity: total them against the reservation and say if they overrun it (the mock data's three overrun it by 2 sprints).
5. **Paydown plan check** — run `python scripts/paydown-check.py --json` (add
   `--squad` for one squad). For each package it gives the owning team of the
   domain (snapshot, else claims; the item's squad when the claims disagree or
   name nobody), the lead, reviewer and cover or "gap", whether the lead is at
   the highest engineer level on that team, and flags. Put the table in the
   report as the script gives it; for each flag, say what to do (name a cover,
   name a reviewer, settle the owner). If the register has no paydown plan, say
   "no paydown plan in `quality.tech-debt`" and skip this step.
6. **Write** — header from `templates/_header.md` (Config, As of, Tier, Sources,
   Summary), then the report, then the Figures table (Check:
   `python scripts/paydown-check.py --fact <id>`, or
   `python scripts/flaky-tests.py --fact <id>` for the flaky-test interest). End with the single highest-leverage debt item (in the mock data, Growth's flaky suite — 3 sprints breaks the BAU spiral) and the one that must become a funded initiative.

## House rules

- Interest is a concrete number, not "slows us down". CFR points, dollars, broken builds, tickets.
- An item being paid down by an initiative is value delivered — show it, don't hide it.
- The investment-ratio gap is a leadership finding, not just a number — explain the compounding.
- Match each item to the right funding vehicle: debt reservation vs funded initiative.
- A package without a named lead, reviewer and cover is not staffed: write "gap", never a guess.
- The most senior person leading a package is fine only if someone named takes their escalations.
