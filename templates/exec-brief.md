# Exec brief — {period} — audience: {VP | CTO | Board}

Config: {config}

> Fill every `{…}`. Delete the mode you are not using. Nothing above the appendix
> uses engineering jargon — no service names, no "deploy", no "PR". Say the
> business effect.

---

## VP / CTO mode

### Headline
{Three sentences. One on delivery (what shipped / is on track), one on the top
risk, one on the single decision or help you need. Name the next governance date.}

### Initiatives

| Initiative | Status | Business consequence | Need from you |
|---|---|---|---|
| {name} | On track / At risk / Blocked | {what it means for customers / revenue / the plan} | {decision, or "none"} |

### Reliability
{Incidents this period in customer terms: how many customers, how long, what has
changed so it does not recur. One or two lines.}

### Decisions needed
- {Decision} — {options}, {your recommendation}, {deadline}.
- {Include any vendor renewal whose notice window closes this period.}

### Appendix — metrics (for the technically curious)
{DORA table, OKR deltas, spend line. This is the only place raw numbers and
engineering terms belong.}

---

## Board mode

Quarterly altitude. Lead with outcomes and money, not activity.

### 1. OKR scorecard
{Pull from `okr-review`. One row per key result: statement, baseline → current →
target, on-track / at-risk / behind. Two sentences under the table on the one that
matters most.}

### 2. Cost vs growth
{Pull from `finops-review`. The tension in one paragraph: total spend vs budget,
and the unit-economics trend that explains it. Pre-empt "why is the bill up".}

### 3. Strategic risks

| Risk | Impact if unmanaged | Mitigation in flight | Ask of the board |
|---|---|---|---|
| {risk} | {business impact} | {what you are already doing} | {decision / air cover / none} |

### 4. Delivery (compressed)
{Two lines. Headline initiative status and one predictability metric. No detail.}

---

## Manager mode

Thirty days, for Marc's own manager. Open with the full `templates/_header.md` block
(Config, As of, Tier, Sources, Summary). Sources are non-private only, so Tier is
internal and the brief passes `python scripts/share-check.py <report> --share manager`.
Teams and roles only — no names. Every number is in the Figures table with its Check.

### Top themes
- {Theme — the cause in one line, the figure that shows it. Ask, or "no action needed".}

### Quick wins
- {Small, visible, doable this month — what it fixes, who does it. Ask, or "no action needed".}

### Risks

| Risk | Why it matters to you | What is being done | Ask |
|---|---|---|---|
| {risk} | {business effect} | {in flight} | {decision / air cover / no action needed} |

### Capacity
{Escalation share of the last sprint's done work, department and per team: how much
planned work the escalations displaced. One or two lines.}

### Stressors
- {Where load lands on people, at team level only: stuck work, uncovered on-call weeks, thin pools.}

### Decks
A branded deck is made from this Markdown in the company workspace with its brand skill;
Helm does not make it.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| mgr.escalations | escalations opened in the window | {n} | `incidents.escalations` | `python scripts/manager-insights.py --fact mgr.escalations` |
