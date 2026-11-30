---
name: flow-audit
argument-hint: "[squad|all] [sprint-range] [--baseline]"
description: >
  Audit delivery flow across the engineering squads: DORA metrics with trend arrows, WIP and
  cycle-time health, a cross-team dependency and critical-path map for active initiatives, and a
  ranked shortlist of interventions with named owners and their tradeoffs. From real tickets it
  adds a dated metrics baseline (saved so the next run shows the change), stuck tickets, commit vs
  done per team per sprint, the escalation share of sprint capacity, what each board orders
  work by, and per-team merge-to-release time and revert rate from pull requests. Workload
  signals are team-level only. Reads its configured sources directly; ticket
  figures come from `scripts/flow-stats.py`. Activate on "flow audit", "/flow-audit", "sprint
  bottleneck audit", "where are we slow", "DORA review", "dependency map", "what's blocking
  delivery", "metrics baseline", "what changed since the baseline", "stuck tickets", "commit vs
  done", "how much of the sprint goes to escalations", "merge-to-release time", "revert rate".
  Produces a report in the configured
  output_dir; it does not change any board, ticket, or config.
---

# flow-audit

A read of how work is actually moving through the department, and the two or three
changes that would move it faster. Output is a Markdown report saved to
`<output_dir>/flow-audit-<date>.md` — tables and a dependency diagram, not prose —
plus the metrics baseline `<output_dir>/flow-baseline-<date>.json`.

## Does / does not

**Does:** read the metrics, ticket, board and initiative sources, compute trends,
draw the dependency map, save a dated baseline and compare with the last one, rank
interventions.

**Does not:** touch Trello / Jira / any real system, change WIP limits or board
order, or reassign work. It recommends; Marc and the leads act. It never reports
workload per person.

## Definition of done

- [ ] Report opens with `templates/_header.md` (Config, As of, Tier, Sources) and the Summary block.
- [ ] DORA table per squad with a trend arrow (▲▼▬) for each metric vs the 4-sprint baseline, regressions flagged.
- [ ] Flow-health table: WIP vs limit, cycle time, say/do ratio, context-switch index — per squad, current sprint.
- [ ] A Mermaid dependency graph for each active initiative, with the critical path and the slipping node marked.
- [ ] **Metrics baseline** saved to `<output_dir>/flow-baseline-<date>.json` (PR lead time, deploys, CFR, MTTR, escalation time to resolve, commit/done, escalation share, stuck tickets, merge-to-release days, revert rate — per team), and a **change table** against the latest earlier baseline, or "no earlier baseline". With `code.pull-requests` none, merge-to-release and revert rate say "no data for code.pull-requests".
- [ ] **Merge to release and reverts**: per team, merged PRs, released, awaiting release, median merge-to-release days, revert rate; and every revert merged but not yet released, with the days it has waited. Team-level only: PR numbers, never authors.
- [ ] **Stuck tickets**: each ticket over 10 days in its current in-progress status, and each ticket whose assignee sits outside the ticket's team (the teams, not the person).
- [ ] **Commit vs done** per team per sprint in story points, with the **escalation share** of done points.
- [ ] **Board order**: what each board orders its backlog by, flagged when it is not rank or priority.
- [ ] Top 3 interventions, each with: squad, named owner, expected effect, and the tradeoff / what it costs.
- [ ] No per-person workload figure anywhere (report, baseline file, script output).
- [ ] Every ticket figure is in the Figures table with a `python scripts/flow-stats.py --fact ...` Check; `claims-check.py` and `drift-check.py` pass.
- [ ] Report written to `<output_dir>/flow-audit-<date>.md`.

## Data it reads

- `metrics.dora` — per squad per sprint
- `metrics.flow` — WIP, cycle time, say/do, context-switch
- `metrics.standards` — coverage / review / governance (context for CFR moves)
- `initiatives` — milestones, dependency chain, critical path
- `org` — squad list, leads, headcount, sprint dates
- `work.tickets` — tickets with status, team, sprints, points, time in status
- `work.boards` — board order, columns and WIP limits (configuration, read only)
- `code.pull-requests` — merge, release and revert per PR, for merge-to-release time and revert rate per team (never per author)
- `incidents.escalations` — which tickets are escalation work; escalation time to resolve
- `career.engineers` — each assignee's team, only to spot work outside the team

`career.engineers` is private-tier, so the full report is **private**. For a version
the leads can see (`--share leads`), run the script with `--no-private`: the
outside-team check is skipped (say "not checked: needs a private source"), and the
report is internal.

## Workload is team-level only

Ticket and activity data measure load, not performance, so this skill never groups
a figure by person: no points, tickets, hours or counts per assignee, in the report
or anywhere else. "Assignee outside the team" names the ticket and the two teams,
never the person. Owners of interventions are named (that is accountability, not
workload) but carry no figure.

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. Default: all squads, all four sprints of history. A single
squad name narrows every section to that squad. A sprint range (e.g., `S17-S18` in the mock data's numbering)
narrows the trend window. `--baseline` runs only phases 4–8a (the ticket script, the baseline and its change table).
Follow the resolution rule in `CLAUDE.md`; a key that is `none` gets "no data for
<key>" and its section is skipped.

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

### 4 — Run the ticket script
`python scripts/flow-stats.py --write-baseline` prints every table below, saves
`<output_dir>/flow-baseline-<today>.json`, and compares with the latest earlier
baseline in `<output_dir>` (a file dated before today). `--facts` lists every fact
id. Phases 5–8a read from this output only; never count tickets or PRs by hand.

### 5 — Commit vs done and escalation share
Per team per sprint: committed points, done points, done %, escalation points done,
escalation share. Name the team whose sprint is most eaten by escalations, and the
team with the widest commit/done gap. Read it with `metrics.flow` say/do: two views
of the same overcommitment.

### 6 — Stuck tickets and work outside the team
Each stuck ticket: key, team, status, days in it. Each ticket worked from outside
its team: key, ticket team, the assignee's team. One line on what links them (a
blocked dependency, a review queue, a borrowed engineer).

### 7 — Baseline and change
The baseline metrics per team as a table. If an earlier baseline exists, a change
table: metric, before (date), now, change, better / worse. Only metrics that moved;
say how many held. With no earlier baseline, write "First baseline: no earlier one
to compare with" — the next run will compare against this one. If the script
passed over an earlier baseline it couldn't read (a `Note:` line), say so and name
the file. Name the metrics
that have no source (with `code.pull-requests` none: "no data for code.pull-requests"
for merge-to-release and revert rate).

### 8 — Board order
Each board's backlog order, columns and WIP limits. A board ordered by creation date
(or anything but rank or priority) is a finding: the next item taken is the oldest,
not the most valuable. Compare the board WIP limits with `metrics.flow`'s.

### 8a — Merge to release and reverts
From the script's pull-request table: per team, merged PRs, released, awaiting
release, median days from merge to release, and revert rate (reverted changes ÷
changes, where a change is a merged PR that is not itself a revert). Name the
slowest team from merge to release and read it with its `metrics.dora` lead time
and deploy frequency: a long wait after merge is batching, not slow coding. Read
the revert rate next to CFR. Then list every revert merged but not released, with
the days it has waited and the release it waits for: until it ships, the change it
reverts may still be live, which is a customer problem, not a flow statistic. PRs
by number only; never group a figure by author.

### 9 — Ranked interventions
The top 3 changes, ranked by (delivery impact × how soon it lands) ÷ cost. Each:

| # | Intervention | Squad | Owner | Expected effect | Tradeoff |
|---|---|---|---|---|---|

Be concrete: not "improve Platform throughput" but (an example from the mock data)
"pull one Platform engineer off BAU onto auth-service-v2 until GA — protects the
launch date, costs a sprint of platform-tooling backlog."

### 10 — Write the report
Open with `templates/_header.md` (Tier: the strictest of the keys read — private
when `career.engineers` was read, else internal), Sources, then the Summary. End with a 3-line close: the single
biggest flow problem, the initiative most at risk, and the one intervention to do
this week; then the Figures table. Run `python scripts/claims-check.py <report>` and
`python scripts/drift-check.py <report>` and fix anything they flag. Save to
`<output_dir>/flow-audit-<date>.md`.

## House rules

- A trend needs 3+ sprints. Two points is noise — say so.
- Tie every red metric to a cause in the data, not a guess.
- Name a person as owner, never "the squad".
- Team-level workload only: no figure per person, ever.
- Every ticket figure comes from `scripts/flow-stats.py`; none is computed in the text.
