# Retro — Timeline — INC-252 mobile 4.2.0 rollout — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `incidents.postmortems`, `incidents.escalations`, `incidents.reviews`, `work.tickets`

## Summary
- **Main finding:** The 4.2.0 crash spike was found by users, not by us, and we had already named both missing safeguards: the June push-notification review asked for a crash-rate alert (never ticketed) and a 10% staged-rollout default (ticket stale). The response on the day was fast; the follow-through before it was not.
- **Headline numbers:** review actions never tracked — 3, including the crash-rate alert (`incidents.reviews`); stale — 3, including the staged-rollout default MOB-403 (`work.tickets`); ESC-111 pickup — 0.25 h (`incidents.escalations`).
- **Decisions asked for:** keep or replace the new analytics SDK — Mobile lead, by 2026-09-11 (before the launch build).
- **Open questions:** none.

Mode: `timeline INC-252` — the source is the chat thread pasted as INC-252 (no post-mortem exists). Every row cites a line of `INC-252.md`; `python scripts/timeline-check.py` passes. Roles and systems, not people. ESC-111 is the same event (created 2026-08-27 09:20 UTC, resolved 18:00 UTC).

## Timeline

| Time | Event | Category | Source |
|---|---|---|---|
| 2026-08-27 09:15 | Crash rate on 4.2.0 reported at 4.1% (from 0.3%) since the staged rollout reached 50% overnight; mostly Android, at app launch | technology | `INC-252.md:13` |
| 09:40 | Mobile lead halts the rollout and asks to roll the 50% back to 4.1.3 | process | `INC-252.md:16` |
| 10:05 | Rollback submitted; the store console is slow to spread it | technology | `INC-252.md:19` |
| 11:30 | Likely cause named: the new analytics SDK starts synchronously on the main thread and throws on older Android versions | technology | `INC-252.md:22` |
| 15:20 | Most users back on 4.1.3, crash rate under 0.5%. The spike was learned from user reports and store reviews: there is no crash-rate alert | process | `INC-252.md:25` |
| 2026-08-28 09:00 | Mobile lead promises a write-up this week and names two open decisions: the analytics SDK and crash-rate alerting | people | `INC-252.md:28` |

## Findings

| Category | Finding | Went | Seen coming? | Earlier signal |
|---|---|---|---|---|
| process | Detection came from users and store reviews, not monitoring (`INC-252.md:25`) | badly | **yes** | REV-04 (2026-06-30) action "Alert on crash rate after each release": never tracked, no ticket |
| process | The rollout reached 50% overnight with no automatic halt (`INC-252.md:13`) | badly | **yes** | REV-04 action "Make a 10 percent staged rollout the default": MOB-403, stale |
| technology | A new SDK shipped with a main-thread start that crashes older Android (`INC-252.md:22`) | badly | partly | REV-04 asked for a device matrix test (MOB-402, still open), scoped to push only |
| people | The write-up was promised (`INC-252.md:28`) but none exists a week later (`INC-252.md:30`) | badly | partly | No owner or due date for post-mortems on SEV-2s; incident-review bands INC-252 absent |
| process | Halt at 09:40 and rollback at 10:05, the same morning as the report (`INC-252.md:16`, `INC-252.md:19`) | well | — | Keep: the lead can halt a rollout without asking |
| people | The cause was found the same morning by the engineer on the thread (`INC-252.md:22`) | well | — | Keep |

## Continuity — did we action the last review?

The last review on this squad's escalations is REV-04 (PIR, ESC-105). Status from `python scripts/escalation-stats.py`.

| Prior action | Owner | Landed? | Evidence |
|---|---|---|---|
| Device matrix test for push notifications | bea-santos | partial | MOB-402 open |
| Alert on crash rate after each release | kai-nakamura | **no** | never tracked: no ticket |
| Make a 10 percent staged rollout the default | — | **no** | MOB-403 stale |

Two of the three not landed, and both would have caught INC-252.

## Actions

| # | Action | Owner | Due | Checkable by |
|---|--------|-------|-----|--------------|
| A1 | Crash-rate alert after each release, with a ticket this time | kai-nakamura | 2026-09-11 | `alerts.rules` holds a mobile crash-rate alert; `escalation-stats.py` no longer lists REV-04#2 |
| A2 | 10% staged rollout with a halt gate as the default (revive MOB-403) | kai-nakamura | 2026-09-18 | MOB-403 done in `work.tickets` |
| A3 | Write the INC-252 post-mortem from `templates/post-mortem.md` | kai-nakamura | 2026-09-04 | `incident-review` bands INC-252 above absent |
| A4 | Decide keep or replace the analytics SDK; move its start off the main thread either way | tim-fletcher | 2026-09-11 | A decision record in `decisions` |

## Feeds forward

- `incident-review`: INC-252 has no post-mortem (A3).
- `risk-scan`: the launch on 2026-09-22 ships a mobile build inside the freeze; until A1 and A2 land, a bad build is found by users again.

The one learning: a review action without a ticket is a decision nobody will be reminded of. The action that matters most: A1.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| reviews.actions-never-tracked | Review actions never tracked | 3 | `incidents.reviews` | `python scripts/escalation-stats.py --fact reviews.actions-never-tracked` |
| reviews.actions-never-tracked-list | Which | REV-02#2, REV-03#3, REV-04#2 | `incidents.reviews` | `python scripts/escalation-stats.py --fact reviews.actions-never-tracked-list` |
| reviews.actions-stale | Review actions stale | 3 | `work.tickets` | `python scripts/escalation-stats.py --fact reviews.actions-stale` |
| reviews.actions-stale-list | Which | LED-103, PLT-206, MOB-403 | `work.tickets` | `python scripts/escalation-stats.py --fact reviews.actions-stale-list` |
| reviews.actions-open-list | Review actions open | LED-112, PLT-205, MOB-402 | `work.tickets` | `python scripts/escalation-stats.py --fact reviews.actions-open-list` |
| escalations.ESC-111.pickup-hours | ESC-111 pickup hours | 0.25 | `incidents.escalations` | `python scripts/escalation-stats.py --fact escalations.ESC-111.pickup-hours` |
