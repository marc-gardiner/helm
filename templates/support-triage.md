# Support triage — most impactful fixes — {date}

Config: {config}

Window: {start}–{end}. Backlog: {N} open tickets across {M} clusters.
Sources: `support.tickets` (+ incidents, initiatives, quality signals).

## Ranked clusters

| Rank | Cluster | Squad | Sev | Tickets | Trend | Impact score | Effort | Score ÷ effort | Already addressed? |
|---|---|---|---|---|---|---|---|---|---|
| 1 | {title} | {squad} | {P?} | {n} | {rising/flat/declining} | {score} | {S/M/L} | {ratio} | {yes/partly/no + link} |

> Impact score = tickets × severity weight × weighted customer-tier mix × trend multiplier, adjusted for reopen rate and CSAT/escalation signal. Show the formula inputs for the top 3.

## Most impactful fixes

### 1. {cluster title} — {one-line business case}
- **What customers experience:** {plain language}
- **Who it hits:** {tier mix, notable escalations}
- **Root cause (suspected):** {from the data}
- **The fix:** {specific}, owner {squad/name}, effort {S/M/L}
- **Why it's #1:** {volume × severity × trend, and what closing it returns}
- **Already in motion?** {covered by an initiative/incident action — or not}

## Quick wins (high score, low effort)

{Clusters where effort is S and score is meaningful — the ones to pull into the next sprint regardless of the top-line ranking.}

## Strategic fixes (the backlog is the business case)

{Clusters whose real fix is an initiative already in flight — e.g., in the mock data, finishing Unified Checkout closes the drifted-checkout cluster. Quantify what shipping it removes from support load.}

## Not worth prioritising now

{Low score, or long tail. Say so explicitly so nobody re-litigates it.}

## Feeds forward

{Clusters that corroborate a quality finding (→ quality-review), a risk (→ risk-scan), or belong in the exec brief's customer-impact section.}
