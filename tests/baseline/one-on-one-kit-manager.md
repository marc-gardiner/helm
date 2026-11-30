# 1:1 — manager mode — vp-morgan — 2026-09-02

Config: example · As of: 2026-09-01 · Tier: private
Sources: `people.one-on-ones`, `commitments.todo`

## Summary
- **Main finding:** Three decisions need vp-morgan this week or next; the Datawatch seat count is the first to expire (notice deadline 2026-09-11).
- **Headline numbers:** 5 open topics, 2 follow-ups, 1 TODO item for vp-morgan (`people.one-on-ones`, `commitments.todo`).
- **Decisions asked for:** vp-morgan — Datawatch 250 -> 120 seats, by 2026-09-11; launch hold vs fallback, by the 2026-09-15 go/no-go; a pen test budget line in FY27.
- **Open questions:** none.

## Decisions to ask for
- Approve cutting Datawatch from 250 to 120 seats — by 2026-09-11 — my recommendation: approve; the one-pager follows by 2026-09-04 (source: one-on-ones/vp-morgan.md:6)
- Hold the Unified Checkout launch at 2026-09-22 or move to 2026-10-06 — by the 2026-09-15 go/no-go — my recommendation: hold, with the 2026-09-11 auth-service-v2 trigger (source: one-on-ones/vp-morgan.md:7)
- A pen test budget line in FY27 — with the budget — my recommendation: yes, it is overdue and unbudgeted (source: one-on-ones/vp-morgan.md:8)

## Open topics
- FY27 headcount ask: the shape of the case, Ledger QA backfill plus Platform capacity (source: one-on-ones/vp-morgan.md:9)
- Day-60 check: the delivery-risk review (G60-3) has not started (source: one-on-ones/vp-morgan.md:10)
- Draft the FY27 headcount ask, due 2026-09-30 on the TODO list (source: todo.md:12)

## Follow-ups

| I owe | By | Source |
|---|---|---|
| The one-page Datawatch right-sizing recommendation | 2026-09-04 | one-on-ones/vp-morgan.md:14 |

| They owe | By | Source |
|---|---|---|
| The Q4 QBR outline, so the engineering section can slot in | 2026-09-18 | one-on-ones/vp-morgan.md:15 |

The one that matters most this week: the Datawatch decision, because silence auto-renews it.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| agenda.vp-morgan.open-topics | Open topics for vp-morgan | 5 | `people.one-on-ones` | `python scripts/agenda-items.py --person vp-morgan --fact agenda.vp-morgan.open-topics` |
| agenda.vp-morgan.follow-ups | Follow-ups with vp-morgan | 2 | `people.one-on-ones` | `python scripts/agenda-items.py --person vp-morgan --fact agenda.vp-morgan.follow-ups` |
| agenda.vp-morgan.todo-items | Open TODO items naming vp-morgan | 1 | `commitments.todo` | `python scripts/agenda-items.py --person vp-morgan --fact agenda.vp-morgan.todo-items` |
