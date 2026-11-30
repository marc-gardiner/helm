# Roadmap

Forward-looking only. Completed work is in `CHANGELOG.md`.

30 skills read named sources through a config; the example config points them all
at the mock data. Every open item below was decided with Marc on 2026-11-30: what
to build (in order), what waits for real data, and what is tracked elsewhere.

## To build, in order

1. [ ] **Mock-data fixes** — settle the eight smoke-test judgement calls in the fixtures, and teach `scripts/check-fixtures.py` to check each one:
   - Lead readiness: a dimension is "short" when it scores 1. State this in `career/lead-levels.json`, and mark Dana's "not yet" as a deliberate override with its reason (no delivery progress in two quarters).
   - Add Kai to the retention watch list at medium (no scope change since the 2023-09 promotion; the stretch conversation is overdue). This clears the last check-fixtures warning.
   - Datawatch pricing: a $65k platform fee plus $460 a seat (250 seats = $180k), so cutting 130 seats saves $59.8k and every "about $60k" stays true.
   - The cloud bill's `observability_passthrough` line *is* Datawatch, billed through the cloud marketplace. Say so in both files, and have `finops-review` and `vendor-renewals` count it once.
   - Savings Plan: state the saving against August's run-rate (only the extra coverage counts), and correct the `waste.json` note that waste plus commitments get back to budget. Update the finops and board sample reports.
   - Say **three** platform-shaped capabilities sit in stream teams (`org.json`, service-map notes); `org-move.py` already counts three.
   - Debt paydown candidates (ci-overhaul, ledger-reliability, warehouse-migration: 19 sprints) draw on the debt reservation, not on demand. Feature demand becomes 62 vs 67, and the reservation is over by 2. Restate the `roadmap-candidates.json` note, `mock-data/README.md` #12 and the headcount-ask rationale.
   - Add `squad_split` to each multi-squad roadmap candidate (summing to its size), so `capacity-plan` names Platform as the binding constraint from data instead of an even split.
2. [ ] **Freeze window in `calendar.business-events`** — add the freeze as a dated event there. `release-readiness`, `capacity-plan` and `incident-review` read it from that source instead of from private `people.leave`; `--freeze` stays as an override.
3. [ ] **A pull-request source key** — define it in `docs/SOURCES.md` (repo, author, opened, merged, released, reverted) with a fictional fixture. Wire it into `architecture-decision` (PR links), `flow-audit` (merge-to-release time, revert rate) and `ramp-tracker` (time to first PR).
4. [ ] **Customer-impact loop** (after 3) — a `support-triage` mode that lines up releases against ticket and CSAT trends per product, labelled as correlation, not cause.
5. [ ] **Flaky-test source key** — a fixture; `quality-review` reports the flake rate and worst tests, and `tech-debt` prices them as interest.
6. [ ] **`growth-plan` evidence pack** — a private-tier mode that gathers sourced evidence per ladder dimension and the gaps in it, for a performance review. No rating and no written verdict: Marc writes the review.
7. [ ] **`vendor-renewals portfolio`** — the whole tool estate: cost per engineer per category, overlapping tools and utilisation, from a script with a Figures table.
8. [ ] **`leads-note` all-hands mode** — themes, the numbers worth saying and likely questions, at the shareable tier only.
9. [ ] **Manager README template** — sections and prompts, with a fictional example from the mock department. (Marc's real one is written on the work side.)
10. [ ] **Local Helm UI** — replaces the static dashboard page. Runs only on Marc's machine and is never hosted, because much of the data is private. Write the spec now; build it after items 1–3, so it isn't built on fixtures and keys that are about to change.
    - **Phase 1, read-only:** browse the reports in `output_dir`, their figures and the sources and tiers behind them, plus live figures from the scripts' `--json` (flow, OKR scorecard, spend, risk signals), served by a small local server. It adds no new numbers, so every figure still traces to a fact id.
    - **Phase 2, run skills:** a button runs a skill through background Claude Code (`claude -p "/<skill> ..."`) and shows the report it writes to `output_dir`. Sources stay read-only, and `--share` still goes through the share check.
11. [ ] **Employer-name scrub** — rename `plans/riva-todo-features.md` and make the employer mentions in docs, tests and bug-hunt write-ups generic. This is a no-regret step, so the repo is ready whatever the product decision is.

## Waiting for real data

- [ ] **Per-field tiers** — fields like an escalation's `customer` are private-only, but tiers are per key today. `leak-check` already blocks customer names in shared reports, so the cost is a coarser report, not a leak. Revisit once real sources show how many fields need it.
- [ ] **Product's quality key results** (E14) — a source key once their real format is known.
- [ ] **`org-design`** — explicit team APIs and interaction modes once real team topologies are documented; team-stability / reorg-history tracking once there is real roster history.

## Platform

- [ ] **Shareable product?** Decide after the Phase 0 pilots on real data show whether the skills hold up. If yes: a fixture generator, a public README, and example `fields` maps for common tools (Jira, AWS CUR, Google Calendar, Zendesk, an HRIS).

## Tracked on the work side

The work that needs the employer's real systems is tracked in that workspace on the work account, not here: the source map (F1, including every real source connection), the Phase 0 pilots, reusing the claims/leak/TODO checks, the branded manager deck, re-running the item script on the real TODO, and the plan's open questions on where real reports go, reuse vs port of the checks, and Phase 1 scope.
