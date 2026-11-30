# Risk scan — {scope} — {date}

Config: {config} · As of: {YYYY-MM-DD} · Tier: {tier}
Sources: {`key`, ...}

## Summary
- **Main finding:** {the highest-exposure risk and why it is live now}
- **Headline numbers:** {figure — value (`source.key`); each one in the Figures table}
- **Decisions asked for:** {decision, who decides, by when}
- **Open questions:** {question, who can answer — or "none"}

Scope: {initiative name | department}.

> **Leads version** (`--share leads`): no private sources in `Sources`, and no
> personal names anywhere — owners are roles ("Platform lead"), key people are
> "one engineer". It must pass `python scripts/share-check.py <report> --share leads`.

## Risk register

| ID | Risk | Category | L | I | Exposure | Status | Early-warning signal | Act by |
|---|---|---|---|---|---|---|---|---|
| {R-id} | {one line — what happens} | schedule / dependency / capacity / quality / key-person / external / financial | {1–5} | {1–5} | {L×I} | new / open / mitigating / accepted / closed | {the metric or event that says this is becoming real} | {date past which mitigation is too late} |

> Sort by exposure, descending. Mark rows not already in `risks.register` as **new**.

## Top risks — detail

### {R-id} — {title}  ·  exposure {n}
- **Why it's a risk now:** {the specific chain — what's true today that makes this live}
- **What it hits:** {initiative, launch date, OKR, customers, budget}
- **Leading indicator:** {what to watch, and where the number lives}
- **Mitigation:** {specific action}, owner {name — a role in the leads version}, by {date}
- **If unmitigated:** {the outcome, in business terms}

## Changes since last scan

- {Risks that got worse / better / newly closed, vs `risks.register`}

## This week

{The 1–3 risks whose act-by date is closest, and the single decision each needs.}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| {risk.fact} | {what it counts} | {value} | `{source.key}` | `python scripts/risk-signals.py --fact {id}` |
