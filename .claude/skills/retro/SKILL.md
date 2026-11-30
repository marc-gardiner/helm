---
name: retro
argument-hint: "[sprint <id> | initiative <id> | quarter <q> | milestone <id>]"
description: >
  Run a data-grounded project retrospective on completed work: reconstruct what actually happened
  from the metrics and history, separate what went well and badly with root causes (blameless),
  extract the learnings, and — mandatory — check whether the previous retro's action items actually
  landed. Ends with checkable action items and hand-offs to risk-scan, coaching, and okr-review.
  Reads the metrics, initiative, incident, and prior-retro sources directly. Activate on "retro",
  "/retro", "retrospective", "run a retro on <sprint/initiative>", "what did we learn from", "post-
  project review". Produces a report in the configured output_dir.
---

# retro

A retrospective that starts from the record, not from memory, and always closes
the loop on the last one. Saved to `<output_dir>/retro-<scope>-<date>.md`.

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
- [ ] Report written to `<output_dir>/retro-<scope>-<date>.md` using `templates/retro.md`.

## Data it reads

- `metrics.*` + `quality.adr-log` + `quality.quality-signals` + `quality.shift-left` + `quality.tech-debt` — the metric window for the scope
- `initiatives` — milestone original vs current dates, blockers
- `incidents.postmortems` + `incidents.oncall-rota` — incidents in the window (referenced, not re-postmortemed)
- `retros` — the previous retro at the same or broader scope, for the continuity check
- `org` — sprint calendar, to resolve the window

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

### 5 — New actions
Each action: owner, due date, and the checkable signal — name the skill or metric
that will confirm it at the next retro (so the next continuity check is trivial).

### 6 — Feeds forward
List what should leave the retro: a new risk for `risk-scan`, a coaching thread for
`one-on-one-kit`, an OKR confidence change for `okr-review`.

### 7 — Write the report
Put the `Config:` line under the title, then the report. Save to `<output_dir>/retro-<scope>-<date>.md`. End with the single most important
learning and the one action that matters most.

## House rules

- Data first, opinions second. If the team's memory disagrees with the metrics, note both.
- The continuity table is not optional. Repeated "not landed" on the same action is itself the finding.
- Every new action names how it gets verified next time. Unverifiable actions do not go on the list.
- Keep it blameless. The point is a better system, not a responsible party.
