---
name: flow-audit
argument-hint: "[squad|all] [sprint-range]"
description: >
  Audit delivery flow across the engineering squads: DORA metrics with trend arrows, WIP and
  cycle-time health, a cross-team dependency and critical-path map for active initiatives, and a
  ranked shortlist of interventions with named owners and their tradeoffs. Reads its configured
  sources directly. Activate on "flow audit", "/flow-audit", "sprint bottleneck audit", "where are
  we slow", "DORA review", "dependency map", "what's blocking delivery". Produces a report in
  the configured output_dir; it does not change any board, ticket, or config.
---

# flow-audit

A read of how work is actually moving through the department, and the two or three
changes that would move it faster. Output is a Markdown report saved to
`<output_dir>/flow-audit-<date>.md` — tables and a dependency diagram, not prose.

## Does / does not

**Does:** read the metrics and initiative sources, compute trends, draw the
dependency map, rank interventions.

**Does not:** touch Trello / Jira / any real system, change WIP limits, or reassign
work. It recommends; Marc and the leads act.

## Definition of done

- [ ] DORA table per squad with a trend arrow (▲▼▬) for each metric vs the 4-sprint baseline, regressions flagged.
- [ ] Flow-health table: WIP vs limit, cycle time, say/do ratio, context-switch index — per squad, current sprint.
- [ ] A Mermaid dependency graph for each active initiative, with the critical path and the slipping node marked.
- [ ] Top 3 interventions, each with: squad, named owner, expected effect, and the tradeoff / what it costs.
- [ ] Report written to `<output_dir>/flow-audit-<date>.md`.

## Data it reads

- `metrics.dora` — per squad per sprint
- `metrics.flow` — WIP, cycle time, say/do, context-switch
- `metrics.standards` — coverage / review / governance (context for CFR moves)
- `initiatives` — milestones, dependency chain, critical path
- `org` — squad list, leads, headcount

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. Default: all squads, all four sprints of history. A single
squad name narrows every section to that squad. A sprint range (e.g., `S17-S18` in the mock data's numbering)
narrows the trend window.

### 1 — DORA read
One row per squad, current-sprint value for each metric, plus a trend arrow vs the
first sprint in the window (or 4-sprint mean). Flag: any metric moving the wrong way for 3+ sprints,
any CFR above 15%, any lead time above 48h, any MTTR outlier. For every flagged
CFR move, check `metrics.standards` for the coverage / review / governance story
behind it and say so in one line.

### 2 — Flow health
Per squad, current sprint: WIP avg vs limit (flag if over), cycle-time trend,
say/do ratio (`completed / planned`), context-switch index (flag if > 3). Call out
the squad furthest from healthy and name the single worst signal.

### 3 — Dependency & critical-path map
For each active initiative: a Mermaid `graph LR` of the milestone chain. Mark the
critical path, the current status of each node, and the node that is slipping.
Below the diagram, a short table: milestone, squad, original vs current due,
percent complete, blocker. State the cascade risk in one sentence — if node X
slips again, what misses.

### 4 — Ranked interventions
The top 3 changes, ranked by (delivery impact × how soon it lands) ÷ cost. Each:

| # | Intervention | Squad | Owner | Expected effect | Tradeoff |
|---|---|---|---|---|---|

Be concrete: not "improve Platform throughput" but (an example from the mock data)
"pull one Platform engineer off BAU onto auth-service-v2 until GA — protects the
launch date, costs ~1 sprint of platform-tooling backlog."

### 5 — Write the report
Put the `Config:` line under the title, then the report. Save to `<output_dir>/flow-audit-<date>.md`. End with a 3-line summary: the single
biggest flow problem, the initiative most at risk, and the one intervention to do
this week.

## House rules

- A trend needs 3+ sprints. Two points is noise — say so.
- Tie every red metric to a cause in the data, not a guess.
- Name a person as owner, never "the squad".
