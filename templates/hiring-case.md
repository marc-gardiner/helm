# Requisition business case — {req-id} {title} ({squad}, {level})

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: {tier}
Sources: {`hiring.pipeline`, `planning.capacity`, `people.leave`, `incidents.oncall-rota`, `incidents.escalations`, `career.engineers`, `org`}

> `hiring-kit case <req-id>`. Every bullet in the three case sections ends with the
> fact id(s) it rests on, in square brackets, and each id is a row of the Figures
> table with its `python scripts/capacity-hours.py --fact <id>` Check. No figure, no
> claim. Team-level only. Delete this note.

## Summary
- **Main finding:** {one sentence: the team is short, the hire closes it}
- **Headline numbers:** {figure — value (`source.key`)}
- **Decisions asked for:** {approve {req-id}: who, by when}
- **Open questions:** {or "none"}

## The req

| Req | Title | Squad | Level | Opened | Priority |
|---|---|---|---|---|---|
| {id} | {title} | {squad} | {level} | {date} | {priority} |

## Why this role

- {The team's headroom over the window as booked, and the FTE gap. [capacity.hours.{scenario}.{team}.headroom] [capacity.hours.{scenario}.{team}.fte-gap]}
- {Its standing capacity and escalation load. [capacity.sprints.{team}.net] [capacity.escalations.{team}.count-90d]}

## What it fixes

- {Headroom with one more engineer on the team. [capacity.hours.{scenario-with-one-more}.{team}.headroom]}
- {The stopgap it ends and what that costs the lending team. [...]}

## Cost of not hiring

- {The shortfall that repeats every window like this one. [...]}
- {Uncovered on-call, escalation hours that keep landing. [...]}

## Ask

{Approve {req-id}; who approves; by when. The single most urgent hiring action.}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| {capacity.…} | {what it counts} | {value} | `{source.key}` | `python scripts/capacity-hours.py --fact {capacity.…}` |
