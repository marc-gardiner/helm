# Roadmap

Forward-looking only. Completed work is in `CHANGELOG.md`.

30 skills read named sources through a config; the example config points them all
at the mock data. The build list Marc decided on 2026-11-30 is done except the UI,
which has a spec. What's left: the UI, two gaps the spec found, items waiting for
real data, and the product decision.

## To build next

- [ ] **Local Helm UI** — build it from `plans/helm-ui.md`, after Marc answers the spec's open questions (Mermaid rendering, when re-checks run, a budget cap per run, the model, run sessions, where UI settings live, MCP sources in Phase 2). The UI runs only on Marc's machine and is never hosted, because much of the data is private.
  - **Phase 1, read-only:** browse the reports in `output_dir`, their figures and the sources and tiers behind them, plus live figures from the scripts' `--json`. It adds no new numbers.
  - **Phase 2, run skills:** run a skill through background Claude Code (`claude -p`) and show the report it writes. The spec lists the headless flags still to verify first.
- [ ] **Tier and sources in every figure script's `--json`** — only `ops-dates`, `security-findings` and `leads-note-inputs` state a tier today, so the UI has to treat every other script's output as private (a gap the UI spec found).
- [ ] **A spend script** — no script computes cloud spend, so finops figures come only from reports. The UI's spend panel needs one (a gap the UI spec found).

## Waiting for real data

- [ ] **Per-field tiers** — fields like an escalation's `customer` are private-only, but tiers are per key today. `leak-check` already blocks customer names in shared reports, so the cost is a coarser report, not a leak. Revisit once real sources show how many fields need it.
- [ ] **Product's quality key results** (E14) — a source key once their real format is known.
- [ ] **`org-design`** — explicit team APIs and interaction modes once real team topologies are documented; team-stability / reorg-history tracking once there is real roster history.

## Platform

- [ ] **Shareable product?** Decide after the Phase 0 pilots on real data show whether the skills hold up. If yes: a fixture generator, a public README, and example `fields` maps for common tools (Jira, AWS CUR, Google Calendar, Zendesk, an HRIS).

## Tracked on the work side

The work that needs the employer's real systems is tracked in that workspace on the work account, not here: the source map (F1, including every real source connection), the Phase 0 pilots, reusing the claims/leak/TODO checks, the branded manager deck, re-running the item script on the real TODO, and the plan's open questions on where real reports go, reuse vs port of the checks, and Phase 1 scope.
