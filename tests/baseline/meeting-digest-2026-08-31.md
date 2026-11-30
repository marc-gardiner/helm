# Meeting digest — Product / Eng weekly sync — 2026-08-31

Config: example · As of: 2026-09-01 · Tier: private
Sources: `meetings.transcripts`, `commitments.todo`, `people.one-on-ones`, `decisions`

## Summary
- **Main finding:** The launch date holds at 2026-09-22 with a 2026-09-11 trigger (line 012), and the headcount ask is now needed by 2026-09-23, a week before the TODO list says (line 018 vs `T-004`).
- **Headline numbers:** 1 decision, 2 actions, 1 date that disagrees with the TODO list (`meetings.transcripts`, `commitments.todo`).
- **Decisions asked for:** Marc — apply the 6 proposed edits below; first, move `T-004` to 2026-09-23.
- **Open questions:** Does the 2026-09-23 date cover the whole FY27 budget or only the headcount ask? (vp-morgan, line 018)

Transcript: 2026-08-31-product-eng-sync.md · 23 lines · attendees pm-lee, marc, priya-raman, tomas-guerrero, kai-nakamura, dana-whitfield

## Facts

| Line | Time | Fact |
|---|---|---|
| 004 | 00:00:31 | Ledger's payment-intents side is ready; it waits on the token exchange from Platform. |
| 006 | 00:00:50 | The launch buffer is thin: most of the week was used on INC-247. |
| 008 | 00:01:15 | Mobile needs the contract frozen by Friday or the app build can't get through review. |
| 018 | 00:02:35 | Finance moved the FY27 pre-read to 2026-09-23; the headcount ask is wanted by then, not the 30th. |
| 021 | 00:03:01 | Dashboard latency grew again last week; it is the N+1 query and nobody has picked it up. |
| 022 | 00:03:12 | pm-lee will rank the dashboard-latency cluster against the funnel work before next week's sync. |

## Decisions

| Line | Decision | Who decided |
|---|---|---|
| 012 | The launch stays 2026-09-22; fall back to 2026-10-06 only if auth-service-v2 misses 2026-09-11. | marc, agreed by pm-lee (line 011) |

## Actions

| Line | Owner | Action | By when |
|---|---|---|---|
| 014 | tomas-guerrero | Post a daily auth-service-v2 status in the checkout channel until launch. | daily until 2026-09-22 |
| 016 | priya-raman | Confirm the payment-intents contract freeze in writing. | 2026-09-04 |

## Dates that disagree with the TODO list

| Line | Transcript says | TODO item | TODO says |
|---|---|---|---|
| 018 | headcount ask needed by 2026-09-23 | `T-004` Draft the FY27 headcount ask (todo.md:12) | due 2026-09-30 |

## Proposed edits

Marc applies these; the digest changes nothing.

| # | Target file | Section | Line to add or change | Because (line) |
|---|---|---|---|---|
| 1 | todo.md:12 (`T-004`) | This week | Change due 2026-09-30 to 2026-09-23 (Finance moved the FY27 pre-read) | 018 |
| 2 | todo.md:16 (`T-009`) | Next week | Add: pm-lee committed to rank the dashboard-latency cluster before the next sync | 022 |
| 3 | one-on-ones/tomas-guerrero.md | Follow-ups | Daily auth-service-v2 status in the checkout channel until launch — owner tomas-guerrero | 014 |
| 4 | one-on-ones/priya-raman.md | Follow-ups | Confirm the payment-intents contract freeze in writing — owner priya-raman — by 2026-09-04 | 016 |
| 5 | one-on-ones/vp-morgan.md | Open topics | Headcount ask now needed by 2026-09-23, not 2026-09-30 | 018 |
| 6 | decisions (new record) | Decision | Unified Checkout launch holds at 2026-09-22; fallback 2026-10-06 if auth-service-v2 misses 2026-09-11; measure: auth-service-v2 in staging by 2026-09-11 | 012 |

## Open questions

- Does Mobile's "by Friday" (2026-09-04) match priya-raman's written freeze by 2026-09-04, or does Mobile need it earlier in the day? — kai-nakamura (line 008)

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| digest.2026-08-31-product-eng-sync.lines | Transcript lines | 23 | `meetings.transcripts` | `python scripts/transcript-digest.py --transcript 2026-08-31-product-eng-sync --fact digest.2026-08-31-product-eng-sync.lines` |
| digest.2026-08-31-product-eng-sync.decisions | Decisions | 1 | `meetings.transcripts` | `python scripts/transcript-digest.py --transcript 2026-08-31-product-eng-sync --fact digest.2026-08-31-product-eng-sync.decisions` |
| digest.2026-08-31-product-eng-sync.actions | Actions with an owner | 2 | `meetings.transcripts` | `python scripts/transcript-digest.py --transcript 2026-08-31-product-eng-sync --fact digest.2026-08-31-product-eng-sync.actions` |
| digest.2026-08-31-product-eng-sync.disagreements | Dates that disagree with the TODO list | 1 | `meetings.transcripts`, `commitments.todo` | `python scripts/transcript-digest.py --transcript 2026-08-31-product-eng-sync --fact digest.2026-08-31-product-eng-sync.disagreements` |
