# Operating rhythm — Marc's calendar — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: private
Sources: `calendar.events`, `org`, `career.engineers`, `meetings`

## Summary
- **Main finding:** Week 1 (2026-08-31) is cut into pieces: 8 one-to-ones spread over 4 days and 10 short gaps leave 15.25 focus hours. Clustering the one-to-ones next to other meetings gives 21.25 focus hours that week, with no other meeting moved, but every move needs the other person's OK.
- **Headline numbers:** focus hours over both weeks 40 now, 48.5 after the layout (`calendar.events`); 11 one-to-ones to move, 0 moved without asking (`calendar.events`); 12 of 47 meetings booked from outside engineering (`calendar.events`, `org`, `career.engineers`); the leads standup recorded 0 of 10 times (`calendar.events`).
- **Decisions asked for:** Marc — send the 11 move requests (one-to-ones only) this week; Marc with the leads — keep or cut the daily leads standup (decision record below), at the 2026-09-11 retro.
- **Open questions:** Will vp-morgan and pm-lee accept moves to meetings they book? (they own those invites).

## Fragmentation, week by week

Working day 09:00-17:00. Focus hours = stretches of 60+ minutes with no meeting (focus blocks count). Short gap = 1-29 minutes between two meetings.

| Week | Events | Meetings | 1:1s | Days with 1:1s (now -> after) | Short gaps (now -> after) | Focus-block hours | Focus hours (now -> after) |
|---|---|---|---|---|---|---|---|
| 2026-08-31 | 34 | 29 | 8 | 4 -> 3 | 10 -> 4 | 4.5 | 15.25 -> 21.25 |
| 2026-09-07 | 22 | 18 | 4 | 3 -> 2 | 3 -> 1 | 6.5 | 24.75 -> 27.25 |

## Proposed weekly layout

Only one-to-ones move, inside their own week, into empty time. Every one has another attendee, so every move is **needs their OK**. Focus blocks and every other meeting stay where they are.

| Meeting | From | To | Needs their OK | Source |
|---|---|---|---|---|
| 1:1 priya-raman | 2026-08-31 11:00-11:30 | 2026-08-31 13:00-13:30 | yes | calendar-export:EVT-003 |
| 1:1 kai-nakamura | 2026-09-01 10:45-11:15 | 2026-09-02 10:00-10:30 | yes | calendar-export:EVT-011 |
| Skip-level: bella-cruz | 2026-09-01 11:30-12:00 | 2026-09-02 11:00-11:30 | yes | calendar-export:EVT-012 |
| 1:1 dana-whitfield | 2026-09-02 09:30-10:00 | 2026-09-03 15:00-15:30 | yes | calendar-export:EVT-018 |
| 1:1 vp-morgan | 2026-09-02 14:30-15:00 | 2026-09-02 16:30-17:00 | yes | calendar-export:EVT-022 |
| 1:1 pm-lee | 2026-09-03 09:30-10:00 | 2026-09-03 14:00-14:30 | yes | calendar-export:EVT-025 |
| 1:1 tomas-guerrero | 2026-09-03 10:30-11:15 | 2026-09-02 09:15-10:00 | yes | calendar-export:EVT-026 |
| 1:1 priya-raman | 2026-09-07 11:00-11:30 | 2026-09-07 13:00-13:30 | yes | calendar-export:EVT-036 |
| 1:1 dana-whitfield | 2026-09-09 09:30-10:00 | 2026-09-08 10:30-11:00 | yes | calendar-export:EVT-046 |
| 1:1 vp-morgan | 2026-09-09 14:30-15:00 | 2026-09-08 14:30-15:00 | yes | calendar-export:EVT-048 |
| 1:1 tomas-guerrero | 2026-09-10 10:30-11:15 | 2026-09-07 09:15-10:00 | yes | calendar-export:EVT-050 |

The shape it moves toward in week 1: Wednesday 09:00-12:30 becomes one block of 1:1s and skip-levels, Thursday 13:00-16:00 another, and Thursday morning opens up as focus time.

## Who books the meetings

| Group | Meetings | By organizer |
|---|---|---|
| Engineering | 35 | marc 29, tomas-guerrero 3, jomo-adeyemi 1, kai-nakamura 1, priya-raman 1 |
| Outside engineering | 12 | pm-lee 6, vp-morgan 6 |

The Product / Eng sync, the sprint review and the go/no-go prep are booked from outside engineering: their time and length are not Marc's to change, so any change to them goes through pm-lee.

## Recording coverage

| Series | Recorded |
|---|---|
| Department leads standup | 0/10 |
| Platform sprint planning | 1/1 |
| Product / Eng weekly sync | 2/2 |
| Sprint review | 1/1 |
| Incident review | 0/1 |
| Department retro | 0/1 |

The leads standup is never recorded, so a lead who misses it has no record of what was agreed.

## Should this meeting exist: the daily leads standup

| Field | Draft |
|---|---|
| Question | Should the daily 15-minute leads standup continue as a daily meeting? |
| Options | Keep daily · three times a week · replace with a written async check-in plus the weekly cross-squad delivery check |
| Decision (proposed) | Replace with a written check-in and the weekly cross-squad delivery check, which owns the decision no meeting owns today (`meetings` observation 1) |
| Principles | Every cut says where the information goes instead (house rule) |
| How we'll know | No cross-squad milestone slips unseen for more than a week, checked at the next two department retros |
| Open | Do the leads use the standup for unblocking that a written check-in would lose? |

## Highest-value change

Send the one-to-one move requests this week; together they buy back 8.5 focus hours over the two weeks without touching any shared meeting.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| rhythm.events.2026-08-31 | Events, week of 2026-08-31 | 34 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.events.2026-08-31` |
| rhythm.one-to-ones.2026-08-31 | One-to-ones, week of 2026-08-31 | 8 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.one-to-ones.2026-08-31` |
| rhythm.one-to-one-days.2026-08-31 | Days with one-to-ones, week of 2026-08-31 | 4 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.one-to-one-days.2026-08-31` |
| rhythm.short-gaps.2026-08-31 | Short gaps, week of 2026-08-31 | 10 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.short-gaps.2026-08-31` |
| rhythm.focus-block-hours.2026-08-31 | Focus-block hours, week of 2026-08-31 | 4.5 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.focus-block-hours.2026-08-31` |
| rhythm.focus-hours-before.2026-08-31 | Focus hours now, week of 2026-08-31 | 15.25 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.focus-hours-before.2026-08-31` |
| rhythm.focus-hours-after.2026-08-31 | Focus hours after the layout, week of 2026-08-31 | 21.25 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.focus-hours-after.2026-08-31` |
| rhythm.focus-hours-before.2026-09-07 | Focus hours now, week of 2026-09-07 | 24.75 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.focus-hours-before.2026-09-07` |
| rhythm.focus-hours-after.2026-09-07 | Focus hours after the layout, week of 2026-09-07 | 27.25 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.focus-hours-after.2026-09-07` |
| rhythm.focus-hours-before | Focus hours now, both weeks | 40 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.focus-hours-before` |
| rhythm.focus-hours-after | Focus hours after the layout, both weeks | 48.5 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.focus-hours-after` |
| rhythm.moves | One-to-ones the layout moves | 11 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.moves` |
| rhythm.moves-without-ok | Moves not marked needs their OK | 0 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.moves-without-ok` |
| rhythm.organizers.engineering | Meetings booked in engineering | 35 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.organizers.engineering` |
| rhythm.organizers.outside | Meetings booked outside engineering | 12 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.organizers.outside` |
| rhythm.recorded.dept-standup | Leads standup recorded | 0/10 | `calendar.events` | `python scripts/rhythm-stats.py --fact rhythm.recorded.dept-standup` |
