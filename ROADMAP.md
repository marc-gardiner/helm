# Roadmap

Forward-looking only. Completed work is in `CHANGELOG.md`.

As of v2.1, 22 skills exist and run against mock data. What's left is the
connectors (the one genuinely expensive part), a few extensions, and the product
decision.

## Live connectors (replace the mock fixtures)

The one part of Helm that isn't cheap — each needs the real system and real
credentials. Approach: build an adapter that emits the same shape as the fixture,
then repoint the skill's "Data it reads". See `docs/ARCHITECTURE.md`.

- [ ] Trello / Jira — `flow-audit`, `capacity-plan` read real board state, WIP, cycle time
- [ ] Cloud billing (AWS CUR / GCP billing export) — `finops-review`, `tech-debt`
- [ ] Google Calendar — `ops-calendar` reads real events, writes renewal deadlines + prep blocks back
- [ ] Vulnerability scanner + compliance tracker — `security-posture`
- [ ] Support tool (Zendesk / Intercom) — `support-triage`
- [ ] HRIS / comp data — `attrition-watch`, `growth-plan`, `hiring-kit`, `org-design` (team types, spans, reporting lines)
- [ ] Service catalog / Backstage / IaC — `org-design` reads a real `architecture/service-map.json` (service ownership and dependency edges) instead of the fixture
- [ ] Gmail — stakeholder-comms context for `exec-brief`

## Fixture data

Open questions from the 2026-11 smoke test; `scripts/check-fixtures.py` fails until the first is resolved.

- [ ] O2-KR2 / O2-KR3 `current` (17 / 60) don't match the metrics they're built from (17.6 / 58.4)
- [ ] Weekend dates: every sprint runs Tue → Sat; GitFlow CI and DesignHub notices fall on Sundays; two milestone / action dates fall on Saturdays
- [ ] Judgement calls to settle: lead-score scale vs readiness labels, Kai missing from the watch list, the Datawatch saving ($60k vs $93.6k linear), the Savings Plan saving baseline, whether the observability passthrough is Datawatch, three (not two) platform capabilities in stream teams, debt-paydown candidates counted in demand, and per-squad sizes for roadmap candidates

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
- [ ] **Comms cascade** — how a message travels board → VP → Marc → leads → engineers without distortion; all-hands prep, the weekly note (downward companion to `exec-brief`'s upward view).
- [ ] **Manager README** — Marc's explicit operating principles as a one-time artifact leads calibrate against.
- [ ] **Onboarding / ramp tracking** — 30/60/90 checkpoints, time-to-first-PR, against `hiring-kit`'s onboarding plans.

## Platform

- [ ] Decide whether Helm ships as a shareable product (building-in-public) — package the skills + a fixture generator so another eng leader can adopt it with their own data
