# Meeting digest — {meeting title} — {meeting date}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: private
Sources: `meetings.transcripts`, `commitments.todo`, {other keys read}

## Summary
- **Main finding:** {the decision or change that matters most, with its line}
- **Headline numbers:** {decisions, actions, dates that disagree with the TODO list — each in the Figures table}
- **Decisions asked for:** {Marc — apply the proposed edits below, or "none"}
- **Open questions:** {question, who can answer — or "none"}

Transcript: {transcript file} · {n} lines · attendees {ids}

## Facts

New facts only: things the TODO list, the 1:1 files and the decision records don't already say. Every row cites its line.

| Line | Time | Fact |
|---|---|---|
| {NNN} | {hh:mm:ss} | {the fact, in plain words} |

## Decisions

| Line | Decision | Who decided |
|---|---|---|
| {NNN} | {what was decided, including any trigger or fallback} | {id} |

## Actions

| Line | Owner | Action | By when |
|---|---|---|---|
| {NNN} | {id} | {the action} | {date, or "not stated"} |

## Proposed edits

Marc applies these; the digest changes nothing. One row per edit.

| # | Target file | Section | Line to add or change | Because (line) |
|---|---|---|---|---|
| 1 | {e.g. todo.md:12} | {section} | {the exact line} | {NNN} |

## Open questions

- {what the meeting left open, who can answer} (line {NNN})

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| digest.{stem}.decisions | Decisions in the transcript | {n} | `meetings.transcripts` | `python scripts/transcript-digest.py --transcript {stem} --fact digest.{stem}.decisions` |
