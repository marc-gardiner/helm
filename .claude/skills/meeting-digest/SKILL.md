---
name: meeting-digest
argument-hint: "[transcript name or date]"
description: >
  Digest one meeting transcript or notes file: the new facts it holds, each with its line reference;
  the decisions made; the actions with owners and dates; dates that disagree with the TODO list; and
  proposed edits to the TODO list, the 1:1 files and the decision records (target file, section, line
  to add) for Marc to apply. Changes nothing itself. Activate on "meeting digest", "/meeting-digest",
  "digest this meeting", "what came out of the <meeting>", "summarise the transcript", "actions from
  the sync", "what do I need to update after that meeting". Produces a report in the configured output_dir.
---

# meeting-digest

Turns a transcript into the few things that change Marc's records. One report to
`<output_dir>/meeting-digest-<meeting-date>-<slug>.md`, using `templates/meeting-digest.md`.

## Does / does not

**Does:** read one transcript (numbered lines), pull out facts, decisions and
actions with their line references, compare the dates in it with the TODO list,
and propose the exact edits to the TODO list, the 1:1 files and the decision records.

**Does not:** edit the TODO list, a 1:1 file, a decision record or anything else.
The only file it writes is the report. It never sends the digest to attendees.

## Definition of done

- [ ] Opens with `templates/_header.md` (Config, As of, **Tier: private** — transcripts are private — Sources, Summary).
- [ ] **Facts**: only new facts, each citing the transcript line (`NNN`) it rests on. No line, no fact.
- [ ] **Decisions**: every line the script marks as a decision, with who decided.
- [ ] **Actions**: owner, action, by when (or "not stated"), and the line.
- [ ] **Dates that disagree** with an open TODO item are flagged, with both dates and both sources (in the mock data, `T-004`'s due date vs line 18 of the 2026-08-31 transcript).
- [ ] **Proposed edits**: target file (with line where it exists), section, the line to add or change, and the transcript line that justifies it. Proposed only.
- [ ] Open questions the meeting left open.
- [ ] Ends with the Figures table; `claims-check.py` and `drift-check.py` pass.
- [ ] Nothing is written outside the report.

## Data it reads

- `meetings.transcripts` — the transcript: header (date, title, attendees, noted facts) and numbered lines
- `commitments.todo` — open items and their due dates, to find dates that disagree and the item an edit targets
- `people.one-on-ones` — which 1:1 file an action or topic belongs in, and its open topics and follow-ups (never the log, performance or framework notes)
- `decisions` — whether a decision is already recorded, and the record shape a new one takes

## Phases

### 0 — Which transcript
`$ARGUMENTS` is a transcript name, stem or date (e.g., in the mock data, `2026-08-31`).
None → the latest. `python scripts/transcript-digest.py --list` shows them.

### 1 — Run the script
`python scripts/transcript-digest.py --transcript <name> --json`. It returns the
numbered lines, the header's noted facts, the decision lines ("Decision:"), the
action lines ("Action on me:" / "Action for <id>:") with owner and date, every
deadline date, and each open TODO item whose title best matches a deadline but
whose due date differs. All counts in the report come from its facts. It refuses
a transcript that numbers two lines the same (a restarted recording): say so and
stop, never renumber. A header fact citing a line the transcript doesn't have is
left out (`uncited_facts`): don't use it.

### 2 — Facts
Read the lines. Keep a fact only if it is new: not already the due date of a TODO
item, an open topic or follow-up in a 1:1 file, or a recorded decision. Write each
in plain words with its line number and time. Use
`python scripts/transcript-digest.py --transcript <name> --line <N>` to re-read any
line you cite. Speakers appear as ids.

### 3 — Decisions and actions
Every decision line, with the trigger or fallback it states. Every action line with
its owner and date. A commitment said without the word "Action" (e.g., "I'll rank
it before next week") goes under Facts, not Actions, with its line.

### 4 — Dates that disagree
For each disagreement the script lists, read the line and the TODO item: is it the
same commitment? If yes, flag it — "line 18 says 2026-09-23; `T-004` (todo.md:12)
is due 2026-09-30" — and propose the edit. If not, drop it and say why in one line.

### 5 — Proposed edits
One row per edit: the target (a TODO item's `source`, a 1:1 file and its section —
Open topics or Follow-ups —, or a new decision record), the exact line to add or
change, and the transcript line behind it. Actions for a person with a 1:1 file go
to that file's Follow-ups. A decision not yet in `decisions` becomes a proposed
record (title, question, decision, measure, open). Marc applies them; the skill
does not.

### 6 — Write the report
Fill `templates/meeting-digest.md`. Save to
`<output_dir>/meeting-digest-<date>-<slug>.md` — the only file written. End with
the Figures table, each Check `python scripts/transcript-digest.py --transcript <stem> --fact <id>`,
then run `python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>`.

## House rules

- Every fact, decision and action cites a transcript line. No line, no claim.
- Propose, never apply: the TODO list, 1:1 files and decision records are Marc's. The report is the only output.
- A transcript is private: the digest is Tier: private and never goes to the attendees as-is.
- A date in a transcript that disagrees with the TODO list is always flagged, even when the transcript is probably right.
- Don't summarise the meeting line by line. The digest is what changes Marc's records, not minutes.
