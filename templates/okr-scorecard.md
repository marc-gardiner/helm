# OKR scorecard — {quarter} — as of {date}

> Open with the block from `templates/_header.md` (Config, As of, Tier, Sources, Summary).
> Scores, gaps and source lines come from `scripts/okr-scorecard.py`. Delete this note.

## Scorecard

| KR | Statement | Baseline → Current → Target | % to target | Owner conf. | Metric says | Status | Source |
|---|---|---|---|---|---|---|---|
| {O1-KR1} | {statement} | {b} → {c} → {t} | {n}% or holding / breached (gap) | {0–10} | {on-track / at-risk / behind, from the data} | {agreed status} | {file:line} |

> "% to target" for a lower-is-better KR is progress toward the ceiling, not raw value.
> "Metric says" is Helm's read of the trend. "Status" is the owner's. Disagreement is the point.
> "Source" is the line the numbers come from: the KR's own `source`, or the line of its current value.

## At-risk key results

### {KR id} — {one line}
- **Blocking cause:** {traced to a squad / dependency / decision — not just "it's red"}
- **What would move it:** {the specific unblock}
- **Decision needed:** {yes/no — what, by when}

## Confidence vs reality

{Where owner confidence and the underlying metric disagree. For each: the stated
confidence, what the data supports, and the gap. This is the section that stops a
quarter ending in a surprise.}

## Narrative (for the board / QBR)

**{O1}** — {3–4 sentences: where it stands, why, what happens next.}

**{O2}** — {…}

**{O3}** — {…}

## OKR-retro prep

> Retro mode, or a review within 30 days of the quarter end. Prepares the conversation;
> it does not grade the owners. Delete this note.

| Objective | Result so far | Cause | Keep / change / drop | Carry-forward KR candidate (baseline from this scorecard) |
|---|---|---|---|---|
| {O1} | hit / partly / missed | {the traced cause} | {what to do with it next quarter} | {KR, baseline → target} |

**Questions the retro must answer**
1. {Where data and owner confidence disagree — first}
2. {…}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| okr.{KR id}.score | {KR id} % to target, or holding / breached | {value} | `okrs` | `python scripts/okr-scorecard.py --fact okr.{KR id}.score` |
