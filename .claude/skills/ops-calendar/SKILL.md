---
name: ops-calendar
argument-hint: "[horizon-days]"
description: >
  Build the department's forward operating calendar: a consolidated 90-day view of governance,
  planning, financial, delivery, people, and vendor events; the decision windows that close before
  their date (vendor renewals inside notice, savings-plan expiry, launch go/no-go); collisions where
  high-stakes items compete for the same week; and a prep checklist for the next few. Reads the
  calendar, vendor, initiative, rota, and commitment sources directly. Activate on "ops calendar",
  "/ops-calendar", "what's coming up", "forward calendar", "renewals due", "prep for the board
  meeting". Produces a report in the configured output_dir. Live Google Calendar sync is a future addition.
---

# ops-calendar

The "what is coming and what does it need from me" view. One report to
`<output_dir>/ops-calendar-<date>.md`.

## Does / does not

**Does:** merge the event, vendor, initiative, rota, and commitment sources into
one dated forward view; surface decision deadlines and collisions; build prep
checklists.

**Does not:** read or write a real calendar (roadmap), book anything, or send
reminders.

## Definition of done

- [ ] Forward calendar table over the horizon: date, event, type, owner, what Helm must prepare — sorted by date.
- [ ] Decision-window table: every deadline that precedes an event, with the recommendation on file and the cost of missing it.
- [ ] Collisions section: weeks where 2+ high-stakes items compete, with the call on what gets priority / delegated / slips.
- [ ] Prep checklist for the next 2-3 highest-stakes events.
- [ ] Report written to `<output_dir>/ops-calendar-<date>.md` using `templates/ops-calendar.md`.

## Data it reads

- `calendar.business-events` — the event list + prep notes
- `vendors.vendors` — `notice_deadline`, `auto_renew`, utilisation
- `initiatives` — launch commitments, go/no-go dates
- `incidents.oncall-rota` — rota handoffs, unassigned weeks
- `finops.commitments` — savings-plan / RI expiry + decision dates
- `security.posture` — compliance deadlines (in the mock data, SOC 2 remediation 2026-10-01; pen test)
- `quality.adr-log` — `decision_needed_by` on proposed ADRs
- `leads.profiles` — review-cycle timing if relevant

## Phases

### 0 — Horizon
Parse `$ARGUMENTS` for a day count. Default 90. Today is today (the config's `today`, or the real date).

### 1 — Merge into one timeline
Pull dated items from every source: business events, each vendor `notice_deadline`,
each initiative launch commitment and go/no-go, savings-plan `decision_due`,
unassigned rota weeks, compliance deadlines from `security.posture`, and
ADR `decision_needed_by` dates. Normalise to one row shape and sort by date. Tag each with a
type.

### 2 — Decision windows
A decision window is any deadline that comes *before* the thing it governs and
where inaction has a cost. For each: the date, the decision, the recommendation
already on file (from the source), and what missing it costs — especially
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
Put the `Config:` line under the title. Save to `<output_dir>/ops-calendar-<date>.md`. End with the single most
time-sensitive decision and its deadline.

## House rules

- An `auto_renew: true` vendor inside its notice window is always a decision window — list it even if the likely answer is "just renew".
- A collision is only worth flagging if the items genuinely compete for the same time or people. Don't manufacture them.
- Dates drive everything. If a source date is ambiguous, say so rather than guessing.
