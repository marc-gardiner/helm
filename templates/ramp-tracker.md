# Ramp tracker — {owner} — {date}

> Open with the block from `templates/_header.md`. Tier is private (the plan and the
> TODO list are private sources). Statuses and counts come from `scripts/ramp-tracker.py`.
> Delete this note.

## Goals

| Goal | Phase | Goal text | Evidence rule | Evidence found (source) | Status | Deadline | Days left |
|---|---|---|---|---|---|---|---|
| {G30-1} | {30} | {text} | {rule} | {item id: what it shows (todo line)} or none | done / open / no evidence | {date} | {n} |

## Measures

| Measure | Baseline by | Status | Evidence (source) |
|---|---|---|---|
| {measure} | {date} | baselined / open / no evidence {(overdue)} | {item id (todo line)} or none |

## Next actions

| Goal | Action | By | Draft TODO line |
|---|---|---|---|
| {G60-3} | {the step that would produce the evidence} | {date} | {- [ ] **Do:** ...} |

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| ramp.done | goals with evidence that they are done | {n} | `plan.onboarding`, `commitments.todo` | `python scripts/ramp-tracker.py --fact ramp.done` |
