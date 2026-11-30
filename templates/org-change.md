# Org change proposal — {change name} — {date}

Config: {config}

- **Change in one line:** {what moves, from where, to where}
- **Teams affected:** {squads / leads / people}
- **Decision needed by:** {date — tie to FY27 planning, a launch, or a renewal}
- **Reversibility:** one-way | two-way door

## Why now

{The structural problem this fixes, in the facts a reader who wasn't in the room
needs. Link the initiative, the critical path, the bus-factor finding, or the
capacity constraint that makes it urgent. One paragraph.}

## Current shape

| Squad | Type | Headcount | Lead span | Cognitive load | Key friction |
|---|---|---|---|---|---|
| {squad} | {stream / platform / enabling} | {n} | {n} | {high/med/low} | {one line} |

{The Conway / misplacement / seam finding this change targets.}

## Options

### Option A — {name}
- **What changes:** {teams, people, ownership, reporting}
- **Fixes:** {which friction / risk / constraint goes away}
- **Costs:** {disruption, ramp, $ delta from monthly_people_cost, coordination}
- **Risks:** {what could go wrong; what it makes harder}
- **Disruption:** low | medium | high

### Option B — {name}
- **What changes:** {…}
- **Fixes:** {…}
- **Costs:** {…}
- **Risks:** {…}
- **Disruption:** low | medium | high

## Move effect

{For each option that moves a unit: the numbers from
`python scripts/org-move.py --unit <unit> --to <team> [--people <ids>]`. Copy them;
don't compute. Ownership comes from the world-model snapshot.}

| Team | Measure | Before | After (option A) | After (option B) |
|---|---|---|---|---|
| {team} | {waits on / dependencies / serves / high-friction in / co-change out / engineers / net sprints / cost} | {n} | {n} | {n} |

- **Autonomy:** {who stops waiting, who starts}
- **Capacity:** {where serving load lands, against which team's net sprints}
- **Knowledge:** {primary / secondary holders in the receiving team after the move}

## Recommendation

{The chosen shape, in two or three sentences. Sequencing — what happens now vs at
FY27 planning vs later. Who owns the transition and the first checkpoint.}

## Transition plan

| Step | Owner | By when | Done when |
|---|---|---|---|
| {…} | {…} | {date} | {observable condition} |

## The decision being asked for

{Name it plainly: the one approval needed from the VP / CTO, and what happens to
each named initiative and person if it's a yes vs a no.}
