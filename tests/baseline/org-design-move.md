# Org design — move payment-intents-api to Platform — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: private
Sources: `org`, `architecture.service-map`, `planning.capacity`, `code.activity`, `knowledge.ownership`, `career.engineers`, `org.ownership-claims`, `repos.settings`, `people.names`

## Summary
- **Main finding:** moving payment-intents-api to Platform frees Growth and Mobile from waiting on Ledger, but it moves the waiting rather than removing it: Platform takes 3 more consumer pairs and 2 more high-friction edges on the same 15 net sprints, and no one who knows the API comes with it unless a person moves too.
- **Headline numbers:** Growth waits on 2 teams → 1, Mobile 3 → 2 (`architecture.service-map`); Platform serves 6 → 9 consumer pairs (`architecture.service-map`); Platform net sprints 15 → 15 without people, 18.8 with devi-menon (`planning.capacity`); primary holders in Platform after the move: 0 (`knowledge.ownership`)
- **Decisions asked for:** option A (contract first) or B (move with a person) — the VP, at FY27 planning
- **Open questions:** who owns the payments-api repo the API lives in? It is one of the world-model conflicts (Ledger and Platform leads)

Ownership: from the world-model snapshot `.untracked/world-model-2026-09-01.json`. payment-intents-api has one agreed owner (Ledger).

## Move effect

| Team | Measure | Before | After A (no people) | After B (with devi-menon) |
|---|---|---|---|---|
| growth | teams waited on | 2 | 1 | 1 |
| mobile | teams waited on | 3 | 2 | 2 |
| ledger | services consumed from other teams | 4 | 5 | 5 |
| ledger | high-friction edges in | 2 | 0 | 0 |
| platform | consumer pairs served | 6 | 9 | 9 |
| platform | high-friction edges in | 1 | 3 | 3 |
| platform | net feature sprints | 15 | 15 | 18.8 |
| ledger | net feature sprints | 23 | 23 | 19.2 |
| platform | monthly people cost ($) | 155000 | 155000 | 180000 |
| department | platform-shaped services in non-platform teams | 3 | 2 | 2 |
| platform | primary / secondary holders of the API | 0 / 0 | 0 / 0 | 0 / 1 |

- **Autonomy:** Growth and Mobile stop waiting on Ledger. Ledger now consumes the API from Platform (one more dependency), and the two high-friction edges move with the API onto Platform; the move doesn't change their level by itself.
- **Capacity:** with no people, Platform — already the binding constraint — takes the serving load on unchanged capacity. Moving devi-menon adds 3.8 net sprints at Ledger's cost.
- **Knowledge:** the only primary holder (priya-raman, the Ledger lead) stays in Ledger either way. B brings the secondary; neither option makes Platform able to change the API alone.

## Options

- **A — Service contract first, no move.** Publish an SLA and a contract for payment-intents-api while Ledger keeps it; revisit the move at FY27 planning. Two-way door.
- **B — Move with the secondary holder.** Transfer the API and devi-menon to Platform, with a transfer plan from the Ledger lead (`knowledge-map`). One-way door for the person.

Recommendation: A now, B decided at FY27 planning, once the payments-api repo conflict is settled and a transfer plan exists.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| org-move.payment-intents-api.growth.waits-on.before | Teams Growth waits on, before | 2 | `architecture.service-map` | `python scripts/org-move.py --fact growth.waits-on.before` |
| org-move.payment-intents-api.platform.growth.waits-on.after | Teams Growth waits on, after | 1 | `architecture.service-map` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact growth.waits-on.after` |
| org-move.payment-intents-api.mobile.waits-on.before | Teams Mobile waits on, before | 3 | `architecture.service-map` | `python scripts/org-move.py --fact mobile.waits-on.before` |
| org-move.payment-intents-api.platform.mobile.waits-on.after | Teams Mobile waits on, after | 2 | `architecture.service-map` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact mobile.waits-on.after` |
| org-move.payment-intents-api.platform.ledger.dependencies.after | Services Ledger consumes from others, after | 5 | `architecture.service-map` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact ledger.dependencies.after` |
| org-move.payment-intents-api.platform.serves.before | Consumer pairs Platform serves, before | 6 | `architecture.service-map` | `python scripts/org-move.py --fact platform.serves.before` |
| org-move.payment-intents-api.platform.platform.serves.after | Consumer pairs Platform serves, after | 9 | `architecture.service-map` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact platform.serves.after` |
| org-move.payment-intents-api.platform.platform.high-friction-in.after | High-friction edges into Platform, after | 3 | `architecture.service-map` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact platform.high-friction-in.after` |
| org-move.payment-intents-api.platform.platform.net-sprints.after | Platform net sprints, after A | 15 | `planning.capacity` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact platform.net-sprints.after` |
| org-move.payment-intents-api.platform+devi-menon.platform.net-sprints.after | Platform net sprints, after B | 18.8 | `planning.capacity` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --people devi-menon --fact platform.net-sprints.after` |
| org-move.payment-intents-api.platform+devi-menon.ledger.net-sprints.after | Ledger net sprints, after B | 19.2 | `planning.capacity` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --people devi-menon --fact ledger.net-sprints.after` |
| org-move.payment-intents-api.platform+devi-menon.platform.cost.after | Platform monthly people cost after B ($) | 180000 | `org` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --people devi-menon --fact platform.cost.after` |
| org-move.payment-intents-api.platform.misplaced.after | Platform-shaped services in non-platform teams, after | 2 | `architecture.service-map` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact misplaced.after` |
| org-move.payment-intents-api.platform.holders.primary-in-new-team | Primary holders in Platform after A | 0 | `knowledge.ownership` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --fact holders.primary-in-new-team` |
| org-move.payment-intents-api.platform+devi-menon.holders.secondary-in-new-team | Secondary holders in Platform after B | 1 | `knowledge.ownership` | `python scripts/org-move.py --unit system:payment-intents-api --to platform --people devi-menon --fact holders.secondary-in-new-team` |
