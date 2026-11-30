# Roadmap

Forward-looking only. Completed work is in `CHANGELOG.md`.

30 skills read named sources through a config; the example config points them all
at the mock data. The build list Marc decided on 2026-11-30 is done. Next: two script
changes the UI needs, then the UI itself (its spec's questions are all answered).
After that: items waiting for real data, and the product decision.

## To build next

1. [ ] **Tier and sources in every figure script's `--json`** — only `ops-dates`, `security-findings` and `leads-note-inputs` state a tier today. Add `tier` and `sources_read` everywhere, with a test that fails any script missing them (UI spec task 0.1).
2. [ ] **A finops spend script** — monthly actual vs budget, variance, by squad and service, run-rate, waste and commitments, with fact ids. `finops-review` uses it, and its sample gets a Figures table (UI spec task 0.2).
3. [ ] **Local Helm UI** — build it from `plans/helm-ui.md`; every open question is decided. It runs only on Marc's machine and is never hosted.
   - **Phase 1, read-only:** reports, figures, sources and tiers, live figures, rendered Mermaid diagrams. Re-checks run on their own for test data, and only on click for real data.
   - **Phase 2, run skills:** background Claude Code on Opus, with a $3 cap per run and kept sessions. Skills that read MCP sources are refused in v1.

## Waiting for real data

- [ ] **Per-field tiers** — fields like an escalation's `customer` are private-only, but tiers are per key today. `leak-check` already blocks customer names in shared reports, so the cost is a coarser report, not a leak. Revisit once real sources show how many fields need it.
- [ ] **Product's quality key results** (E14) — a source key once their real format is known.
- [ ] **`org-design`** — explicit team APIs and interaction modes once real team topologies are documented; team-stability / reorg-history tracking once there is real roster history.

## Platform

- [ ] **Shareable product?** Decide after the Phase 0 pilots on real data show whether the skills hold up. If yes: a fixture generator, a public README, and example `fields` maps for common tools (Jira, AWS CUR, Google Calendar, Zendesk, an HRIS).

## Tracked on the work side

The work that needs the employer's real systems is tracked in that workspace on the work account, not here: the source map (F1, including every real source connection), the Phase 0 pilots, reusing the claims/leak/TODO checks, the branded manager deck, re-running the item script on the real TODO, and the plan's open questions on where real reports go, reuse vs port of the checks, and Phase 1 scope.
