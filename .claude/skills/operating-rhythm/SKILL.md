---
name: operating-rhythm
argument-hint: "[--focus marc|department]"
description: >
  Audit the department's meeting rhythm: total person-cost per meeting, which decisions each meeting
  owns, where two meetings overlap, and — most important — which decisions nothing owns. Flags the
  most expensive status meetings that a written update could replace and Marc's own recurring load.
  Reads the meetings source plus the initiative and finops context for the "missing meeting"
  analysis. Activate on "operating rhythm", "/operating-rhythm", "meeting audit", "too many
  meetings", "what should we cut", "do we have the right meetings". Produces a report in the configured output_dir.
---

# operating-rhythm

Whether the meeting rhythm is doing its job: making decisions, surfacing risk, and
not costing more than it returns. Saved to `<output_dir>/operating-rhythm-<date>.md`.

## Does / does not

**Does:** cost the meetings, map decisions to meetings, find overlaps and gaps,
recommend cuts, merges, and the one or two meetings to add.

**Does not:** change anyone's calendar. It gives Marc a proposed rhythm to take
to the leads.

## Definition of done

- [ ] Meeting table: name, cadence, person-hours/month, decisions owned, whether Marc attends.
- [ ] Total recurring cost (department person-hours/month) and Marc's own recurring hours/week.
- [ ] **Decision coverage**: list the decisions the department must make regularly and which meeting owns each. The gaps are the headline finding.
- [ ] Overlaps: meetings with adjacent purpose and shared attendees — merge candidates.
- [ ] Status-for-status: the expensive meetings that are information broadcast, with the written-update alternative and the hours recovered.
- [ ] Proposed rhythm: cut / merge / add / convert-to-async, with the net hours change.
- [ ] Report → `<output_dir>/operating-rhythm-<date>.md`.

## Data it reads

- `meetings` — the recurring meetings, costs, decisions owned, observations
- `initiatives` — a cross-squad dependency that no meeting tracked (the worked "missing meeting" example; in the mock data, the auth-service-v2 slip)
- `finops.cloud-spend` — the cost review that isn't in the rhythm
- `incidents.oncall-rota` + `retros` — where a gap in the rhythm had a consequence

## Phases

0. **Focus** — `$ARGUMENTS`: `department` (default) or `marc` (just his load and what he could delegate or drop).
1. **Cost** — person-hours/month per meeting (duration × attendees × frequency). Rank. Total.
2. **Decision map** — the recurring decisions (sprint scope, cross-squad priority, ADRs, incident actions, hiring, cost, cross-squad delivery risk). Which meeting owns each? Mark the unowned ones. In the mock data the auth-service-v2 slip is the case study: no meeting tracked cross-squad delivery risk weekly, so it was invisible until a retro.
3. **Overlaps** — adjacent purpose + shared attendees (e.g., in the mock data, incident review and department retro, both fortnightly).
4. **Status-for-status** — e.g., in the mock data, the sprint review (60 min × ~32 people): mostly broadcast, a written update recovers most of it.
5. **Propose** — the new rhythm: what's cut, merged, added (e.g., a weekly 15-min cross-squad delivery check), converted to async. Net hours change, for the department and for Marc.
6. **Write** — put the `Config:` line under the title, then save. End with the single highest-value change (usually: add the missing decision-owning meeting, cut one status meeting to pay for it).

## House rules

- The important finding is usually a missing meeting, not a surplus one — a decision nothing owns.
- Cost meetings in person-hours, not slots. A 30-person hour is 30 hours.
- Every "cut this" comes with where the information goes instead.
- Adding a meeting is allowed if it owns a decision currently orphaned — net it against a cut.
