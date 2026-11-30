# Capacity in hours — release freeze 2026-09-14 to 2026-09-27

Config: example · As of: 2026-09-01 · Tier: private
Sources: `planning.capacity`, `people.leave`, `incidents.oncall-rota`, `incidents.escalations`, `career.engineers`, `org`

## Summary
- **Main finding:** As booked, Platform is short over the freeze; lending one Mobile engineer and giving Mobile the unassigned on-call week closes the gap and leaves both teams with headroom.
- **Headline numbers:** Platform headroom as booked -48.5 h, an FTE gap of 0.6 (`planning.capacity`); Platform headroom with the move 31.5 h, Mobile 51.5 h (`planning.capacity`); uncovered on-call as booked 25 h (`incidents.oncall-rota`).
- **Decisions asked for:** Approve the borrow-mobile move for the freeze (Marc with the Mobile and Platform leads, by 2026-09-08, before the freeze starts).
- **Open questions:** Can Platform's committed packages drop the CI runner spike instead of borrowing? (Platform lead.)

## Window and assumptions

| Window | Weekdays | Hours per engineer | Hours per day | On-call per weekday | Per escalation | Lookback |
|---|---|---|---|---|---|---|
| 2026-09-14 to 2026-09-27 (release freeze) | 10 | 80 | 8 | primary 4, secondary 1 | 12 h | 90 days |

All sources present.

## Scenario as-is: As booked

Moves: none (as booked).

| Team | Gross | Leave | On-call | Escalations | Dedicated | Committed | **Headroom** | FTE gap |
|---|---|---|---|---|---|---|---|---|
| growth | 560 | 80 | 20 | 0 | 0 | 440 | **20** | 0 |
| ledger | 480 | 48 | 0 | 9.3 | 0 | 360 | **62.7** | 0 |
| mobile | 400 | 56 | 0 | 7.5 | 0 | 180 | **156.5** | 0 |
| platform | 400 | 16 | 5 | 7.5 | 40 | 380 | **-48.5** | 0.6 |

Uncovered on-call: 25 hours (the week of 2026-09-15 has no team on the rota).

## Scenario borrow-mobile: Lend one Mobile engineer to Platform; Mobile takes the unassigned on-call week

Moves:
- move person deni-ok → platform
- move duty oncall:2026-09-15 → mobile

| Team | Gross | Leave | On-call | Escalations | Dedicated | Committed | **Headroom** | FTE gap |
|---|---|---|---|---|---|---|---|---|
| growth | 560 | 80 | 20 | 0 | 0 | 440 | **20** | 0 |
| ledger | 480 | 48 | 0 | 9.3 | 0 | 360 | **62.7** | 0 |
| mobile | 320 | 56 | 25 | 7.5 | 0 | 180 | **51.5** | 0 |
| platform | 480 | 16 | 5 | 7.5 | 40 | 380 | **31.5** | 0 |

Uncovered on-call: 0 hours.

## Compare

| Team | as-is headroom | borrow-mobile headroom | Change |
|---|---|---|---|
| growth | 20 | 20 | 0 |
| ledger | 62.7 | 62.7 | 0 |
| mobile | 156.5 | 51.5 | -105 |
| platform | -48.5 | 31.5 | +80 |

Platform's shortfall comes from its committed packages (auth-service-v2 cutover and the CI runner spike) plus dedicated SOC 2 work. The move gives Platform one engineer's window hours and costs Mobile those hours plus the on-call week nobody holds today. Mobile keeps headroom, so the move fixes Platform without emptying Mobile. Growth's 20 hours is thin: leave and its own on-call week take most of its slack.

## Escalation load (last 90 days)

| Team | Escalations | P1 | Hours (at 12 h each) |
|---|---|---|---|
| ledger | 5 | 2 | 60 |
| platform | 4 | 2 | 48 |
| mobile | 4 | 1 | 48 |
| growth | 0 | 0 | 0 |

## Recommendation

Take borrow-mobile for the freeze. Decision: Marc with the Mobile and Platform leads, by 2026-09-08.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| capacity.window.weekdays | Weekdays in the window | 10 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.window.weekdays` |
| capacity.window.hours-per-engineer | Hours per engineer in the window | 80 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.window.hours-per-engineer` |
| capacity.hours.as-is.growth.headroom | Growth headroom, as booked | 20 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.growth.headroom` |
| capacity.hours.as-is.ledger.headroom | Ledger headroom, as booked | 62.7 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.ledger.headroom` |
| capacity.hours.as-is.mobile.headroom | Mobile headroom, as booked | 156.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.mobile.headroom` |
| capacity.hours.as-is.platform.headroom | Platform headroom, as booked | -48.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.platform.headroom` |
| capacity.hours.as-is.platform.fte-gap | Platform FTE gap, as booked | 0.6 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.platform.fte-gap` |
| capacity.hours.as-is.uncovered-oncall | Uncovered on-call hours, as booked | 25 | `incidents.oncall-rota` | `python scripts/capacity-hours.py --fact capacity.hours.as-is.uncovered-oncall` |
| capacity.hours.borrow-mobile.growth.headroom | Growth headroom, borrow-mobile | 20 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.borrow-mobile.growth.headroom` |
| capacity.hours.borrow-mobile.ledger.headroom | Ledger headroom, borrow-mobile | 62.7 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.borrow-mobile.ledger.headroom` |
| capacity.hours.borrow-mobile.mobile.headroom | Mobile headroom, borrow-mobile | 51.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.borrow-mobile.mobile.headroom` |
| capacity.hours.borrow-mobile.platform.headroom | Platform headroom, borrow-mobile | 31.5 | `planning.capacity` | `python scripts/capacity-hours.py --fact capacity.hours.borrow-mobile.platform.headroom` |
| capacity.hours.borrow-mobile.uncovered-oncall | Uncovered on-call hours, borrow-mobile | 0 | `incidents.oncall-rota` | `python scripts/capacity-hours.py --fact capacity.hours.borrow-mobile.uncovered-oncall` |
| capacity.escalations.ledger.count-90d | Ledger escalations, last 90 days | 5 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.ledger.count-90d` |
| capacity.escalations.platform.count-90d | Platform escalations, last 90 days | 4 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.platform.count-90d` |
| capacity.escalations.platform.p1-90d | Platform P1 escalations, last 90 days | 2 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.platform.p1-90d` |
| capacity.escalations.mobile.count-90d | Mobile escalations, last 90 days | 4 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.mobile.count-90d` |
| capacity.escalations.growth.count-90d | Growth escalations, last 90 days | 0 | `incidents.escalations` | `python scripts/capacity-hours.py --fact capacity.escalations.growth.count-90d` |
