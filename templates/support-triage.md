# Support triage — most impactful fixes — {date}

> Open with the block from `templates/_header.md` (Config, As of, Tier, Sources, Summary).
> Delete this note.

Window: {start}–{end}. Backlog: {N} open tickets across {M} clusters.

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

## Code health vs customer pain

> With `--code-health` only. Write the test table first, then the map, then the result.
> Every count comes from `scripts/code-pain-match.py`. Delete this note.

**Match test (fixed before the data was read)**

| Term | Definition |
|---|---|
| hot spot | 40+ commits and 5+ defect-fix commits in 90 days |
| pain | mapped clusters hold 20+ tickets |
| match | both |
| overlap | matches ÷ modules hot or in pain |
| verdict | 60%+ shapes match · 30–59% partial match · under 30% shapes differ |

**Map** (cluster → module, and why): `--map {module=cluster,...}`

| Cluster | Module | Why (from the cluster's cause) |
|---|---|---|
| {id} | {repo/path} | {phrase} |

Unmapped: {clusters with no code home}.

| Module | Team | Churn | Defect fixes | Tickets | Cell |
|---|---|---|---|---|---|
| {repo/path} | {team} | {n} | {n} | {n} | match / hot, no pain / pain, not hot / neither |

**Result:** {verdict} — overlap {n}% ({matches} of {hot or pain}). {What it means for the paydown case, either way.}

## Customer impact (the `impact` mode)

> With `impact` only: this section, under its own header and Summary, is the whole
> report. Test table first, then the pairings. Every figure comes from
> `scripts/release-impact.py`. Delete this note.

**Test (fixed before the data was read)**

| Term | Definition |
|---|---|
| event | a release live on or before today (`release.checklists`, plus releases named by released PRs) |
| products | the products whose repos the release's PRs touched (by team when it has none) |
| before / after | up to 3 weeks before the release week / the release week and up to 2 after |
| worse / better | tickets per week up / down 25%+, or CSAT down / up 5+ points |
| caveats | already rising · short after-window · overlaps another release · a shipped PR was reverted later |

Not shipped yet (nothing to line up): {versions and dates}.

| Release | Date | Product | Tickets/week (change) | CSAT % (change) | Escalations | Signal | Caveats | Label |
|---|---|---|---|---|---|---|---|---|
| {version} | {date} | {product} | {before} → {after} ({±n%}) | {before} → {after} ({±n}) | {n} → {n} | worse / better / no clear move | {caveats or none} | correlation, not cause |

**Reading the worse and better pairings**

### {version} / {product} — {signal}
- **What moved:** {tickets and CSAT, in words}
- **What else could explain it:** {each caveat as a plain alternative}
- **What would confirm it:** {the specific check, and who can run it}

**No clear move:** {the releases that left no mark the test can see — not the same as no effect}.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| codehealth.verdict | do hot spots and support pain line up | {verdict} | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map {...} --fact codehealth.verdict` |
| impact.worse | release × product pairings that moved worse | {n} | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.worse` |
