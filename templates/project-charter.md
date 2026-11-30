# Project charter — {initiative name} — {YYYY-MM-DD}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: {internal}
Sources: {`initiatives`, `org`, `okrs`, `principles`, `decisions`, `risks.register`, ...}

## Summary
- **Main finding:** {is the plan chartered well enough to run: owners, exit tests, the biggest risk}
- **Headline numbers:** {figure — value (`source.key`); each one in the Figures table}
- **Decisions asked for:** {decision, who decides, by when — or "none"}
- **Open questions:** {question, who can answer — or "none"}

## Purpose and success measure

{Why this work exists, in two sentences. The key result it moves and the number
that says it worked.}

## Scope

- **In:** {what this project delivers}
- **Out:** {what it explicitly does not, and where that work lives instead}

## Teams and RACI

| Work | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| {workstream or milestone} | {team} | {role — one per row} | {teams / roles} | {teams / roles} |

> Roles and teams, never personal names: the charter is written to be shared with
> the leads. One Accountable per row.

## Milestones

| Milestone | Owner | Date | Exit test |
|---|---|---|---|
| {id} | {role, never empty} | {date} | {the check that says it's done} |

> Every milestone has an owner. A cross-team milestone (e.g. a cutover) is owned
> by the initiative's accountable role, not by "all". An owner is one role named in `org`
> (e.g. "Director of Engineering", "Platform lead"), never a bare team ("Platform"); `python scripts/charter-check.py`
> fails on anything else, including a GAP or TBD.

## Dependencies

| From | Needs | From whom | By | Status |
|---|---|---|---|---|
| {milestone} | {what} | {team} | {date} | {on track / blocked} |

## Risks — people / process / technology

> From `risk-scan`'s reasoning (leads version: no names). Each risk: why now,
> L, I, exposure, leading indicator, act-by date.

| Kind | Risk | L | I | Exposure | Leading indicator | Act by |
|---|---|---|---|---|---|---|
| {people / process / technology} | {what happens} | {1–5} | {1–5} | {L×I} | {signal and where it lives} | {date} |

## Principles check

| Principle | Stance | Why |
|---|---|---|
| {P-id} | {upholds / breaks / n/a} | {one line} |

- **Breaks:** {P-ids and what each principle asks for in that case, or "none"}
- **T1 — key result moved:** {which key result, by how much, how we'll know within one quarter}
- **T2 — stop or defer:** {what we stop doing, or defer, to make room}

## Status

> Filled in at each update: date, overall (on track / at risk / off track), milestones
> moved since the last update, risks changed, decisions needed.

| Date | Overall | Milestones moved | Risks changed | Decisions needed |
|---|---|---|---|---|
| {YYYY-MM-DD} | {status} | {…} | {…} | {…} |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| {charter.fact} | {what it counts} | {value} | `{source.key}` | `python scripts/charter-check.py --initiative {id} --fact {id}` |
