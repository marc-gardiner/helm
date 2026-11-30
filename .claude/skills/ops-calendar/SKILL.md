---
name: ops-calendar
argument-hint: "[horizon-days]"
description: >
  Build the department's forward operating calendar: a consolidated 90-day view of governance,
  planning, financial, delivery, people, and vendor events, real meetings, TODO due dates, the
  freeze and leave, credential expiry (API tokens, certificates, keys) and people dates; the decision
  windows that close before their date (vendor renewals inside notice, savings-plan expiry, launch
  go/no-go); collisions where high-stakes items compete for the same week; a prep checklist for the
  next few; and a weekly shout-out draft for work anniversaries and birthdays (opt-out respected,
  never posted). Activate on "ops calendar", "/ops-calendar", "what's coming up", "forward
  calendar", "renewals due", "what expires soon", "token expiry", "anniversaries", "shout-outs",
  "prep for the board meeting". Produces a report in the configured output_dir.
---

# ops-calendar

The "what is coming and what does it need from me" view. One report to
`<output_dir>/ops-calendar-<date>.md`, plus the shout-out draft
`<output_dir>/shout-outs-<date>.md` when the window has people dates.

## Does / does not

**Does:** merge the event, vendor, initiative, rota, commitment, calendar,
credential, leave and people-date sources into one dated forward view; surface
decision deadlines and collisions; build prep checklists; draft shout-outs.

**Does not:** write to a calendar, book anything, send reminders, or post a
shout-out. The shout-out is a draft file for Marc; nothing leaves the machine.

## Definition of done

- [ ] Opens with `templates/_header.md` (Config, As of, Tier, Sources, Summary). The tier is private whenever `commitments.todo`, `people.dates` or `people.leave` was read.
- [ ] Forward calendar table over the horizon: date, event, type, owner, what Helm must prepare — sorted by date, built from `scripts/ops-dates.py`.
- [ ] Decision-window table: every deadline that precedes an event, with the recommendation on file and the cost of missing it.
- [ ] **Credentials expiring** in the window: id, system, kind, owner team, days left, a rotate-by date.
- [ ] **Commitments due**: open TODO items with a due date in the window, each with its source line.
- [ ] **People dates**: counts of work anniversaries and birthdays, and the path of the shout-out draft. Opted-out people appear nowhere — not in the report, not in the draft.
- [ ] Collisions section: weeks where 2+ high-stakes items compete, with the call on what gets priority / delegated / slips.
- [ ] Prep checklist for the next 2-3 highest-stakes events.
- [ ] Ends with the Figures table; `claims-check.py` and `drift-check.py` pass.
- [ ] Report written to `<output_dir>/ops-calendar-<date>.md` using `templates/ops-calendar.md`.

## Data it reads

- `calendar.business-events` — the event list + prep notes, including the release freeze (one multi-day event)
- `calendar.events` — real meetings: the one-off meetings with others in the window
- `vendors.vendors` — `notice_deadline`, `auto_renew`, utilisation
- `initiatives` — launch commitments, go/no-go dates, milestone due dates
- `incidents.oncall-rota` — rota handoffs, unassigned weeks
- `finops.commitments` — savings-plan / RI expiry + decision dates
- `security.posture` — compliance deadlines (in the mock data, SOC 2 remediation 2026-10-01; pen test)
- `quality.adr-log` — `decision_needed_by` on proposed ADRs
- `leads.profiles` — review-cycle timing if relevant
- `credentials.expiry` — API tokens, certificates and keys that expire, with the owner team
- `commitments.todo` — due dates of open TODO items
- `people.leave` — leave periods (the release freeze itself is an event in `calendar.business-events`)
- `people.dates` — work anniversaries and birthdays for the shout-out draft; `opt_out` respected

## Phases

### 0 — Horizon
Parse `$ARGUMENTS` for a day count. Default 90. Today is today (the config's `today`, or the real date).

### 1 — Merge into one timeline
Run `python scripts/ops-dates.py --horizon <N> --json` (add `--config` if one is in
force). It merges every structured date: business events, vendor notice deadlines,
savings-plan `decision_due`, proposed-ADR `decision_needed_by`, initiative launch and
milestone dates, unassigned rota weeks, one-off meetings from the calendar,
credential expiry, TODO due dates, leave and the freeze, and people dates (with
opt-outs already removed). A vendor or initiative item that lands on the same day
as a business event about it is merged into that event. Add the dates held only in
free text yourself — compliance deadlines from `security.posture` — and say which
source each came from. Every count in the report comes from the script's facts.

### 2 — Decision windows
A decision window is any deadline that comes *before* the thing it governs and
where inaction has a cost. For each: the date, the decision, the recommendation
already on file (from the source), and what missing it costs — especially
`auto_renew: true` vendors, where silence is a decision.

### 3 — Credentials and commitments
List every credential expiring in the window (in the mock data, a payment-gateway
API token) with days left and a rotate-by date two weeks before expiry, owned by
its team. List the TODO items due in the window with their source lines; a due
date that clashes with a decision window is worth one line in Collisions.

### 4 — People dates and the shout-out draft
Run `python scripts/ops-dates.py --horizon <N> --shout-outs` and save its output,
as it is, to `<output_dir>/shout-outs-<date>.md`. That file is the only place
shout-outs go: a **draft**, never posted, sent or put on a calendar. In the report,
give only the counts and the file path. Never name, count by name or hint at a
person who opted out; the script leaves them out and so does the report.

### 5 — Collisions
Group the timeline by week. Any week with 2+ items of type governance / planning /
financial / delivery, or a vendor deadline landing on a planning or financial
week, is a collision. For each: name the week, the clashing items, and the call —
what Marc does first, what a lead takes, what can slip.

### 6 — Prep checklists
For the next 2-3 highest-stakes events (board meeting, launch go/no-go, budget
deadline, planning kickoff — whichever are in range), a checklist from the
`prep` notes plus what the other skills would supply (e.g. "board pack — run
exec-brief --audience board").

### 7 — Write the report
Open with `templates/_header.md` (Config, As of, Tier, Sources, Summary). Save to
`<output_dir>/ops-calendar-<date>.md`. End with the single most time-sensitive
decision and its deadline, then the Figures table, each Check
`python scripts/ops-dates.py --horizon <N> --fact <id>`. Run
`python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>`.

## House rules

- An `auto_renew: true` vendor inside its notice window is always a decision window — list it even if the likely answer is "just renew".
- A collision is only worth flagging if the items genuinely compete for the same time or people. Don't manufacture them.
- Dates drive everything. If a source date is ambiguous, say so rather than guessing.
- Opt-out is absolute: an opted-out person is left out of every shout-out, birthday and anniversary alike, and the report never says who opted out.
- A shout-out is a draft file only. Helm never posts, sends or schedules it.
- A key set to `none` is written as "no data for <key>" and its rows are skipped (no credentials table without `credentials.expiry`, no shout-outs without `people.dates`).
