---
name: architecture-decision
argument-hint: "review | reconcile | draft <slug|DEC-id|NOI-id> | gate <initiative>"
description: >
  Support multi-team architecture decisions. review = audit the ADR log for overdue decisions,
  stale/uncovered areas, and enforcement gaps. draft <slug> = write a structured ADR for a named
  decision from the log or a fresh one, with options, consequences, and a shift-left quality gate.
  gate <initiative> = produce the pre-sprint shift-left checklist for an initiative's milestones.
  reconcile = check every in-flight decision record and notice of intent against ticket and PR
  activity, flag the stale ones, and draft owner/status page edits (drafts only). Every draft
  passes the principles gate: it names any principle it breaks and answers the initiative tests.
  Reads the ADR log, decision log, principles, tickets, initiatives, and shift-left sources
  directly. Activate on "architecture decision", "/architecture-decision", "ADR review", "draft an
  ADR", "what architecture decisions are pending", "shift-left gate for <initiative>", "reconcile
  the decision log", "which notices of intent are stale", "principles gate". Produces a report or
  ADR in the configured output_dir.
---

# architecture-decision

Keeps cross-team technical decisions moving and connects them to a quality gate.
Output to `<output_dir>`.

## Does / does not

**Does:** audit the decision log, reconcile decision records and notices of intent
against ticket activity, draft ADRs in the house template with the principles gate,
and generate pre-sprint shift-left checklists.

**Does not:** make the decision. It frames options and consequences; Marc and the
leads choose. It never edits a decision page, ticket or PR: owner and status changes
are **drafts** in the report, for Marc to apply.

## Modes & definition of done

### `review` (default)
- [ ] Overdue decisions: every `status: proposed` ADR past or near its `decision_needed_by`, with what it blocks.
- [ ] Enforcement gaps: accepted ADRs that are not consistently followed (cross-reference `quality.shift-left` and squad practice).
- [ ] Coverage gaps: from the log's `coverage_gaps` plus your own read — live technical situations with no ADR.
- [ ] A chase list: decision, owner to drive it, by when.
- [ ] Report → `<output_dir>/adr-review-<date>.md`.

### `reconcile`
- [ ] Header from `templates/_header.md` (Tier: internal) and the Summary block.
- [ ] Every in-flight record in `decisions` (status `proposed`: notices of intent and undecided records) with its linked tickets and PRs, their status, the last activity date (ticket or PR) and the days since, from `python scripts/decision-status.py`.
- [ ] Every in-flight record idle 90+ days, or with no linked ticket or PR, flagged **stale** (in the mock data, NOI-003: last activity 2026-05-12, 112 days).
- [ ] A **PR links** table: every PR link in the log (decided records too), whether the PR exists, is merged, and is released, with the date, from `code.pull-requests`. A link the source does not hold is "not found" (a wrong number, or a repo the source does not cover): never guess its state. With `code.pull-requests` none, write "no data for code.pull-requests" for each link.
- [ ] Decided records that break a principle listed, with whether the record shows the exception the principle asks for (in the mock data, DEC-004 breaks P3).
- [ ] A **Draft page edits** table: record, field (owner / status / activity note / open question), current value, proposed value, why. Drafts only, marked "not applied".
- [ ] Figures table; `python scripts/claims-check.py` and `python scripts/drift-check.py` pass on the report.
- [ ] Report → `<output_dir>/decision-reconcile-<date>.md`.

### `draft <slug|DEC-id|NOI-id>`
- [ ] An ADR from `templates/adr.md`: context, 2+ options with pros/cons/cost, a recommended decision, consequences, and a shift-left gate.
- [ ] If the slug matches a `proposed` ADR in the log, build on its summary and `consequences`. If it is a `decisions` id, build on that record (question, options, decision, measure, open) and put the id in the title and on the `**Decision record:**` line.
- [ ] A **Principles check** section: each principle the draft touches with its stance (upholds / breaks / n/a) and why; a `**Breaks:**` line naming every principle it breaks (or "none"), always including any break the `decisions` record already logs; and an answer to each initiative test (T1, T2 in the mock data). A break says what the principle asks for in that case (e.g., P3: a logged exception with an owner and an end date).
- [ ] `python scripts/principles-gate.py <draft>` passes. If it fails, fix the draft; never drop a break to make it pass. If it prints "no data for decisions", the logged-break check was not run: say so in the report.
- [ ] ADR → `<output_dir>/adr-<slug>-<date>.md`.

### `gate <initiative>`
- [ ] For each milestone in the initiative, the pre-sprint shift-left checklist: acceptance criteria defined, QA in kickoff, test plan, contract tests for any cross-squad API, quality gate on merge, definition of done.
- [ ] Per milestone, the one gate most likely to be skipped given the owning squad's `quality.shift-left` posture.
- [ ] Checklist → `<output_dir>/shift-left-gate-<initiative>-<date>.md`.

## Data it reads

- `quality.adr-log` — the decision log, statuses, `decision_needed_by`, `blocks`, `coverage_gaps`
- `decisions` — decision records and notices of intent: status, owner, linked tickets and PRs, the principles each upholds or breaks
- `work.tickets` — the status and last activity (`updated`) of each ticket a decision record links
- `code.pull-requests` — the state (open / merged / released / reverted) and last activity of each PR a decision record links
- `principles` — the engineering principles and the initiative tests every draft is gated on
- `quality.shift-left` — squad practice, for enforcement and gate-risk
- `initiatives` — milestones and cross-squad dependencies
- `vendors.vendors` — where an ADR is tied to a vendor decision (e.g., in the mock data, ADR-017 / GitFlow CI)

## Phases

### 0 — Mode
Parse `$ARGUMENTS`: `review` (default), `reconcile`, `draft <slug|DEC-id|NOI-id>`, or
`gate <initiative>`.

### 1 — Do the mode
- **review:** walk the log. Sort `proposed` ADRs by urgency (days to
  `decision_needed_by`, weighted by what they block). Check each `accepted` ADR
  against practice — in the mock data, ADR-014 (contract tests mandatory) vs Growth's
  "partial" is the worked example. List coverage gaps.
- **reconcile:** run `python scripts/decision-status.py` (and `--json` for the
  detail). Take every count, date, idle-days figure and PR state from it; never
  count by hand. A merged PR that is not released is not live yet: say which
  release it waits for. A decided record whose PR is not found or not merged
  is a finding (the decision may not be in force). For each stale or ownerless in-flight record, read its `open[]` questions
  and its linked tickets, then draft the page edit that would make the record
  true again: an activity note ("no linked activity since <date>"), an owner to
  confirm, or a proposal to decide or withdraw it by a date. For each record that
  breaks a principle, check whether the record shows the exception the principle
  asks for; if not, draft it. Every figure goes in the Figures table with its
  `python scripts/decision-status.py --fact <id>` Check.
- **draft:** fill `templates/adr.md`. Options must be real alternatives with
  honest costs. The shift-left gate section is mandatory — name the quality check
  this decision adds or requires. Fill the Principles check from `principles`:
  for each principle, does the recommended option uphold it, break it, or not
  touch it? Copy any break the `decisions` record logs. Answer each initiative
  test with a specific key result and a specific thing stopped or deferred. Then
  run `python scripts/principles-gate.py <draft>` and fix what it reports.
- **gate:** for the initiative's milestones, produce the checklist and, per
  milestone, predict the gate the owning squad will skip based on its shift-left
  posture, so Marc can pre-empt it at planning.

### 2 — Write the output
Open with the `templates/_header.md` block (Config, As of, Tier, Sources, then the
Summary), then save to the path for the mode (above). `reconcile` ends with the
Figures table and must pass `python scripts/claims-check.py <report>` and
`python scripts/drift-check.py <report>`. End every mode with the single most
time-sensitive item.

## House rules

- A `proposed` ADR with no owner is the finding — decisions do not drive themselves.
- An accepted ADR that nobody follows is worse than no ADR. Flag the gap between decision and practice.
- Every ADR draft names a shift-left gate. An architecture decision that changes how squads build without a matching quality check is half a decision.
- Tie decisions to their downstream deadlines — vendor notice dates, milestone dates, budget submission.
- A notice of intent with no activity for 90 days is not "in progress"; it is stalled. Say so and draft the status edit.
- Every draft names the principles it breaks. A break can be the right call; a hidden break is not. The gate checks that the draft says so; it never decides the break is fine.
- Page edits are drafts. Helm never writes to decision pages, tickets or PRs.
