---
name: support-triage
argument-hint: "[squad|all]"
description: >
  Analyse the support ticket backlog to find the most impactful fixes: cluster tickets by root
  cause, score each cluster by impact (volume x severity x weighted customer tier x trend, adjusted
  for reopen rate and escalations) against fix effort, and produce a ranked "fix these" list with
  quick wins and strategic fixes called out separately. Cross-references incidents, initiatives, and
  quality signals so fixes already in motion are not double-counted. Reads the support tickets source
  directly. Activate on "support triage", "/support-triage", "support backlog", "most impactful
  fixes", "what should we fix from support", "ticket analysis". Produces a report in the configured output_dir.
---

# support-triage

Turns a support backlog into an engineering priority list ranked by customer
impact per unit of effort. Saved to `<output_dir>/support-triage-<date>.md`.

## Does / does not

**Does:** cluster, score, rank, and separate quick wins from strategic fixes;
connect each cluster to any initiative or incident already addressing it.

**Does not:** create tickets, reply to customers, or commit fixes to a sprint —
it hands Marc and the leads the ranked list to pull from.

## Definition of done

- [ ] Every cluster scored with the impact formula, inputs shown for at least the top 3.
- [ ] Ranked table: cluster, squad, severity, volume, trend, impact score, effort, score ÷ effort, and whether a fix is already in motion.
- [ ] "Most impactful fixes" — top 3–5 written up with a one-line business case, root cause, the specific fix, and the owner.
- [ ] "Quick wins" — S-effort clusters with a meaningful score, called out even if not top-ranked.
- [ ] "Strategic fixes" — clusters whose real fix is an initiative in flight, with the support-load reduction quantified.
- [ ] "Not worth prioritising now" stated explicitly.
- [ ] Report written to `<output_dir>/support-triage-<date>.md`.

## Data it reads

- `support.tickets` — the clustered backlog, weights, per-cluster metadata
- `incidents.postmortems` + `incidents.oncall-rota` — incidents a cluster traces back to (e.g., in the mock data, TICK-MOB-01 ↔ INC-252)
- `initiatives` — initiatives that would close a cluster (e.g., in the mock data, TICK-CHK-01 ↔ Unified Checkout)
- `quality.quality-signals` — escaped-defect corroboration
- `metrics.dora` — CFR context for regression-driven clusters

## The impact score

For each cluster:

```
impact = count
       × severity_weight[severity]
       × tier_factor            (sum of tier_count × tier_weight, ÷ count — the average tier weight per ticket)
       × trend_multiplier       (rising 1.3, flat 1.0, declining 0.6)
```

Then adjust:
- **× (1 + reopened_pct/100)** — a high reopen rate means the workaround does not hold.
- **Escalation override** — a cluster with named enterprise escalations or churn threats goes into "Most impactful fixes" regardless of its raw score, with the escalation named. It does not change the number.

Divide by effort (S=1, M=3, L=8) for the **score ÷ effort** ranking. Show both:
raw impact (how much it hurts) and score ÷ effort (where the ROI is).

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. A squad name → clusters owned by that squad. `all` / none →
whole backlog.

### 1 — Score every cluster
Apply the formula. Compute `tier_factor` from the per-tier counts and
`tier_weights` in the source. Keep the long tail (in the mock data, `TICK-MISC`) out of the ranking
but report its size.

### 2 — Cross-reference what's already moving
For each cluster, check `already_addressed` and `links`. If an initiative or
incident action already covers it, mark it so it is not proposed as new work —
but still show its score, because it tells you what shipping that initiative is
worth.

### 3 — Rank and split
- **Ranked table** by score ÷ effort.
- **Most impactful fixes:** the top 3–5 by raw impact, written up.
- **Quick wins:** effort S and **score ÷ effort** above the median score ÷ effort
  of the ranked clusters (long tail excluded). Use score ÷ effort, not raw
  impact: by raw impact only the top-ranked cluster clears the median, and the
  list adds nothing.
- **Strategic fixes:** real fix is an in-flight initiative; quantify the support
  load it removes.
- **Not now:** low score / long tail — say so explicitly.

### 4 — Write the report
Fill `templates/support-triage.md` (keep its `Config:` line under the title). Save to
`<output_dir>/support-triage-<date>.md`. End with the single fix to start this
sprint and the one strategic initiative the backlog most justifies.

## House rules

- Rank by impact per effort, but always show raw impact too — the biggest hurt and the best ROI are often different clusters.
- Do not propose work that an initiative already covers as if it were new. Attribute it.
- A rising P3 that hits daily-active users can outrank a declining P1 that is already mitigated. Trend matters.
- Name a suspected root cause for every top cluster, or say "needs investigation" — a cluster with no cause is not yet actionable.
