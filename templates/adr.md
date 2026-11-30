# {ADR-id} — {title}

Config: {config} · As of: {YYYY-MM-DD} · Tier: {tier}
Sources: {`key`, ...}

- **Status:** proposed | accepted | superseded | deprecated
- **Date:** {YYYY-MM-DD}
- **Proposed by:** {name}
- **Teams affected:** {squads}
- **Decision needed by:** {date, if proposed}

## Context

{What forces are in play — technical, business, timeline. What triggered this
decision now. Keep it to the facts a reader needs; link the incident, initiative,
or metric that prompted it.}

## Options

### Option A — {name}
- **Pros:** {…}
- **Cons:** {…}
- **Cost / effort:** {…}

### Option B — {name}
- **Pros:** {…}
- **Cons:** {…}
- **Cost / effort:** {…}

## Decision

{The chosen option, in one or two sentences. Who owns the rollout.}

## Consequences

- {What becomes easier}
- {What becomes harder}
- {What has to change as a result — migrations, other ADRs, vendor decisions}

## Shift-left gate

{If this decision changes how a squad builds or releases, what quality gate does it
add or require? e.g., in the mock data, "checkout-ui must have contract tests against
payment-intents before the milestone is 'done'."}

## Principles check

> Required in every draft (architecture-decision `draft`, project-charter). One row
> per principle the decision touches. The **Breaks** line lists every `breaks` row
> (or "none") and always includes a break the `decisions` record logs. Answer every
> initiative test. Then run `python scripts/principles-gate.py <draft>`. Delete this note.

| Principle | Stance | Why |
|---|---|---|
| {P-id} | {upholds / breaks / n/a} | {one line} |

- **Decision record:** {DEC-id or NOI-id, or "none"}
- **Breaks:** {P-ids, and what the principle asks for in that case — e.g. a logged exception with an owner and an end date; or "none"}
- **T1 — key result moved:** {which key result, by how much, how we'll know within one quarter}
- **T2 — stop or defer:** {what we stop doing, or defer, to make room}
