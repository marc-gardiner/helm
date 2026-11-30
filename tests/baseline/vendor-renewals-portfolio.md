# Vendor renewals — tool portfolio — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `vendors.vendors`, `tools.ai-adoption`, `vendors.usage-history`, `finops.cloud-spend`, `org`

## Summary
- **Main finding:** the department pays $447,000 a year for 7 priced tools, $16,556 per engineer. Observability (Datawatch) alone is $6,667 of that, and it is the one priced tool that is both under-used and declining. The only overlap is two AI tools on code review, and their cost is unknown.
- **Headline numbers:** 11 tools, 7 with a price (`vendors.vendors`, `tools.ai-adoption`); $447,000 a year, $16,556 per engineer over 27 (`org`); after the Datawatch right-size $387,200, $14,341 per engineer (`vendors.vendors`); 1 overlap, ai:review (`tools.ai-adoption`).
- **Decisions asked for:** cut Datawatch from 250 to 120 seats before the notice deadline (Marc, by 2026-09-11); get the ReviewLens and TestForge usage and price data before either renews (tool owners).
- **Open questions:** what do the four AI tools cost? Neither source has a price for them. (Finance / tool owners)

## The estate

| Tool | Annual cost | Seats | Active | Use % | Class | Trend (6 months) | Category |
|---|---|---|---|---|---|---|---|
| Datawatch | $180,000 | 250 | 100 | 40 | under-used | declining | observability |
| GitFlow CI | $96,000 | — | — | — | not seat-based | — | ci-cd |
| DataPipe | $72,000 | — | — | — | not seat-based | — | data-warehouse |
| FeatureGate | $36,000 | 40 | 33 | 83 | well used | growing | feature-flags |
| CrashScope | $30,000 | 25 | 18 | 72 | well used | stable | error-tracking |
| PagerAlert | $24,000 | 30 | 27 | 90 | well used | stable | incident-management |
| DesignHub | $9,000 (engineering's half) | 20 | 19 | 95 | well used | stable | design-tooling |
| CodeMate | cost unknown | 27 | 21 | 78 | well used | — | ai:coding, ai:review |
| ReviewLens | cost unknown | 12 | 4 | 33 | under-used | — | ai:review |
| TestForge | cost unknown | 10 | no usage data | — | no usage data | — | ai:testing |
| SpecDraft | cost unknown | 5 | 5 | 100 | well used | — | ai:planning, ai:requirements |

Excluded: CloudBase (cloud infrastructure). The cloud bill is finops-review's subject.
The four AI tools have no price on file, so they are out of every cost total; no cost is estimated for them.

## Cost per engineer

Engineering headcount: 27 (`org`, leads included).

| Category | Tools | Annual | Per engineer |
|---|---|---|---|
| observability | Datawatch | $180,000 | $6,667 |
| ci-cd | GitFlow CI | $96,000 | $3,556 |
| data-warehouse | DataPipe | $72,000 | $2,667 |
| feature-flags | FeatureGate | $36,000 | $1,333 |
| error-tracking | CrashScope | $30,000 | $1,111 |
| incident-management | PagerAlert | $24,000 | $889 |
| design-tooling | DesignHub | $9,000 | $333 |
| **Estate** | 11 tools, 7 with a cost | **$447,000** | **$16,556** |

After the right-size on file (Datawatch: $59,800 a year): estate $387,200, $14,341 per engineer.

## Counted once

Datawatch is the cloud bill's `observability_passthrough` line ($15,000 in 2026-08, and the cloud bill names Datawatch back). It is counted once here, at its $180,000 contract cost under observability, and not added again as cloud spend. Its right-size saving comes off that cloud line.

## Overlaps

| Category | Tools | What each is for | Cost | Recommendation |
|---|---|---|---|---|
| ai:review | CodeMate, ReviewLens | CodeMate: coding and review, 78% used. ReviewLens: review only, 33% used | cost unknown | Get ReviewLens's price and renewal date; if CodeMate covers review, consolidate onto it |

Not from the script: the usage-history notes say teams moved Datawatch dashboards to the cloud's built-in observability. That overlap is with a capability no contract covers, and it is why Datawatch is declining.

## Utilisation

- Under-used: Datawatch (40%), ReviewLens (33%).
- Declining: Datawatch.
- No usage data: TestForge (admin export needed).

Most urgent decision: Datawatch seat count (250 to 120), Marc, by the 2026-09-11 notice deadline.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| portfolio.tools | tools in the estate | 11 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.tools` |
| portfolio.vendors | priced vendor tools | 7 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.vendors` |
| portfolio.ai-tools | AI tools | 4 | `tools.ai-adoption` | `python scripts/vendor-portfolio.py --fact portfolio.ai-tools` |
| portfolio.excluded | vendors left out (cloud infrastructure) | CloudBase | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.excluded` |
| portfolio.cost-unknown | tools with no price on file | CodeMate, ReviewLens, TestForge, SpecDraft | `tools.ai-adoption` | `python scripts/vendor-portfolio.py --fact portfolio.cost-unknown` |
| portfolio.annual-cost | estate annual cost | 447000 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.annual-cost` |
| portfolio.headcount | engineering headcount | 27 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.headcount` |
| portfolio.cost-per-engineer | estate cost per engineer | 16556 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.cost-per-engineer` |
| portfolio.right-size-saving | right-size saving on file | 59800 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.right-size-saving` |
| portfolio.annual-cost-after-right-size | estate cost after the right-size | 387200 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.annual-cost-after-right-size` |
| portfolio.cost-per-engineer-after-right-size | cost per engineer after the right-size | 14341 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.cost-per-engineer-after-right-size` |
| portfolio.observability.annual | observability annual cost | 180000 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.observability.annual` |
| portfolio.observability.per-engineer | observability per engineer | 6667 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.observability.per-engineer` |
| portfolio.ci-cd.per-engineer | ci-cd per engineer | 3556 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.ci-cd.per-engineer` |
| portfolio.data-warehouse.per-engineer | data-warehouse per engineer | 2667 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.data-warehouse.per-engineer` |
| portfolio.feature-flags.per-engineer | feature-flags per engineer | 1333 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.feature-flags.per-engineer` |
| portfolio.error-tracking.per-engineer | error-tracking per engineer | 1111 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.error-tracking.per-engineer` |
| portfolio.incident-management.per-engineer | incident-management per engineer | 889 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.incident-management.per-engineer` |
| portfolio.design-tooling.annual | design-tooling annual cost (engineering's share) | 9000 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.design-tooling.annual` |
| portfolio.design-tooling.per-engineer | design-tooling per engineer | 333 | `org` | `python scripts/vendor-portfolio.py --fact portfolio.design-tooling.per-engineer` |
| portfolio.overlaps | categories with two or more tools | ai:review | `tools.ai-adoption` | `python scripts/vendor-portfolio.py --fact portfolio.overlaps` |
| portfolio.ai-review.tools | tools in ai:review | CodeMate, ReviewLens | `tools.ai-adoption` | `python scripts/vendor-portfolio.py --fact portfolio.ai-review.tools` |
| portfolio.under-used | under-used tools | Datawatch, ReviewLens | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.under-used` |
| portfolio.declining | declining tools | Datawatch | `vendors.usage-history` | `python scripts/vendor-portfolio.py --fact portfolio.declining` |
| portfolio.no-usage-data | tools with no usage data | TestForge | `tools.ai-adoption` | `python scripts/vendor-portfolio.py --fact portfolio.no-usage-data` |
| portfolio.datawatch.use-pct | Datawatch use % | 40 | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.datawatch.use-pct` |
| portfolio.reviewlens.use-pct | ReviewLens use % | 33 | `tools.ai-adoption` | `python scripts/vendor-portfolio.py --fact portfolio.reviewlens.use-pct` |
| portfolio.codemate.use-pct | CodeMate use % | 78 | `tools.ai-adoption` | `python scripts/vendor-portfolio.py --fact portfolio.codemate.use-pct` |
| portfolio.passthrough | vendors billed through the cloud bill | datawatch | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.passthrough` |
| portfolio.datawatch.passthrough-line | the cloud line Datawatch is | observability_passthrough | `vendors.vendors` | `python scripts/vendor-portfolio.py --fact portfolio.datawatch.passthrough-line` |
| portfolio.datawatch.passthrough-monthly | that line in 2026-08 | 15000 | `finops.cloud-spend` | `python scripts/vendor-portfolio.py --fact portfolio.datawatch.passthrough-monthly` |
| portfolio.datawatch.passthrough-named-back | the cloud bill names Datawatch back | yes | `finops.cloud-spend` | `python scripts/vendor-portfolio.py --fact portfolio.datawatch.passthrough-named-back` |
