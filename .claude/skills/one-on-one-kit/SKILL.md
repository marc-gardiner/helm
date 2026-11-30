---
name: one-on-one-kit
argument-hint: "[lead-id|all|person-id] [--mode lead|manager|skip-level|peer] [--meeting \"name\"] [--feedback]"
description: >
  Build a 1:1 kit. For a team lead: their profile pulled forward, a fortnightly 1:1 agenda seeded with
  2-3 specific talking points from this period's squad data, a coaching framework for their active
  growth area, and (with --feedback) a growth-feedback draft in SBI form. Other modes: manager (upward
  1:1 — decisions to ask for, open topics, follow-ups), skip-level (an engineer two levels down), peer
  (a cross-functional partner), and meeting prep for a named group meeting (an agenda from the open
  TODO items that mention it). Every topic cites the source line it came from. Activate on "1:1 kit",
  "/one-on-one-kit", "prep my 1:1 with <person>", "coaching agenda", "growth feedback for <lead>",
  "1-1 prep", "prep my 1:1 with my manager", "skip-level prep", "peer 1:1", "prep the Platform sync",
  "agenda for <meeting>". Produces a report in the configured output_dir.
---

# one-on-one-kit

Everything Marc needs for his next 1:1 or group meeting, on one page, grounded in
what is actually open. Saved to `<output_dir>/1-1-<person>-<date>.md`, or
`<output_dir>/meeting-prep-<meeting-slug>-<date>.md` with `--meeting`.

## Does / does not

**Does:** read the person's open topics and follow-ups (never the whole meeting
log), the open TODO items that touch them or name the meeting, and — for a lead —
their profile and squad data; produce an agenda, a coaching framework, and
optionally a feedback draft.

**Does not:** invent history not in the sources, read or repeat performance or
career-framework notes (only `growth-plan` and `attrition-watch` do, at the
private tier), write anyone's review, or send anything.

## Modes

| Mode | Who | Picked by | Agenda built from |
|---|---|---|---|
| lead (default for a lead id) | a team lead | `leads.profiles` or `relationship: lead` | profile, squad data, open topics, follow-ups |
| manager | Marc's manager | `relationship: manager` or `--mode manager` | decisions to ask for, open topics, follow-ups both ways, TODO items for them |
| skip-level | an engineer two levels down | `relationship: skip` or `--mode skip-level` | their open topics, follow-ups Marc owes, their stated interests |
| peer | a cross-functional partner | `relationship: peer` or `--mode peer` | shared open topics, asks both ways, TODO items that name them |
| meeting prep | a named group meeting | `--meeting "<name>"` | open TODO items whose title names the meeting, and its next occurrence |

## Definition of done

- [ ] Opens with `templates/_header.md` (Config, As of, Tier, Sources, Summary). Any report that read `people.one-on-ones`, `commitments.todo` or `leads.profiles` is **Tier: private**.
- [ ] **Every agenda topic cites its source line** (`(source: <file>:<line>)`), taken from `scripts/agenda-items.py`. A topic with no source is left off.
- [ ] Lead mode: profile summarised (tenure, cadence, strengths, growth areas, active coaching thread, last review); 1:1 agenda from `templates/one-on-one-agenda.md` with 2-3 talking points each tied to a specific metric / incident / initiative from this period; coaching framework from `templates/coaching-framework.md` for the active growth area, including Marc's part and a 2-week experiment; with `--feedback`, an SBI draft.
- [ ] Manager mode: the decisions to ask for (each with its deadline), open topics, follow-ups split into "I owe" and "they owe".
- [ ] Skip-level mode: their agenda first, their open topics, what Marc owes them, their stated interests; nothing from performance or framework notes.
- [ ] Peer mode: shared open topics, what each side owes, what to agree.
- [ ] Meeting prep: the meeting's next occurrence (date, organizer, attendees), one agenda line per open TODO item that names it, each with the ask.
- [ ] Ends with the Figures table (topic counts from the script); `claims-check.py` and `drift-check.py` pass.
- [ ] Report written to `<output_dir>/1-1-<person>-<date>.md` (one file per lead if `all`) or `<output_dir>/meeting-prep-<slug>-<date>.md`.

## Data it reads

- `leads.profiles` — the profile (frontmatter + body), lead mode
- `org` — which squad the lead runs
- `metrics.*` — that squad's slice, current + trend
- `incidents.postmortems` + `incidents.oncall-rota` — any incident owned by that squad
- `initiatives` — any milestone owned by that squad
- `people.one-on-ones` — the person's open topics, follow-ups and stated interests (never the meeting log, performance or framework notes)
- `commitments.todo` — open TODO items that name the person, or whose title names the meeting
- `calendar.events` — the next occurrence of the named meeting (meeting prep)

## Phases

### 0 — Who, and which mode
Parse `$ARGUMENTS`. A lead id (e.g., in the mock data, `tomas-guerrero`) or a name → lead mode.
`all` → every lead, one report each. A person id with a 1:1 file → the mode from its
`relationship` (manager / lead / skip → skip-level / peer), unless `--mode` says otherwise.
`--meeting "<name>"` → meeting prep. No argument → run
`python scripts/agenda-items.py --list` and ask which.

### 1 — Pull the sourced topics
Run `python scripts/agenda-items.py --person <id> --json` (or `--meeting "<name>" --json`).
It returns only open topics, follow-ups, stated interests and open TODO items, each
with its source line; it never returns the meeting log, `performance_notes` or
`framework_notes`. Every agenda line below comes from this list and carries its
source. The topic counts in the Figures table come from its facts.

### 2 — Lead mode: profile forward and this fortnight's signals
Pull the frontmatter and body of the profile. State cadence and when the last 1:1
was (if tracked). Summarise strengths, growth areas, and the active coaching
thread with its current status. From the squad's current-sprint metrics and any
incidents / initiative milestones they own, pick the 2-3 things most worth a
conversation. For each: the observation, the data point behind it, and — per the
template — the *question to ask*, not the statement to make. Prefer specifics
(e.g., in the mock data, "say/do dropped to 81% and WIP hit 17") over themes ("focus").
Fill `templates/one-on-one-agenda.md`, then `templates/coaching-framework.md` for
the active growth area (small, specific, testable in two weeks; fill in Marc's
part). With `--feedback`, one SBI paragraph Marc can say out loud.

### 3 — Manager mode
Lead with the decisions to ask for: each open topic that asks for a decision, with
its deadline and what Marc recommends. Then the other open topics, then follow-ups
split into "I owe" (owner is Marc) and "they owe", then TODO items that name the
manager. End with the one decision that matters most this week.

### 4 — Skip-level mode
Their agenda first (left blank to ask). Then their open topics, what Marc owes them
(follow-ups he owns, with dates), and their stated interests as the growth question.
Do not bring their lead's view or any performance note into the room; if a topic is
really for the lead, say "take to <lead's squad> lead" instead.

### 5 — Peer mode
Shared open topics, what each side owes (follow-ups by owner), TODO items that name
them, and for each topic the thing to agree before leaving the room.

### 6 — Meeting prep
The next occurrence from `calendar.events` (date, organizer, attendee count). One
agenda line per open TODO item that names the meeting, each turned into an ask
("ask X where Y stands"). If nothing names the meeting, say so — the meeting may
not need Marc this week.

### 7 — Write the report
Open with `templates/_header.md` (Tier: private when any private key was read).
Save to the path above. End with the Figures table, each Check
`python scripts/agenda-items.py --person <id> --fact <id>` (or `--meeting`), then run
`python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>`.

## House rules

- Talking points come from this period's data and open items, not the profile's standing notes — the profile sets context, the data sets the agenda.
- Every topic cites its source line. No source, no topic.
- Open topics, not whole logs: the meeting log, performance notes and framework notes are never read here.
- Private stays private: an agenda built from 1:1 files or the TODO list is Tier: private and is never shared.
- One growth area per coaching thread. Do not pile on.
- Feedback is about behaviour and impact, never character.
