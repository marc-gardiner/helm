# Requisition business case — REQ-202 Senior Backend Engineer (platform, E4)

Config: example · As of: 2026-09-01 · Tier: private
Sources: `hiring.pipeline`, `planning.capacity`, `people.leave`, `incidents.oncall-rota`, `incidents.escalations`, `career.engineers`, `org`

## Summary
- **Main finding:** Platform is the one team short over the freeze, and the only fix today is borrowing a Mobile engineer; REQ-202 makes that fix permanent.
- **Headline numbers:** Platform headroom as booked -48.5 h (`planning.capacity`); with one more engineer 31.5 h (`planning.capacity`); Platform escalations in 90 days 4, 2 of them P1 (`incidents.escalations`).
- **Decisions asked for:** Approve REQ-202 in the FY27 headcount ask (VP, with the budget on 2026-09-30).
- **Open questions:** none.

Escalation figures are computed by `scripts/capacity-hours.py` from `incidents.escalations`; after `incident-review`'s escalation script is merged, they can be checked by it too.

## The req

| Req | Title | Squad | Level | Opened | Priority |
|---|---|---|---|---|---|
| REQ-202 | Senior Backend Engineer | platform | E4 | 2026-08-01 | high |

## Why this role

- Platform has -48.5 hours of headroom over the freeze as booked, an FTE gap of 0.6. [capacity.hours.as-is.platform.headroom] [capacity.hours.as-is.platform.fte-gap]
- Platform has the smallest net feature capacity in the FY27 model, 15 sprints. [capacity.sprints.platform.net]
- Platform took 4 escalations in the last 90 days, 2 of them P1, about 48 hours of work. [capacity.escalations.platform.count-90d] [capacity.escalations.platform.p1-90d] [capacity.escalations.platform.hours-90d] [capacity.escalations.lookback-days]

## What it fixes

- One more engineer adds 80 hours per freeze-length window and takes Platform to 31.5 hours of headroom. [capacity.window.hours-per-engineer] [capacity.hours.borrow-mobile.platform.headroom]
- It ends the stopgap: borrowing from Mobile takes Mobile from 156.5 to 51.5 hours of headroom. [capacity.hours.as-is.mobile.headroom] [capacity.hours.borrow-mobile.mobile.headroom]

## Cost of not hiring

- Every window like this one, Platform runs 48.5 hours short, or Mobile lends and drops to 51.5. [capacity.hours.as-is.platform.headroom] [capacity.hours.borrow-mobile.mobile.headroom]
- 25 hours of on-call in the freeze have no team on the rota; the borrow plan pushes them onto Mobile too. [capacity.hours.as-is.uncovered-oncall]

## Ask

Approve REQ-202 in the FY27 headcount ask (VP, with the budget on 2026-09-30). Most urgent action: move REQ-202's funnel forward, so a hire starts before the next window like this one.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| capacity.hours.as-is.platform.headroom | Platform headroom over the freeze, as booked | -48.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.platform.headroom` |
| capacity.hours.as-is.platform.fte-gap | Platform FTE gap, as booked | 0.6 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.platform.fte-gap` |
| capacity.sprints.platform.net | Platform net feature sprints, FY27 Q1 | 15 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.sprints.platform.net` |
| capacity.escalations.platform.count-90d | Platform escalations, last 90 days | 4 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.platform.count-90d` |
| capacity.escalations.platform.p1-90d | Platform P1 escalations, last 90 days | 2 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.platform.p1-90d` |
| capacity.escalations.platform.hours-90d | Platform escalation hours, last 90 days | 48 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.platform.hours-90d` |
| capacity.escalations.lookback-days | Escalation lookback in days | 90 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.escalations.lookback-days` |
| capacity.window.hours-per-engineer | Hours per engineer in the window | 80 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.window.hours-per-engineer` |
| capacity.hours.borrow-mobile.platform.headroom | Platform headroom with one more engineer | 31.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.borrow-mobile.platform.headroom` |
| capacity.hours.as-is.mobile.headroom | Mobile headroom, as booked | 156.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.mobile.headroom` |
| capacity.hours.borrow-mobile.mobile.headroom | Mobile headroom after lending one engineer | 51.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.borrow-mobile.mobile.headroom` |
| capacity.hours.as-is.uncovered-oncall | On-call hours in the freeze with no team | 25 | `incidents.oncall-rota` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.uncovered-oncall` |
