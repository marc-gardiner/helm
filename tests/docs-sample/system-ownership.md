# Who knows what — system ownership notes

*Fictional test data for Helm's `docs` source kind. It describes the same mock
department as `mock-data/`, written as a team wiki page instead of JSON. It covers
five of the seven systems in `mock-data/knowledge/ownership.json`; settlement-engine
and mobile-release-pipeline are deliberately left out. Last tidied 2026-08-28.*

Each section below is one system. "Leads changes" means the person can design and
lead a change on their own. "Can make safe changes" means they can ship a change
with some context from someone else. Anyone not listed is, at best, aware of it.

---

## Payment intents API — Ledger · critical

The API Unified Checkout and pricing-revamp both build on.

- **Leads changes:** Priya Raman
- **Can make safe changes:** Devi Menon

Devi is being grown into this, but the handover isn't finished. Until it is, if
Priya is out, nobody can lead a change here.

## Auth service — Platform · critical

- **Leads changes:** Tomás Guerrero, Nadia Rahman
- **Can make safe changes:** Lee Park

Tomás moved up to squad lead, so in practice he has much less hands-on time here
than the list suggests. Nadia's growth goal is to close that gap.

## CI/CD pipeline — Platform · high

- **Leads changes:** Tomás Guerrero
- **Can make safe changes:** Owen Blake

Only one person can lead changes, and he's now the squad lead. INC-247 took longer
to fix partly because of this. The ephemeral-runner overhaul is the obvious chance
to bring Owen up to leading changes.

## Experimentation platform — Growth · high

- **Leads changes:** Alex Kim, Bella Cruz
- **Can make safe changes:** Ivan Petrov

Looks fine on paper. But Bella is on the retention watch list, and if she goes,
Alex is the only one who can lead changes.

## Data warehouse and pipelines — Growth · medium

- **Leads changes:** Ivan Petrov
- **Can make safe changes:** nobody yet

Ivan is the only person who understands it end to end, including the DataPipe
double-write. There's no second person at all.
