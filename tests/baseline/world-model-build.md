# World model — ownership snapshot — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: private
Sources: `org.ownership-claims`, `org`, `career.engineers`, `repos.settings`, `knowledge.ownership`, `architecture.service-map`, `people.names`

## Summary
- **Main finding:** 16 of 20 units have one agreed owner. Three are in dispute, and the one that matters most is the payments-api repo: CODEOWNERS says Ledger, the team-topology config says Platform, and it is the repo behind the payment API other squads build on. The checkout flow has no owner in any source.
- **Headline numbers:** conflicts — 3 (`org.ownership-claims`); unowned units — 1 (`org.ownership-claims`, `architecture.service-map`); roster drift — 2 people (`org.ownership-claims`, `career.engineers`)
- **Decisions asked for:** the Ledger and Platform leads settle payments-api ownership (it decides who reviews every change to it); the director assigns an owner for the checkout flow
- **Open questions:** is legacy-billing archived? (the Ledger lead)

Snapshot: `.untracked/world-model-2026-09-01.json` (check-snapshot: 0 errors)

## Conflicts

| # | Question | Source A says | Source B says | Who to ask |
|---|---|---|---|---|
| 1 | Who owns repo payments-api: ledger or platform? | CODEOWNERS:payments-api:1 (2026-08-28): ledger; also the code host's team list | team-topology.yaml:11 (2026-05-20): platform | priya-raman (ledger lead) and tomas-guerrero (platform lead); the director decides if they don't agree |
| 2 | Who owns path mobile-app/sdk/analytics/: growth or mobile? | CODEOWNERS:mobile-app:7 (2026-08-28): growth | team-topology.yaml:21 (2026-05-20): mobile | dana-whitfield (growth lead) and kai-nakamura (mobile lead) |
| 3 | Who owns system experimentation-platform: growth or platform? | repo-page:experimentation-platform (2026-07-01): growth; also the knowledge map and service map | data-flow-diagram:v4 (2026-06-10): platform | dana-whitfield (growth lead) and tomas-guerrero (platform lead) |

Why they matter: #1 is the repo behind the payment API that, per Ledger's mission in `org`, other squads build on; #2 is a Mobile path whose CODEOWNERS entry routes reviews to Growth; #3 is a platform-shaped service the service map places inside Growth. `org-design move` costs each change once the owner is named.

## Unowned units

| Unit | Mentioned by | Teams that consume it | Who decides |
|---|---|---|---|
| system:checkout-flow | data-flow-diagram:v4, team-topology.yaml:22, architecture.service-map:checkout-flow | ledger, growth, mobile | the director |

## Roster drift

| Drift | Person id | Team | Source |
|---|---|---|---|
| In claims, not on the roster | jo-reyes | ledger | team-topology.yaml:51 |
| On the roster, in no claim | sam-okafor | ledger | career.engineers |

Repo claims the code host doesn't list: legacy-billing (team-topology.yaml:20); confirm it is archived, then drop the claim.

## Answers so far

None yet.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| world-model.units | Units in the snapshot | 20 | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.units` |
| world-model.owned-units | Units with one agreed owner | 16 | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.owned-units` |
| world-model.conflicts | Units whose sources disagree | 3 | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.conflicts` |
| world-model.workstream-conflicts | Workstreams whose sources disagree | 0 | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.workstream-conflicts` |
| world-model.unowned | Units no source gives an owner | 1 | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.unowned` |
| world-model.roster-drift | People in drift | 2 | `career.engineers` | `python scripts/world-model.py --fact world-model.roster-drift` |
| world-model.claims-not-on-roster | In claims, not on the roster | jo-reyes | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.claims-not-on-roster` |
| world-model.roster-not-in-claims | On the roster, in no claim | sam-okafor | `career.engineers` | `python scripts/world-model.py --fact world-model.roster-not-in-claims` |
| world-model.answers | Conflicts answered | 0 | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.answers` |
