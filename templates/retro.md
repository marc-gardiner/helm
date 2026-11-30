# Retro — {scope} — {date}

Config: {config}

Scope: {sprint / initiative / milestone / quarter}. Facilitator: {name}.
Data window: {dates / sprints}.

## What the data says happened

{Before opinions — the record. Planned vs delivered, dates vs actuals, the metric
moves over the window, decisions made and how they turned out. Two or three
sentences plus a small table.}

| Signal | Start | End | Read |
|---|---|---|---|
| {e.g. say/do} | {x} | {y} | {what it means} |

## Went well

- {Specific, repeatable. "X worked because Y" — so it can be kept deliberately.}

## Went badly

- {Specific. The situation, not the person. What it cost.}

## Root causes

{For the two or three that matter, a short why-chain to a systemic cause. Blameless
— systems and gaps, not individuals.}

## Learned

- {The insight that changes how the next one is run.}

## Continuity — did we action the last retro?

| Prior action | Owner | Landed? | Evidence |
|---|---|---|---|
| {from the previous retro} | {name} | yes / partial / no | {the metric or artefact that shows it} |

> A retro that does not check the last one's actions is theatre. This table is mandatory.

## Actions

| # | Action | Owner | Due | Checkable by |
|---|--------|-------|-----|--------------|
| A1 | {specific} | {name} | {date} | {which skill / metric will confirm it next time} |

## Feeds forward

{Anything here that should become a risk (→ risk-scan), a coaching thread
(→ one-on-one-kit), or an OKR adjustment (→ okr-review).}

---

## Timeline mode only

> `retro timeline <transcript|chat-export>`. These sections replace "What the data
> says happened", "Went well" and "Went badly"; Continuity, Actions and Feeds forward
> stay. The report opens with `templates/_header.md`, not the `Config:` line above.
> Delete this note.

## Timeline

| Time | Event | Category | Source |
|---|---|---|---|
| {hh:mm as the source states it} | {what happened: role or system, neutral words} | {people / process / technology} | `{file}:{line}` |

> Every row cites at least one `<file>:<line>` (the `NNN` utterance number in a
> transcript, the file line in a chat export). `python scripts/timeline-check.py
> <report>` must pass. No row without a citation.

## Findings

| Category | Finding | Went | Seen coming? | Earlier signal |
|---|---|---|---|---|
| {people / process / technology} | {situation, not person} | {well / badly} | {yes / partly / no} | {the earlier review action, alert or metric — cited} |
