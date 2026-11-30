# 1:1 — peer mode — pm-lee — 2026-09-03

Config: example · As of: 2026-09-01 · Tier: private
Sources: `people.one-on-ones`, `commitments.todo`

## Summary
- **Main finding:** The go/no-go criteria for 2026-09-15 are the one thing to settle; the dashboard-latency cluster needs a rank from Product.
- **Headline numbers:** 3 open topics, 2 follow-ups, 3 TODO items naming pm-lee (`people.one-on-ones`, `commitments.todo`).
- **Decisions asked for:** pm-lee and Marc — agree the go/no-go criteria before the 2026-09-15 call.
- **Open questions:** none.

## Shared topics
- Unified Checkout go/no-go criteria for the 2026-09-15 call — agree: the criteria, in writing (source: one-on-ones/pm-lee.md:6)
- The dashboard-latency support cluster is rising and unranked — agree: where it ranks against the funnel work (source: one-on-ones/pm-lee.md:7)
- Who books which meetings: Product owns the sprint review invite, Engineering owns planning — agree: who changes the sprint review format (source: one-on-ones/pm-lee.md:8)
- Agree the go/no-go criteria before the 09-15 call (source: todo.md:11)
- Ask for the dashboard-latency cluster to be ranked (source: todo.md:16)
- Bring the FY27 demand-vs-capacity numbers (source: todo.md:20)

## Asks both ways

| Who owes | What | By | Source |
|---|---|---|---|
| pm-lee | The pricing-revamp one-pager | 2026-09-11 | one-on-ones/pm-lee.md:12 |
| marc | The FY27 demand-vs-capacity numbers | 2026-09-07 | one-on-ones/pm-lee.md:13 |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| agenda.pm-lee.open-topics | Open topics for pm-lee | 3 | `people.one-on-ones` | `python scripts/agenda-items.py --person pm-lee --fact agenda.pm-lee.open-topics` |
| agenda.pm-lee.follow-ups | Follow-ups with pm-lee | 2 | `people.one-on-ones` | `python scripts/agenda-items.py --person pm-lee --fact agenda.pm-lee.follow-ups` |
| agenda.pm-lee.todo-items | Open TODO items naming pm-lee | 3 | `commitments.todo` | `python scripts/agenda-items.py --person pm-lee --fact agenda.pm-lee.todo-items` |
