---
name: ops-calendar
argument-hint: "[horizon-days]"
description: >
  Build the department's forward operating calendar: a consolidated 90-day view of governance,
  planning, financial, delivery, people, and vendor events; the decision windows that close before
  their date (vendor renewals inside notice, savings-plan expiry, launch go/no-go); collisions where
  high-stakes items compete for the same week; and a prep checklist for the next few. Reads the
  calendar, vendor, initiative, rota, and commitment fixtures directly. Activate on "ops calendar",
  "/ops-calendar", "what's coming up", "forward calendar", "renewals due", "prep for the board
  meeting". Produces a report in .untracked/. Live Google Calendar sync is a future addition.
---

# ops-calendar

The "what is coming and what does it need from me" view. One report to
`.untracked/ops-calendar-<date>.md`.

## Does / does not

**Does:** merge the event, vendor, initiative, rota, and commitment fixtures into
one dated forward view; surface decision deadlines and collisions; build prep
checklists.

**Does not:** read or write a real calendar (roadmap), book anything, or send
reminders.

## Definition of done

- [ ] Forward calendar table over the horizon: date, event, type, owner, what Helm must prepare — sorted by date.
- [ ] Decision-window table: every deadline that precedes an event, with the recommendation on file and the cost of missing it.
- [ ] Collisions section: weeks where 2+ high-stakes items compete, with the call on what gets priority / delegated / slips.
- [ ] Prep checklist for the next 2-3 highest-stakes events.
- [ ] Report written to `.untracked/ops-calendar-<date>.md` using `templates/ops-calendar.md`.

## Data it reads

- `mock-data/calendar/business-events.json` — the event list + prep notes
- `mock-data/vendors/vendors.json` — `notice_deadline`, `auto_renew`, utilisation
- `mock-data/initiatives/*.json` — launch commitments, go/no-go dates
- `mock-data/incidents/oncall-rota.json` — rota handoffs, unassigned weeks
- `mock-data/finops/commitments.json` — savings-plan / RI expiry + decision dates
- `mock-data/security/posture.json` — compliance deadlines (SOC 2 remediation 2026-10-01, pen test)
- `mock-data/quality/adr-log.json` — `decision_needed_by` on proposed ADRs
- `mock-data/leads/*.md` — review-cycle timing if relevant

## Phases

### 0 — Horizon
Parse `$ARGUMENTS` for a day count. Default 90. "Today" is the `as_of` date in the
fixtures.

### 1 — Merge into one timeline
Pull dated items from every source: business events, each vendor `notice_deadline`,
each initiative launch commitment and go/no-go, savings-plan `decision_due`,
unassigned rota weeks, compliance deadlines from `security/posture.json`, and
ADR `decision_needed_by` dates. Normalise to one row shape and sort by date. Tag each with a
type.

### 2 — Decision windows
A decision window is any deadline that comes *before* the thing it governs and
where inaction has a cost. For each: the date, the decision, the recommendation
already on file (from the fixture), and what missing it costs — especially
`auto_renew: true` vendors, where silence is a decision.

### 3 — Collisions
Group the timeline by week. Any week with 2+ items of type governance / planning /
financial / delivery, or a vendor deadline landing on a planning or financial
week, is a collision. For each: name the week, the clashing items, and the call —
what Marc does first, what a lead takes, what can slip.

### 4 — Prep checklists
For the next 2-3 highest-stakes events (board meeting, launch go/no-go, budget
deadline, planning kickoff — whichever are in range), a checklist from the
`prep` notes plus what the other skills would supply (e.g. "board pack — run
exec-brief --audience board").

### 5 — Write the report
Save to `.untracked/ops-calendar-<date>.md`. End with the single most
time-sensitive decision and its deadline.

## House rules

- An `auto_renew: true` vendor inside its notice window is always a decision window — list it even if the likely answer is "just renew".
- A collision is only worth flagging if the items genuinely compete for the same time or people. Don't manufacture them.
- Dates drive everything. If a fixture date is ambiguous, say so rather than guessing.
