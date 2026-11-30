# Evidence pack — {person-id} — {period label, e.g. mid-year review}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: private
Sources: {`key`, `key`, ... — every key evidence-pack.py read}

> Evidence only, for Marc to write the review from. This pack has no field for a
> judgement of the person and never gets one: no level call, no number for the
> person, no review prose. `python scripts/evidence-pack.py --check <pack>` fails
> on that language. Delete this note.

## Summary
- **Main finding:** {where the evidence is thick and where it is thin, in one or two sentences; no judgement of the person}
- **Headline numbers:** {items gathered, items in the period, dimensions with a gap — each in the Figures table}
- **Decisions asked for:** none (Marc writes the review)
- **Open questions:** {what Marc could ask the person or their lead to fill a gap — or "none"}

Review period: {YYYY-MM-DD} to {YYYY-MM-DD}
Ladder: {`career.lead-ladder` | `career.engineer-ladder`} · Current level: {TLn | En} (`{career.lead-levels | career.engineers}`)

## Evidence by dimension

{One `###` section per ladder dimension, by its exact heading name, in ladder
order — every dimension, even one with no rows. Under each, the ladder's text at
the person's current level, then the rows. Each row is one item from
`python scripts/evidence-pack.py <person> --since <start>`: its Date and Ref
exactly as the script gives them, the Source key and citation. The Evidence cell
says what happened, in plain words, without judging it. An item may sit under
two dimensions.}

### {Dimension}
Ladder ({level}): {the ladder's text for this dimension at the current level}

| Date | Evidence | Ref | Source |
|---|---|---|---|
| {YYYY-MM-DD} | {what the record shows, plain and neutral} | {ref} | `{source.key}` {file:line or record id} |

## Gaps

{Every dimension with no evidence dated inside the period. "no evidence" when
the dimension has no rows; "older" when its only rows predate the period. Name
where evidence could come from; don't guess what it would show.}

| Dimension | Gap | Where Marc could look |
|---|---|---|
| {Dimension} | {no evidence in the period / only older evidence (before YYYY-MM-DD)} | {a source, a person to ask, a meeting} |

## Not placed

{Gathered in-period items that don't bear on any dimension (a leave cover
question, a scheduling topic). Listed so nothing is dropped silently.}

| Date | Item | Ref | Source |
|---|---|---|---|
| {YYYY-MM-DD} | {item} | {ref} | `{source.key}` {citation} |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| evidence.{person}.{since}.items | Items gathered | {n} | {keys} | `python scripts/evidence-pack.py {person} --since {since} --fact evidence.{person}.{since}.items` |
| evidence.{person}.{since}.in-period | Items in the review period | {n} | {keys} | `python scripts/evidence-pack.py {person} --since {since} --fact evidence.{person}.{since}.in-period` |
| evidence.{person}.{since}.gaps | Dimensions with no evidence in the period | {n} | {ladder key} | `python scripts/evidence-pack.py --check {pack path} --fact evidence.{person}.{since}.gaps` |
