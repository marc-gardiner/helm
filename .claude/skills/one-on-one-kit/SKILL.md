---
name: one-on-one-kit
argument-hint: "[lead-id|all] [--feedback]"
description: >
  Build a team lead's 1:1 kit: their profile pulled forward, a fortnightly 1:1 agenda seeded with
  2-3 specific talking points from this period's squad data, a coaching framework for their active
  growth area, and (with --feedback) a growth-feedback draft in SBI form. Reads the lead profiles
  and squad metrics directly. Activate on "1:1 kit", "/one-on-one-kit", "prep my 1:1 with <lead>",
  "coaching agenda", "growth feedback for <lead>", "1-1 prep". Produces a report in the configured output_dir.
---

# one-on-one-kit

Everything Marc needs for a lead's next 1:1, on one page, grounded in what actually
happened this fortnight. Saved to `<output_dir>/1-1-<lead>-<date>.md`.

## Does / does not

**Does:** read the lead's profile and their squad's current metrics / incidents /
initiative stakes; produce an agenda, a coaching framework, and optionally a
feedback draft.

**Does not:** invent history not in the sources, write the lead's performance
review (that is a separate future skill), or send anything.

## Definition of done

- [ ] Lead profile summarised: tenure, cadence, strengths, growth areas, active coaching thread, last review.
- [ ] 1:1 agenda from `templates/one-on-one-agenda.md`, with 2-3 talking points each tied to a specific metric / incident / initiative from this period.
- [ ] Coaching framework from `templates/coaching-framework.md` for the active growth area, including Marc's part and a 2-week experiment.
- [ ] With `--feedback`: an SBI (Situation-Behaviour-Impact) draft for one piece of growth feedback.
- [ ] Report written to `<output_dir>/1-1-<lead>-<date>.md` (one file per lead if `all`).

## Data it reads

- `leads.profiles` — the profile (frontmatter + body)
- `org` — which squad the lead runs
- `metrics.*` — that squad's slice, current + trend
- `incidents.postmortems` + `incidents.oncall-rota` — any incident owned by that squad
- `initiatives` — any milestone owned by that squad

## Phases

### 0 — Which lead
Parse `$ARGUMENTS`. A lead id (e.g., in the mock data, `tomas-guerrero`) or a name → that lead.
`all` → every lead, one report each. No argument → ask which, or list the leads.

### 1 — Profile forward
Pull the frontmatter and body of the profile. State cadence and when the last 1:1
was (if tracked). Summarise strengths, growth areas, and the active coaching
thread with its current status.

### 2 — This fortnight's signals
From the squad's current-sprint metrics and any incidents / initiative milestones
they own, pick the 2-3 things most worth a conversation. For each: the observation,
the data point behind it, and — per the template — the *question to ask*, not the
statement to make. Prefer specifics (e.g., in the mock data, "say/do dropped to 81% and WIP hit 17")
over themes ("focus").

### 3 — Agenda
Fill `templates/one-on-one-agenda.md`. Their agenda first. Follow-ups from the
coaching thread. The talking points from phase 2. Growth/career only if there is
something real this fortnight.

### 4 — Coaching framework
Fill `templates/coaching-framework.md` for the active growth area. The experiment
must be small, specific, and testable in two weeks. Fill in Marc's part — the
support, forum, or modelling that makes it stick. Coaching that is all on the lead
usually fails.

### 5 — Feedback draft (if `--feedback`)
One piece of growth feedback in SBI form: the specific Situation, the observable
Behaviour, the Impact it had. Keep it to a paragraph Marc can say out loud.

### 6 — Write the report
Put the `Config:` line under the title, then save to `<output_dir>/1-1-<lead>-<date>.md`.

## House rules

- Talking points come from this period's data, not the profile's standing notes — the profile sets context, the data sets the agenda.
- One growth area per coaching thread. Do not pile on.
- Feedback is about behaviour and impact, never character.
