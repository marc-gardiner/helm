# Roadmap

Forward-looking only. Completed work is in `CHANGELOG.md`.

As of v2.2, 22 skills exist and read named sources through a config; the example
config points them all at the mock data. What's left is wiring real sources, a few
extensions, and the product decision.

## Real sources (one local config entry per source)

Skills no longer need changing to read real data. For each source below, write an
entry in a git-ignored `helm.config.local.toml` (`file`, `docs`, a read-only
`command`, or an `mcp` server) that can supply the fields `docs/SOURCES.md` lists
for its key, then run `python scripts/check-config.py`. The expensive part is
still access: each needs the real system and real credentials. See
`docs/ARCHITECTURE.md`.

- [ ] Trello / Jira — `flow-audit`, `capacity-plan` read real board state, WIP, cycle time
- [ ] Cloud billing (AWS CUR / GCP billing export) — `finops-review`, `tech-debt`
- [ ] Google Calendar — `ops-calendar` reads real events (writing renewal deadlines and prep blocks back is a separate, write-capable feature; sources are read-only)
- [ ] Vulnerability scanner + compliance tracker — `security-posture`
- [ ] Support tool (Zendesk / Intercom) — `support-triage`
- [ ] HRIS / comp data — `attrition-watch`, `growth-plan`, `hiring-kit`, `org-design` (team types, spans, reporting lines)
- [ ] Service catalog / Backstage / IaC — `architecture.service-map` (service ownership and dependency edges) for `org-design`
- [ ] Gmail — stakeholder-comms context for `exec-brief`

## Riva TODO plan (`plans/riva-todo-features.md`) — what's left

Built and tested on mock data (see `CHANGELOG.md`). Still open:

- [ ] **F1 Riva source map** — write the local config from the Riva workspace (it holds the real paths); `check-config.py` must pass with every key resolved or `none`. Reports go to a folder outside this repo (E9 enforces it)
- [ ] **Phase 0 pilots on real data** — `retro` timeline mode on a real rollout (E1) and `knowledge-map` on the bus-factor data (E7), run from the Riva workspace
- [ ] **Reuse the Riva claims, leak and TODO checks** — point `checks.claims` / `checks.leak` at them as `command` sources (plan open question 2)
- [ ] **A source key for pull-request activity** — `architecture-decision` reconcile reports PR links as "no data"; `flow-audit` has no merge-to-release time or revert rate
- [ ] **Per-field tiers** — fields like an escalation's `customer` are private-only, but tiers are per key today; only whole-field drops exist
- [ ] **Product's quality key results** (E14) — a source key once their real format is known
- [ ] **`world-model` workstream diagram** — the optional visual map
- [ ] **`exec-brief --audience manager` branded deck** — runs through the Riva brand skill in the Riva workspace
- [ ] **Re-run the item script** against the real TODO and backlog and map any new items (plan definition of done)
- [ ] **Plan open questions for Marc** — where real reports go, reuse vs port the Riva checks, team-level workload only (built that way), `project-charter` timing (a first version is built), Phase 1 scope
- [ ] **Tier choice to confirm** — the freeze window is an argument to `release-readiness` because only `people.leave` (private) holds it. (Settled 2026-11-29: `career.engineers` stays private, so the full `flow-audit` and `operating-rhythm` reports are private; `flow-stats.py --no-private` gives the internal version for leads.)

## Mock test data

Open questions from the 2026-11 smoke test. `scripts/check-fixtures.py` passes; Kai's missing watch-list entry is its one remaining warning.

- [ ] Judgement calls to settle: lead-score scale vs readiness labels, Kai missing from the watch list, the Datawatch saving ($60k vs $93.6k linear), the Savings Plan saving baseline, whether the observability passthrough is Datawatch, three (not two) platform capabilities in stream teams, debt-paydown candidates counted in demand, and per-squad sizes for roadmap candidates

## Proven bugs not yet fixed (bug loop 2026-11-29, batch 2)

Each has a gated failing repro in `tests/bughunt/` (run with `HELM_BUGHUNT=1`) and fix instructions in `tests/bughunt/REMEDIATION.md`. Fixing one = make its repro pass, drop the gate.

- [ ] HB-013 + HB-014 — `okr-review` draft mode uses `planning.capacity` without declaring it, and the equivalence test misses the dropped input
- [ ] HB-015 + HB-016 — `run-tests.py`: the skills-bad case uses the active config (false fail under `HELM_CONFIG` or a local config); `command-confirm.toml` passes even when it also has an error
- [ ] HB-017 — `test_equivalence.py`'s widening allowance lists today's fixture files, so adding a valid post-mortem or initiative fails the suite
- [ ] HB-018 + HB-019 — `check-fixtures.py`: attrition-rate tolerance too loose; `check_meetings` mishandles quarterly cadence, a 1:1 in hours, and a monthly 1:1
- [ ] HB-020 — W1 misses SQL `DROP`/`INSERT`/`TRUNCATE`, `curl -d/-F/-T`, `gh api -f`, `gh issue comment`, `gh secret set`

## Extensions to existing skills

- [ ] `growth-plan` — full performance-review drafting (not just the development plan)
- [ ] `quality-review` / `tech-debt` — wire mutation testing and a flaky-test tracker in CI
- [ ] `okr-review draft` — multi-level cascade (squad → engineer), not just one level
- [ ] `exec-brief` — a dedicated `board-pack` skill if the board `--audience` mode proves too thin for a real quarterly pack
- [ ] `vendor-renewals` — a full tool-estate / per-engineer tooling-cost portfolio view
- [ ] `org-design` — model explicit team APIs and interaction modes once real team topologies are documented; add team-stability / reorg-history tracking so churn shows up as a cost
- [ ] HTML dashboard rendering for metrics, OKRs, spend, and the risk register

## Deeper capabilities

- [ ] **Customer-impact loop** — pair `support-triage` with an outbound view: which shipped changes moved which support/CSAT signal. Closes the build → feel loop.
- [ ] **Comms cascade, the rest** — `leads-note` covers the weekly note to the leads; still open: all-hands prep and the leads → engineers step.
- [ ] **Manager README** — Marc's explicit operating principles as a one-time artifact leads calibrate against.
- [ ] **Time-to-first-PR in `ramp-tracker`** — needs a source key for pull-request activity (see below).

## Platform

- [ ] Decide whether Helm ships as a shareable product (building-in-public) — package the skills + a fixture generator so another eng leader can adopt it with their own data
