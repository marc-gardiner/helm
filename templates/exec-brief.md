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
