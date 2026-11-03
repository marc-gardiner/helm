---
name: architecture-decision
argument-hint: "review | draft <slug> | gate <initiative>"
description: >
  Support multi-team architecture decisions. review = audit the ADR log for overdue decisions,
  stale/uncovered areas, and enforcement gaps. draft <slug> = write a structured ADR for a named
  decision from the log or a fresh one, with options, consequences, and a shift-left quality gate.
  gate <initiative> = produce the pre-sprint shift-left checklist for an initiative's milestones.
  Reads the ADR log, initiatives, and shift-left fixtures directly. Activate on "architecture
  decision", "/architecture-decision", "ADR review", "draft an ADR", "what architecture decisions
  are pending", "shift-left gate for <initiative>". Produces a report or ADR in .untracked/.
---

# architecture-decision

Keeps cross-team technical decisions moving and connects them to a quality gate.
Output to `.untracked/`.

## Does / does not

**Does:** audit the decision log, draft ADRs in the house template, and generate
pre-sprint shift-left checklists.

**Does not:** make the decision. It frames options and consequences; Marc and the
leads choose.

## Modes & definition of done

### `review` (default)
- [ ] Overdue decisions: every `status: proposed` ADR past or near its `decision_needed_by`, with what it blocks.
- [ ] Enforcement gaps: accepted ADRs that are not consistently followed (cross-reference `shift-left.json` and squad practice).
- [ ] Coverage gaps: from the log's `coverage_gaps` plus your own read — live technical situations with no ADR.
- [ ] A chase list: decision, owner to drive it, by when.
- [ ] Report → `.untracked/adr-review-<date>.md`.

### `draft <slug>`
- [ ] An ADR from `templates/adr.md`: context, 2+ options with pros/cons/cost, a recommended decision, consequences, and a shift-left gate.
- [ ] If the slug matches a `proposed` ADR in the log, build on its summary and `consequences`.
- [ ] ADR → `.untracked/adr-<slug>-<date>.md`.

### `gate <initiative>`
- [ ] For each milestone in the initiative, the pre-sprint shift-left checklist: acceptance criteria defined, QA in kickoff, test plan, contract tests for any cross-squad API, quality gate on merge, definition of done.
- [ ] Per milestone, the one gate most likely to be skipped given the owning squad's `shift-left.json` posture.
- [ ] Checklist → `.untracked/shift-left-gate-<initiative>-<date>.md`.

## Data it reads

- `mock-data/quality/adr-log.json` — the decision log, statuses, `decision_needed_by`, `blocks`, `coverage_gaps`
- `mock-data/quality/shift-left.json` — squad practice, for enforcement and gate-risk
- `mock-data/initiatives/*.json` — milestones and cross-squad dependencies
- `mock-data/vendors/vendors.json` — where an ADR is tied to a vendor decision (e.g. ADR-017 / GitFlow CI)

## Phases

### 0 — Mode
Parse `$ARGUMENTS`: `review` (default), `draft <slug>`, or `gate <initiative>`.

### 1 — Do the mode
- **review:** walk the log. Sort `proposed` ADRs by urgency (days to
  `decision_needed_by`, weighted by what they block). Check each `accepted` ADR
  against practice — ADR-014 (contract tests mandatory) vs Growth's "partial" is
  the worked example. List coverage gaps.
- **draft:** fill `templates/adr.md`. Options must be real alternatives with
  honest costs. The shift-left gate section is mandatory — name the quality check
  this decision adds or requires.
- **gate:** for the initiative's milestones, produce the checklist and, per
  milestone, predict the gate the owning squad will skip based on its shift-left
  posture, so Marc can pre-empt it at planning.

### 2 — Write the output
Save to the path for the mode (above). End every mode with the single most
time-sensitive item.

## House rules

- A `proposed` ADR with no owner is the finding — decisions do not drive themselves.
- An accepted ADR that nobody follows is worse than no ADR. Flag the gap between decision and practice.
- Every ADR draft names a shift-left gate. An architecture decision that changes how squads build without a matching quality check is half a decision.
- Tie decisions to their downstream deadlines — vendor notice dates, milestone dates, budget submission.
