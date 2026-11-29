# {INC-id} — {short title}

Config: {config}

- **Squad:** {squad}
- **Severity:** {SEV-1 | SEV-2 | SEV-3}
- **Date:** {YYYY-MM-DD}
- **Detected:** {timestamp} ({how — alert / report / …})
- **Resolved:** {timestamp}
- **Duration:** {Xh Ym}
- **Runbook:** {link, or "none — action item below to write one"}
- **Follow-up review:** {date — must be scheduled before this doc is closed}

## Customer impact
{Who, how many, how long, what they experienced. State explicitly if there was
data loss or financial impact, even if the answer is "none".}

## Timeline
- {time} — {event}

## Root cause (5 whys)
1. {symptom} — because {cause}
2. … — because …
3. … — because …
4. … — because …
5. {root} — because {the thing that, if fixed, prevents the class}

## Contributing factors
- {conditions that made it worse or slower to detect / resolve}

## Action items
| # | Action | Owner | Due | Status |
|---|--------|-------|-----|--------|
| 1 | {specific, verifiable} | {name} | {date} | Open |

> Every action item has a named owner and a date. "The team" is not an owner.

## Follow-up review notes ({date})
{Appended when the review is held. Confirm each action shipped and was verified.
Only then is the incident closed.}
