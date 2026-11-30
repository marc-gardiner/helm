# Roadmap

Forward-looking only. Completed work is in `CHANGELOG.md`.

30 skills read named sources through a config; the example config points them all
at the mock data. The build list Marc decided on 2026-11-30 is done, and so are the two script
changes the UI needs (tier in every figure script, a finops spend script). The local UI is built, read-only and running skills.
After that: items waiting for real data, and the product decision.

## To build next

1. [ ] **UI low findings** — about 30 low-severity findings from the 2026-11-30 test pass, in `.untracked/ui-test/` (local, not committed): Markdown edge cases that render slowly, a stale Copy button on an open page, junction handling in the reports list, and similar.
2. [ ] **Check `Bash(python scripts/*)` against `scripts/../`** — one cheap real run to confirm a skill run can't reach a script outside `scripts/` through the allow rule.
3. [ ] **Per-skill budget caps** — after about ten real runs, set a cap per skill from the recorded costs (decision 6).

## Waiting for real data

- [ ] **Per-field tiers** — fields like an escalation's `customer` are private-only, but tiers are per key today. `leak-check` already blocks customer names in shared reports, so the cost is a coarser report, not a leak. Revisit once real sources show how many fields need it.
- [ ] **Product's quality key results** (E14) — a source key once their real format is known.
- [ ] **`org-design`** — explicit team APIs and interaction modes once real team topologies are documented; team-stability / reorg-history tracking once there is real roster history.

## Platform

- [ ] **Shareable product?** Decide after the Phase 0 pilots on real data show whether the skills hold up. If yes: a fixture generator, a public README, and example `fields` maps for common tools (Jira, AWS CUR, Google Calendar, Zendesk, an HRIS).

## Tracked on the work side

The work that needs the employer's real systems is tracked in that workspace on the work account, not here: the source map (F1, including every real source connection), the Phase 0 pilots, reusing the claims/leak/TODO checks, the branded manager deck, re-running the item script on the real TODO, and the plan's open questions on where real reports go, reuse vs port of the checks, and Phase 1 scope.
