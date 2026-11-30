# Backlog health — all teams — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `work.tickets`, `decisions`

## Summary
- **Main finding:** 5 of the 25 backlog tickets are safe to close and 5 more need a "does this still matter?" check; one duplicate pair (the slow activity feed, logged twice) hides a customer problem nobody has scheduled.
- **Headline numbers:** stale 6 (`work.tickets`); duplicate pairs 1; no owner 15 of 34 open; missing acceptance criteria 8; planned with no activity 3; auto-close 5, revalidate 5, keep 15 (`work.tickets`, `decisions`).
- **Decisions asked for:** team leads accept or reject the 5 closes and answer the 5 revalidations by 2026-09-11; Product ranks the backlog using the scored list below (Product lead, at the next Product / Eng sync).
- **Open questions:** should the CI-runner spike stay open while its notice of intent is stalled? (Platform lead)

## Counts per rule

| Rule | Count |
|---|---|
| Open tickets | 34 |
| Backlog (to-do) | 25 |
| stale | 6 |
| duplicate pairs | 1 |
| no-owner | 15 |
| owner-off-team | 1 |
| missing-ac | 8 |
| planned-no-activity | 3 |
| auto-close | 5 |
| revalidate | 5 |
| keep | 15 |

## Rule table

| Rule | Definition | Count | Sample keys |
|---|---|---|---|
| stale | open, no update for 90+ days | 6 | LED-130, PLT-208, PLT-216, GRW-317, GRW-318, MOB-420 |
| duplicate | open, same component, summaries more than 0.70 alike | 1 pair | GRW-315 / GRW-316 (activity-feed, 0.91 alike) |
| no-owner | open, no assignee | 15 | LED-103, LED-130, LED-131, PLT-206, PLT-216, PLT-217, GRW-313, GRW-314 |
| owner-off-team | assignee's home team is not the ticket's team | 1 | LED-125 |
| missing-ac | open, no acceptance criteria | 8 | LED-130, LED-131, PLT-217, GRW-304, GRW-311, GRW-315, GRW-319, MOB-420 |
| planned-no-activity | Planned, never updated since created | 3 | LED-131, PLT-217, GRW-319 |
| auto-close | idle 90+ days, Medium or lower, no protected label, no decision link | 5 | LED-130, PLT-216, GRW-317, GRW-318, MOB-420 |
| revalidate | idle 90+ days but protected, or idle 30-89 days | 5 | LED-103, LED-131, PLT-206, PLT-208, MOB-403 |
| keep | updated in the last 30 days | 15 | LED-112, PLT-207, GRW-313, MOB-402 |

## Proposed actions by key

| Key | Action | Why | Who decides |
|---|---|---|---|
| LED-130, PLT-216, GRW-317, GRW-318, MOB-420 | close | auto-close bucket: 90+ days idle, low or medium priority, nothing depends on them | each team lead |
| PLT-208 | revalidate | stale, but the CI-runner notice of intent links it; closing it would erase the only record of that work | Platform lead |
| LED-103, PLT-206, MOB-403 | revalidate | review actions idle 30-89 days; still owed to an incident review | each team lead |
| LED-131 | revalidate, then split | planned since 2026-07-27 with no activity since, 13 points, no acceptance criteria | Ledger lead + Product |
| GRW-315 | merge into GRW-316 | same activity-feed slowness; keep GRW-316, the one with acceptance criteria | Growth lead |
| GRW-319 | split | 13 points, no acceptance criteria: an idea, not a ticket yet | Product |
| LED-125 | reassign or confirm | the person on it works mostly on another team's tickets | Ledger lead |

Nothing here has been done. Each line is a proposal.

## Ranked backlog for Product

`score = (priority value + risk boost) / size` — value Highest 8, High 5, Medium 3, Low 1; boost +3 for escalation, security or review-action work; size = story points.

| Rank | Key | Team | Type | Priority | Value | Boost | Size | Score | Ready |
|---|---|---|---|---|---|---|---|---|---|
| 1 | LED-112 | ledger | Task | Medium | 3 | 3 | 1 | 6.0 | yes |
| 2 | GRW-314 | growth | Task | Medium | 3 | 3 | 1 | 6.0 | yes |
| 3 | MOB-403 | mobile | Task | High | 5 | 3 | 2 | 4.0 | yes |
| 4 | PLT-207 | platform | Bug | Highest | 8 | 3 | 3 | 3.67 | yes |
| 5 | GRW-313 | growth | Bug | Highest | 8 | 3 | 3 | 3.67 | yes |
| 6 | PLT-206 | platform | Task | Medium | 3 | 3 | 2 | 3.0 | yes |
| 7 | MOB-419 | mobile | Task | Medium | 3 | 3 | 2 | 3.0 | yes |
| 8 | LED-103 | ledger | Story | High | 5 | 3 | 5 | 1.6 | yes |
| 17 | GRW-316 | growth | Bug | Medium | 3 | 0 | 5 | 0.6 | yes |
| 18 | LED-131 | ledger | Story | Medium | 3 | 0 | 13 | 0.23 | not ready (no AC) |
| 19 | GRW-319 | growth | Story | Medium | 3 | 0 | 13 | 0.23 | not ready (no AC) |

Ranks 9-16 omitted here for length; `python scripts/backlog-health.py` lists all 19. The formula favours one-point tasks: the two Highest-priority security bugs (PLT-207, GRW-313) sit below two small checklist tasks, so Product should read ranks 1-5 as one group. The slow activity feed (GRW-316) ranks 17th on ticket data alone, although its support cluster is rising — a case for Product to lift it by hand.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| backlog.open | open tickets | 34 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.open` |
| backlog.todo | backlog (to-do) tickets | 25 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.todo` |
| backlog.stale | open tickets idle 90+ days | 6 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.stale` |
| backlog.duplicate-pairs | duplicate pairs | 1 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.duplicate-pairs` |
| backlog.duplicate-keys | the duplicate pair | GRW-315/GRW-316 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.duplicate-keys` |
| backlog.no-owner | open tickets with no assignee | 15 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.no-owner` |
| backlog.owner-off-team | open tickets owned from another team | 1 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.owner-off-team` |
| backlog.missing-ac | open tickets with no acceptance criteria | 8 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.missing-ac` |
| backlog.planned-no-activity | planned, never updated | 3 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.planned-no-activity` |
| backlog.bankruptcy.auto-close | auto-close candidates | 5 | `work.tickets`, `decisions` | `python scripts/backlog-health.py --fact backlog.bankruptcy.auto-close` |
| backlog.bankruptcy.revalidate | revalidate | 5 | `work.tickets`, `decisions` | `python scripts/backlog-health.py --fact backlog.bankruptcy.revalidate` |
| backlog.bankruptcy.keep | keep | 15 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.bankruptcy.keep` |
| backlog.propose.split | tickets proposed for a split | 2 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.propose.split` |
| backlog.ranked | tickets in the ranked backlog | 19 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.ranked` |
| backlog.top-ranked | top-ranked ticket | LED-112 | `work.tickets` | `python scripts/backlog-health.py --fact backlog.top-ranked` |
