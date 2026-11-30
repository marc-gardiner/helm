---
name: support-triage
argument-hint: "[squad|all] [--code-health] | impact"
description: >
  Analyse the support ticket backlog to find the most impactful fixes: cluster tickets by root
  cause, score each cluster by impact (volume x severity x weighted customer tier x trend, adjusted
  for reopen rate and escalations) against fix effort, and produce a ranked "fix these" list with
  quick wins and strategic fixes called out separately. Cross-references incidents, initiatives, and
  quality signals so fixes already in motion are not double-counted. With --code-health, also maps
  support clusters onto code hot spots (churn and defect fixes) under a match test fixed before the
  data is read, and states whether the shapes match — the business case for paydown, either way.
  impact = the customer-impact loop: lines up each shipped release (and the PRs it shipped) against
  weekly support tickets, CSAT and escalations per product, under a test fixed before the data is
  read; every pairing is labelled correlation, not cause, with what would confirm it. Reads the
  support sources directly. Activate on "support triage", "/support-triage", "support backlog", "most impactful
  fixes", "what should we fix from support", "ticket analysis", "code health vs customer pain",
  "do our hot spots match support pain", "business case for paydown", "customer impact of releases",
  "did that release hurt customers", "what shipped vs support trends". Produces a report in the configured output_dir.
---

# support-triage

Turns a support backlog into an engineering priority list ranked by customer
impact per unit of effort. Saved to `<output_dir>/support-triage-<date>.md`. The
`impact` mode looks the other way, from what shipped to what customers felt, and is
saved to `<output_dir>/support-triage-impact-<date>.md`.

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
- [ ] **Code health vs customer pain** (`--code-health`): the match test written out *before* the result; the cluster→module map; the hot / pain / match table; the verdict stated whichever way it falls — every count from `scripts/code-pain-match.py` in the Figures table with its Check; `python scripts/claims-check.py <report>` passes.
- [ ] Report written to `<output_dir>/support-triage-<date>.md`.

### `impact` (the customer-impact loop)
- [ ] Header from `templates/_header.md` (Tier: internal) and the Summary block; then the impact sections of `templates/support-triage.md`.
- [ ] The **test** written out first, before any result: the windows, the thresholds and the caveats, as `scripts/release-impact.py` fixes them.
- [ ] A **pairings table**: every shipped release × product it reaches, with tickets per week before → after and the change, CSAT before → after and the change, escalations before → after, the signal, the caveats, and the label **correlation, not cause** on every row.
- [ ] For every pairing whose signal is worse or better: what would confirm it (a specific check: tickets naming the version, error or crash rate by version, the trend turning back after the revert) and what else could explain it (the caveats, read in words).
- [ ] Releases not shipped yet listed as "nothing to line up".
- [ ] Every figure from `python scripts/release-impact.py`, in the Figures table with its `--fact` Check; `python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>` pass.
- [ ] Report written to `<output_dir>/support-triage-impact-<date>.md`.

## Data it reads

- `support.tickets` — the clustered backlog, weights, per-cluster metadata
- `incidents.postmortems` + `incidents.oncall-rota` — incidents a cluster traces back to (e.g., in the mock data, TICK-MOB-01 ↔ INC-252)
- `initiatives` — initiatives that would close a cluster (e.g., in the mock data, TICK-CHK-01 ↔ Unified Checkout)
- `quality.quality-signals` — escaped-defect corroboration
- `metrics.dora` — CFR context for regression-driven clusters
- `code.activity` — code hot spots: 90-day churn and defect-fix commits per module, owning team (for `--code-health`)
- `support.trends` — weekly tickets and CSAT per product, and which repos reach which product (for `impact`)
- `release.checklists` — releases and their dates (for `impact`)
- `code.pull-requests` — the PRs each release shipped, so the repos and products it touched, and which were reverted (for `impact`)
- `incidents.escalations` — escalations per product, before and after each release (for `impact`)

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
Parse `$ARGUMENTS`. `impact` → run phase 5 only. A squad name → clusters owned by
that squad. `all` / none → whole backlog.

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

### 3a — Code health vs customer pain (`--code-health`)
The question: does the code that hurts the team (hot spots) line up with the code
that hurts customers (support pain)? If yes, paying down those modules is also a
support fix; if no, the two cases have to be made separately. The test is fixed
**before** `code.activity` is read, and is the one in `scripts/code-pain-match.py`:

| Term | Definition |
|---|---|
| hot spot | a module with 40+ commits and 5+ defect-fix commits in 90 days |
| pain | a module whose mapped clusters hold 20+ tickets |
| match | a module that is both |
| overlap | matches ÷ modules that are hot or in pain |
| verdict | overlap 60%+ "shapes match", 30–59% "partial match", under 30% "shapes differ" |

1. **Write the test into the report first**, as the section's opening table, before
   any result.
2. **Build the map.** From each cluster's title and suspected cause, name the module
   (`<repo>/<path>` as the code source writes it) where the cause lives. One line per
   pair, with the phrase that justifies it. A cluster with no clear code home (cosmetic
   odds and ends, the long tail) stays unmapped and is listed, not forced.
3. **Run** `python scripts/code-pain-match.py --map <module>=<cluster>,... --json`.
   Put the exact `--map` string in the report: the Figures Checks repeat it.
4. **State the result either way:** the verdict and overlap, the matches (paydown
   that is also a support fix), hot spots without pain (team cost only: make that
   case on flow and quality grounds), pain without a hot spot (the cause is not
   churn — say what it is, for example a known defect nobody scheduled).
5. If `code.activity` or `support.tickets` is none, write "no data for <key> — the
   match can't be run" and skip the section. Never infer hot spots from tickets.

### 4 — Write the report
Fill `templates/support-triage.md` under the `templates/_header.md` block. Save to
`<output_dir>/support-triage-<date>.md`. End with the single fix to start this
sprint and the one strategic initiative the backlog most justifies.

### 5 — Customer impact (`impact`)
The question: when something shipped, did the product's support load or
satisfaction move? It is a correlation check. It can point at a release worth
investigating; it cannot show the release caused the move. The test is fixed
**before** the data is read, and is the one in `scripts/release-impact.py`:

| Term | Definition |
|---|---|
| event | a release live on or before today: from `release.checklists`, plus every release a released PR names |
| products | the products whose repos the release's PRs touched (by team when it has no PRs) |
| before | up to 3 weeks before the release week (2 needed) |
| after | the release week and up to 2 weeks after (1 needed) |
| worse | tickets per week up 25%+, or CSAT down 5+ points |
| better | tickets per week down 25%+, or CSAT up 5+ points |
| caveats | already rising (before-weeks rose every week, or 20%+ first to last) · short after-window (under 2 weeks) · overlaps another release on the product · a PR it shipped was reverted later |

1. **Write the test into the report first**, as the section's opening table.
2. **Run** `python scripts/release-impact.py --json`. Take every number, signal and
   caveat from it; never count by hand, and never move a threshold after seeing
   the result.
3. **Pairings table**, one row per release × product, each labelled
   **correlation, not cause**.
4. **Read each worse or better pairing** in words: what moved, by how much, and
   the caveats as plain alternatives ("payments tickets were already rising for
   three weeks; two other Ledger releases sit inside the same windows"). Then
   **what would confirm it**: name the specific check (tickets that mention the
   version or the changed feature, error or crash rate by version, the move
   reversing once the revert ships). A reverted PR is a lead, not proof.
5. **No clear move** rows are findings too: say the release left no mark the test
   can see, which is not the same as no effect.
6. If `support.trends` is none, write "no data for support.trends — the impact
   loop can't be run" and stop. With `code.pull-requests` none, releases come from
   `release.checklists` alone and products are matched by team: say so.
7. Save to `<output_dir>/support-triage-impact-<date>.md`, end with the Figures
   table, and run `python scripts/claims-check.py <report>` and
   `python scripts/drift-check.py <report>`. End with the one pairing most worth
   investigating and who should check it.

## House rules

- Rank by impact per effort, but always show raw impact too — the biggest hurt and the best ROI are often different clusters.
- Do not propose work that an initiative already covers as if it were new. Attribute it.
- A rising P3 that hits daily-active users can outrank a declining P1 that is already mitigated. Trend matters.
- Name a suspected root cause for every top cluster, or say "needs investigation" — a cluster with no cause is not yet actionable.
- The match test comes before the data. Never move a threshold after seeing the result; a "shapes differ" verdict is a finding too.
- A release and a support move side by side is a correlation, never a cause. Every pairing says so, and every worse or better one says what would confirm it.
