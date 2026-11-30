# Capacity plan — {planning horizon} — {date}

Config: {config}

## Capacity (engineer-sprints available)

| Squad | Engineers | Gross | On-call | BAU/support | Meetings | Leave | Ramp | **Net feature** | Debt allocation |
|---|---|---|---|---|---|---|---|---|---|
| {squad} | {n} | {g} | {–} | {–} | {–} | {–} | {–} | **{net}** | {actual}% vs {target}% |
| **Total** | | | | | | | | **{sum}** | |

Debt-adjusted feature capacity (net − 20% reserved): **{n} sprints**.

## Demand (from roadmap candidates)

| Initiative | Priority | Size (sprints) | Split by squad | Kind | Depends on | Business value |
|---|---|---|---|---|---|---|
| {name} | must / should / nice | {n} | {squad n, squad n — or "even split, assumed"} | feature / debt paydown | {deps} | {one line} |

Total demand: **{n} sprints** ({must} must-do + {should} should-do + {nice} nice-to-have) = **{n} feature** + **{n} debt paydown** (funded from the debt reservation, counted once).

## Reconciliation

**Feature demand {n} vs debt-adjusted capacity {n} → over/under by {n}. Debt paydown {n} vs reservation {n} → over/under by {n}.**

| Squad | Net | Debt-adjusted (features) | Feature share | Debt share reserved | Paydown | Demand vs net |
|---|---|---|---|---|---|---|
| {squad} | {n} | {n} | {n} | {n} | {n} | {±n} |

{What fits, what doesn't, at each priority tier. Which squad is the binding constraint, and whether a department total that fits hides it.}

## Options

| Option | Effect | Cost |
|---|---|---|
| Cut {initiative} | frees {n} sprints | {business cost} |
| Defer debt to {x}% | frees {n} sprints | {compounding risk} |
| Hire {n} | adds {n} sprints from {when}, net of ramp | {budget, lead time} |
| Move {initiative} to Q2 | {…} | {…} |

## Recommendation

{The specific plan: what's committed, what's cut or deferred, what the headcount ask is, and the one decision needed from Product / the VP.}

---

<!-- Mode: hours. Open with templates/_header.md (Config, As of, Tier, Sources, Summary)
     instead of the plan-mode title above; the sections below follow it. Every number
     comes from `python scripts/capacity-hours.py` and is in the Figures table. Team-level
     only: no hours next to a person. -->

# Capacity in hours — {window label} {start} to {end}

## Window and assumptions

| Window | Weekdays | Hours per engineer | Hours per day | On-call per weekday | Per escalation | Lookback |
|---|---|---|---|---|---|---|
| {start} to {end} ({label}) | {n} | {n} | {n} | primary {n}, secondary {n} | {n} h | {n} days |

{Each "no data for <key>" note from the script, one per line, or "All sources present."}

## Scenario {id}: {label}

Moves (one per line, no hours on these lines):
- {move person <id> → <team>, or move duty <id> → <team> — or "none (as booked)"}

| Team | Gross | Leave | On-call | Escalations | Dedicated | Committed | **Headroom** | FTE gap |
|---|---|---|---|---|---|---|---|---|
| {team} | {h} | {h} | {h} | {h} | {h} | {h} | **{h}** | {n} |

Uncovered on-call: {h} hours ({which week, or "none"}).

{Repeat per scenario.}

## Compare

| Team | {scenario A} headroom | {scenario B} headroom | Change |
|---|---|---|---|
| {team} | {h} | {h} | {±h} |

{Which team is short as booked and why (the draw that drives it); what the move fixes; what it costs the team that gives.}

## Escalation load (last {lookback} days)

| Team | Escalations | P1 | Hours (at {n} h each) |
|---|---|---|---|
| {team} | {n} | {n} | {h} |

## Recommendation

{The scenario to take, or "neither fits — {h} more hours needed"; the decision asked for, who makes it, by when.}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| capacity.hours.{scenario}.{team}.headroom | {team} headroom, {scenario} | {h} | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.{scenario}.{team}.headroom` |
