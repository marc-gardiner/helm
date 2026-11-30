# Weekly note to the leads — week of {YYYY-MM-DD}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: {internal | shareable — never private}
Sources: {`key`, `key`, ... — no private key}

> DRAFT for Marc to edit and send. Helm does not send it. One page at most.
> Teams and roles only ("Ledger lead"), never a person's name or id.
> Delete this note.

## Summary
- **Main finding:** {the one thing the leads must not miss this week}
- **Headline numbers:** {figure — value (`source.key`), each in the Figures table}
- **Decisions asked for:** {what the leads must decide or name, by when — or "none"}
- **Open questions:** {question, who can answer — or "none"}

## Headline
{One line.}

## Decisions made
- {decision} — {what changes for the leads} ({record id})

## What I need from you
| Who | What | By |
|---|---|---|
| {Squad lead / all leads} | {the ask} | {date} |

## Coming up (next 14 days)
| Date | What | Type |
|---|---|---|
| {date} | {item, from `scripts/ops-dates.py --max-tier internal --horizon 14`} | {type} |

## FYI
- {one line each; at most three}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| leads.asks.14d | Asks of the leads in the next 14 days | {n} | {keys} | `python scripts/leads-note-inputs.py --fact leads.asks.14d` |
