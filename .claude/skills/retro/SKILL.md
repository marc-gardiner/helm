---
name: retro
argument-hint: "[sprint <id> | initiative <id> | quarter <q> | milestone <id> | timeline <transcript|chat-export>]"
description: >
  Run a data-grounded project retrospective on completed work: reconstruct what actually happened
  from the metrics and history, separate what went well and badly with root causes (blameless),
  extract the learnings, and — mandatory — check whether the previous retro's action items actually
  landed. Ends with checkable action items and hand-offs to risk-scan, coaching, and okr-review.
  Timeline mode builds a sourced, blameless timeline from a meeting transcript or a chat export
  (every entry cites a line), sorts findings by people / process / technology and by "could we
  have seen it coming", and checks earlier review actions with `scripts/escalation-stats.py`.
  Reads the metrics, initiative, incident, review, transcript and prior-retro sources directly.
  Activate on "retro", "/retro", "retrospective", "run a retro on <sprint/initiative>", "what did
  we learn from", "post-project review", "timeline retro", "build a timeline from this
  transcript", "retro on this rollout", "what happened in this thread". Produces a report in the
  configured output_dir.
---

# retro

A retrospective that starts from the record, not from memory, and always closes
the loop on the last one. Saved to `<output_dir>/retro-<scope>-<date>.md`
(`<output_dir>/retro-timeline-<source>-<date>.md` in timeline mode).

## Does / does not

**Does:** reconstruct the timeline from data, facilitate well/badly/learned, trace
root causes, check prior actions, produce new ones.

**Does not:** assign blame, replace an incident post-mortem (that is
`incident-review`), or run the live session — it produces the pack Marc walks the
leads through.

## Definition of done

- [ ] "What the data says happened" section: planned vs delivered, dates vs actuals, the metric moves over the window, decisions and their outcomes — before any opinion.
- [ ] Went well / went badly, each item specific and repeatable/avoidable, framed as situation not person.
- [ ] Root causes for the 2–3 that matter, as short why-chains to a systemic cause.
- [ ] **Continuity table** — every action item from the previous retro in scope, marked landed / partial / not, with the evidence.
- [ ] New action items, each with an owner, a due date, and which skill or metric will confirm it next time.
- [ ] "Feeds forward" — items that should become a risk, a coaching thread, or an OKR change.
- [ ] Report opens with `templates/_header.md` (Config, As of, Tier, Sources) and the Summary block; any computed number is in a Figures table that passes `claims-check.py`.
- [ ] Report written to `<output_dir>/retro-<scope>-<date>.md` using `templates/retro.md`.

Timeline mode adds:

- [ ] A **Timeline** table (Time · Event · Category · Source) where every entry cites `<file>:<line>` in the transcript or chat export, and `python scripts/timeline-check.py <report>` passes.
- [ ] Findings sorted by **people / process / technology**, each marked **seen coming?** yes / partly / no, with the earlier signal that shows it.
- [ ] Blameless wording throughout: roles and systems in the timeline, never "X failed to".
- [ ] Actions with an owner (person id), a due date and a checkable signal.

## Data it reads

- `metrics.*` + `quality.adr-log` + `quality.quality-signals` + `quality.shift-left` + `quality.tech-debt` — the metric window for the scope
- `initiatives` — milestone original vs current dates, blockers
- `incidents.postmortems` + `incidents.oncall-rota` — incidents in the window (referenced, not re-postmortemed)
- `retros` — the previous retro at the same or broader scope, for the continuity check
- `org` — sprint calendar, to resolve the window
- `meetings.transcripts` — timeline mode: meeting transcripts with numbered lines
- `incidents.escalations` — timeline mode: the escalation behind an incident, for its times
- `incidents.reviews` — earlier PIR / RCA / retro actions, for the continuity check
- `work.tickets` — the ticket behind each review action (follow-through status)

`meetings.transcripts` is private-tier: a timeline built from a transcript is a
private report. A chat export pasted into `incidents.postmortems` keeps the
report internal.

## Phases

### 0 — Scope & window
Parse `$ARGUMENTS`: `sprint <id>`, `initiative <id>`, `quarter <q>`, or
`milestone <id>`. No argument → `sprint <id>` for the most recently completed sprint in
`org`. Resolve the date/sprint window from `org`. Find the most
recent prior retro at this scope or broader in `retros`; if the
rhythm says retros are fortnightly and one is missing in between, say so.

### 1 — Reconstruct what happened
From the data only: what was planned and what shipped, which dates moved and by how
much, how the key metrics moved across the window, what decisions were made and how
they played out. Put it in a short table + two or three sentences. No
interpretation yet.

### 2 — Well / badly
From the reconstruction, list what went well (specific enough to keep on purpose)
and what went badly (specific, with the cost). Situation, never person.

### 3 — Root causes
For the 2–3 that matter, a why-chain to a systemic cause. Blameless: "the QA seat
was empty" not "<name> let coverage slip".

### 4 — Continuity check (mandatory)
Open the previous retro. For every action item, pull the current data and decide:
landed, partial, or not — with the evidence. A retro that skips this is theatre.
Actions recorded in `incidents.reviews` (PIR / RCA / retro pages) get their status
from `python scripts/escalation-stats.py` (the Review actions table): done → landed,
open → partial, stale or never tracked → not. Cite the fact id
(`reviews.actions-stale-list`, ...) in the Figures table rather than recounting.

### 5 — New actions
Each action: owner, due date, and the checkable signal — name the skill or metric
that will confirm it at the next retro (so the next continuity check is trivial).

### 6 — Feeds forward
List what should leave the retro: a new risk for `risk-scan`, a coaching thread for
`one-on-one-kit`, an OKR confidence change for `okr-review`.

### 7 — Write the report
Open with `templates/_header.md` (Config, As of, Tier, Sources), then the Summary, then the report. Save to `<output_dir>/retro-<scope>-<date>.md`. End with the single most important
learning and the one action that matters most.

## Timeline mode

`timeline <source>` — `<source>` is a transcript in `meetings.transcripts` (by file
name or title) or a chat export: a file in `incidents.postmortems` that is a pasted
thread (e.g. an incident with no post-mortem), or a path the user gives. Phases T0–T6
replace phases 1–3; phases 4–7 then run as usual, scoped to the event.

### T0 — Find the source
Resolve the transcript or export. Note its date, who was there (ids), and whether it
is a transcript (cite the `NNN` utterance number) or an export (cite the file line).
Look up any escalation the event links to (`incidents.escalations` `linked`) for its
created / first-response / resolved times.

### T1 — Build the timeline
One row per thing that happened, in time order: **Time** (as the source states it),
**Event** (what happened, in neutral words: the role or system, not the person),
**Category** (people / process / technology), **Source** (`<file>:<line>` in
backticks; more than one when an entry rests on several lines). Only what the
source says — no inferred steps. A time from another source (an escalation's
`created`) goes in the findings with its key, not in the Timeline: every Timeline
row cites a line.

### T2 — Check every entry
Run `python scripts/timeline-check.py <report>` (add `--source <path>` for an export
outside the configured sources). Every row must cite a line that exists and whose
time matches. Fix or remove any row it fails; never leave an uncited entry.

### T3 — Findings by people / process / technology
For each category, what went well and what went badly, from the timeline only.
Blameless: "the rollout reached 50% with no automatic halt", not "<id> rolled it out".

### T4 — Could we have seen it coming?
For each finding that went badly: **yes** (an earlier signal said so — cite it),
**partly**, or **no**. The strongest evidence is an earlier review action that
named the gap and was never tracked or went stale (from
`python scripts/escalation-stats.py`, Review actions table). This is the bridge to
the continuity check.

### T5 — Actions
Each action: owner (person id), due date, checkable signal — the same rule as phase 5.
An action that repeats a never-tracked earlier action says so and gets a ticket draft.

### T6 — Feeds forward
As phase 6, plus `incident-review` when the event has no post-mortem.

## House rules

- Data first, opinions second. If the team's memory disagrees with the metrics, note both.
- The continuity table is not optional. Repeated "not landed" on the same action is itself the finding.
- Every new action names how it gets verified next time. Unverifiable actions do not go on the list.
- Keep it blameless. The point is a better system, not a responsible party.
- In timeline mode, an entry without a line citation does not go in the report.
