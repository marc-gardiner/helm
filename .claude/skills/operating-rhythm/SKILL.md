---
name: operating-rhythm
argument-hint: "[--focus marc|department]"
description: >
  Audit the department's meeting rhythm: total person-cost per meeting, which decisions each meeting
  owns, where two meetings overlap, and — most important — which decisions nothing owns. Flags the
  most expensive status meetings that a written update could replace and Marc's own recurring load.
  Reads the real calendar for who books which meetings and which are recorded; with --focus marc,
  shows Marc's own fragmentation (short gaps, scattered 1:1s, focus time left) and a proposed weekly
  layout with focus hours before and after. Activate on "operating rhythm", "/operating-rhythm",
  "meeting audit", "too many meetings", "what should we cut", "do we have the right meetings",
  "my calendar is fragmented", "find me focus time", "should this meeting exist". Produces a report
  in the configured output_dir.
---

# operating-rhythm

Whether the meeting rhythm is doing its job: making decisions, surfacing risk, and
not costing more than it returns. Saved to `<output_dir>/operating-rhythm-<date>.md`
(`operating-rhythm-marc-<date>.md` with `--focus marc`).

## Does / does not

**Does:** cost the meetings, map decisions to meetings, find overlaps and gaps,
recommend cuts, merges, and the one or two meetings to add; read the calendar for
who books what, recording coverage, and (for Marc) fragmentation and a proposed
weekly layout; draft a decision record for any meeting whose existence is in question.

**Does not:** change anyone's calendar, move a meeting, or send an invite. The
layout is a proposal: a meeting with other attendees is never moved without
being marked **needs their OK**.

## Definition of done

- [ ] Opens with `templates/_header.md` (Config, As of, Tier, Sources, Summary).
- [ ] Meeting table: name, cadence, person-hours/month, decisions owned, whether Marc attends.
- [ ] Total recurring cost (department person-hours/month) and Marc's own recurring hours/week.
- [ ] **Decision coverage**: list the decisions the department must make regularly and which meeting owns each. The gaps are the headline finding.
- [ ] Overlaps: meetings with adjacent purpose and shared attendees — merge candidates.
- [ ] Status-for-status: the expensive meetings that are information broadcast, with the written-update alternative and the hours recovered.
- [ ] **Who books which meetings**: count by organizer, engineering vs outside engineering, from the script. Meetings only: a focus block or a declined event is not a meeting anyone booked, so the groups add up to the meeting count.
- [ ] **Recording coverage** for each recurring stand-up, planning and review series (recorded n of m, or "not stated").
- [ ] **Should this meeting exist**: one decision record (question, options, decision, principles, how we'll know, open) for the weakest meeting.
- [ ] With `--focus marc`: **fragmentation** per week (events, meetings, 1:1s and the days they spread over, short gaps, focus-block hours, focus hours) and a **proposed weekly layout**: every move with from / to and "needs their OK", and focus hours before and after — every number from `scripts/rhythm-stats.py`.
- [ ] Proposed rhythm: cut / merge / add / convert-to-async, with the net hours change.
- [ ] Ends with the Figures table; `claims-check.py` and `drift-check.py` pass.
- [ ] Report → `<output_dir>/operating-rhythm-<date>.md`.

## Data it reads

- `meetings` — the recurring meetings, costs, decisions owned, observations
- `calendar.events` — the real calendar: organizers, attendee counts, recurring series, the `recorded` flag, focus blocks
- `org` + `career.engineers` — which organizers are in engineering (the calendar owner, squad leads, engineers); everyone else is outside engineering. `career.engineers` is read through the loader
- `initiatives` — a cross-squad dependency that no meeting tracked (the worked "missing meeting" example; in the mock data, the auth-service-v2 slip)
- `finops.cloud-spend` — the cost review that isn't in the rhythm
- `incidents.oncall-rota` + `retros` — where a gap in the rhythm had a consequence

## Phases

0. **Focus** — `$ARGUMENTS`: `department` (default) or `marc` (just his load, what he could delegate or drop, and the calendar layout).
1. **Run the script** — `python scripts/rhythm-stats.py --json` (add `--config` if one is in force). Every calendar number in the report comes from its output, never from counting by hand: fragmentation, focus hours, moves, organizer counts, recording coverage. Each gets a Figures row with its fact id and the Check `python scripts/rhythm-stats.py --fact <id>`.
2. **Cost** — person-hours/month per meeting (duration × attendees × frequency). Rank. Total.
3. **Decision map** — the recurring decisions (sprint scope, cross-squad priority, ADRs, incident actions, hiring, cost, cross-squad delivery risk). Which meeting owns each? Mark the unowned ones. In the mock data the auth-service-v2 slip is the case study: no meeting tracked cross-squad delivery risk weekly, so it was invisible until a retro.
4. **Overlaps** — adjacent purpose + shared attendees (e.g., in the mock data, incident review and department retro, both fortnightly).
5. **Status-for-status** — e.g., in the mock data, the sprint review (60 min × ~32 people): mostly broadcast, a written update recovers most of it.
6. **Who books, what's recorded** — from the script: organizer counts, engineering vs outside. Say which recurring decision meetings are booked from outside engineering (a meeting engineering depends on but doesn't control). Recording coverage per stand-up / planning / review series; an unrecorded decision meeting is a gap for anyone who missed it.
7. **Should this meeting exist** — pick the meeting with the weakest case (most person-hours per decision owned, or status-only). Write one decision record: question, options (keep / cut / merge / async), the recommended decision, principles it touches, how we'll know (a measure with a date), open questions.
8. **Fragmentation and layout (`--focus marc`)** — per week from the script: events, meetings, 1:1s and how many days they spread over, short gaps, focus-block hours, and focus hours. Then the proposed layout: the script's moves (one-to-ones only, clustered next to other meetings), each with from / to and **needs their OK**, and focus hours before and after. Say plainly that nothing moves until the other person agrees.
9. **Propose** — the new rhythm: what's cut, merged, added (e.g., a weekly 15-min cross-squad delivery check), converted to async. Net hours change, for the department and for Marc.
10. **Write** — open with `templates/_header.md`: the `Config:` line, As of, Tier (the strictest of the keys read — `career.engineers` is private, so this report is private), the `Sources:` line, then the Summary. End with the single highest-value change (usually: add the missing decision-owning meeting, cut one status meeting to pay for it), then the Figures table. Run `python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>`; fix any failure before saving.

## House rules

- The important finding is usually a missing meeting, not a surplus one — a decision nothing owns.
- Cost meetings in person-hours, not slots. A 30-person hour is 30 hours.
- Every "cut this" comes with where the information goes instead.
- Adding a meeting is allowed if it owns a decision currently orphaned — net it against a cut.
- No meeting with other attendees moves in a proposed layout unless it is marked **needs their OK**. Solo blocks are Marc's own; a meeting is someone else's time too.
- Focus hours, gaps and counts are the script's, not estimates. If `calendar.events` is `none`, write "no data for calendar.events" and skip phases 6 and 8 (the same for a `docs` or `mcp` calendar: the script gives no figures). If `org` or `career.engineers` has no data, the script leaves out the engineering-vs-outside split: say engineering can't be told apart from outside, and give only the per-organizer counts.
