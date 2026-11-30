# Ops calendar — as of {date} — horizon {N} days

Config: {config} · As of: {date} · Tier: {strictest tier of the keys read}
Sources: {`key`, `key`, ...}

## Summary
- **Main finding:** {the most time-sensitive decision and its deadline}
- **Headline numbers:** {figure — value (`source.key`), each in the Figures table}
- **Decisions asked for:** {decision, who decides, by when — or "none"}
- **Open questions:** {question, who can answer — or "none"}

## Forward calendar

| Date | Event | Type | Owner | What Helm must prepare |
|---|---|---|---|---|
| {YYYY-MM-DD} | {event} | governance / planning / financial / delivery / people / vendor / credential / commitment / leave / meeting | {name or team} | {the deliverable or decision} |

## Decision windows (act before the date)

| By | Decision | Recommendation on file | Cost of missing it |
|---|---|---|---|
| {date} | {e.g., in the mock data, Datawatch seat count} | {e.g., cut to 120 seats} | {e.g., auto-renews at 250, +$60k/yr} |

## Credentials expiring

| Expires | Id | System | Kind | Owner team | Days left | Rotate by |
|---|---|---|---|---|---|---|
| {date} | {id} | {system} | {api-token / certificate / key} | {team} | {n} | {date, two weeks before} |

## Commitments due

| Due | Item | Source |
|---|---|---|
| {date} | {TODO item id and title} | {file:line} |

## People dates

{Count of work anniversaries and birthdays in the window, and the path of the
shout-out draft (`<output_dir>/shout-outs-<date>.md`). The draft is a file only:
never posted or sent. People who opted out are not named here or in the draft.}

## Collisions

{Where two or more high-stakes items land in the same week and compete for the
same prep time or the same people. Name the week, the clashing items, and the
call — what gets done first, what gets delegated, what slips.}

## Prep checklist — next {2–3} highest-stakes events

### {event} — {date}
- [ ] {task} — {owner}
- [ ] {task} — {owner}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| {ops.fact.<w>} | {what it counts} | {value} | `{source.key}` | `python scripts/ops-dates.py --fact {id}` |
