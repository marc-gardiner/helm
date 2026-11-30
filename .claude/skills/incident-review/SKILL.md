---
name: incident-review
argument-hint: "[INC-id|all]"
description: >
  Audit incident handling across the department: score each post-mortem against a rubric and cite
  the gaps by line, flag on-call coverage holes and single points of failure, check runbook
  coverage, and produce a chase list of what Marc follows up, with whom, by when. Reads the
  incident post-mortems and the on-call rota sources directly. Activate on "incident review", "/incident-review",
  "audit our post-mortems", "on-call coverage check", "runbook health", "are our post-mortems any
  good". Produces a report in the configured output_dir.
---

# incident-review

A check on whether the department is actually learning from incidents, or just
closing them. Saved to `<output_dir>/incident-review-<date>.md`.

## Does / does not

**Does:** read the incident docs and rota, score post-mortems, find coverage gaps,
list follow-ups.

**Does not:** write the missing post-mortems, change the rota, or contact anyone.
It tells Marc what to chase.

## Definition of done

- [ ] Every incident in scope scored against the rubric, with each gap cited by the section or line it is missing from.
- [ ] Post-mortems ranked: reference-quality / adequate / deficient / absent.
- [ ] On-call table: pool size per squad, SPOFs, unassigned weeks, lead-escalation collapse.
- [ ] Runbook coverage: which in-scope incidents have a linked, current runbook and which do not.
- [ ] Chase list: action, who owns it, who Marc asks, by when.
- [ ] Report written to `<output_dir>/incident-review-<date>.md`.

## Data it reads

- `incidents.postmortems` — the post-mortems (or Slack-thread stand-ins)
- `incidents.oncall-rota` — rota + pools + recent load
- `runbooks` — existing runbooks
- `metrics.dora` — MTTR / CFR context

## The rubric

Score each post-mortem 0–2 on each dimension (0 absent, 1 partial, 2 solid):

| Dimension | 2 = solid |
|---|---|
| Root cause depth | A real 5-whys reaching a systemic cause, not a restated symptom |
| Blameless language | Describes systems and gaps, never "X didn't check" |
| Action items | Every item has a named owner and a due date |
| Follow-up | A review date is set (and, if past, notes appended) |
| Runbook | A runbook is linked and was reviewed/updated after the incident |
| Customer impact | Stated explicitly, including "no data loss / no financial impact" when true |

Bands: 10–12 reference · 7–9 adequate · 0–6 deficient · **absent** = no
post-mortem document exists. A pasted chat thread is not a post-mortem: band it
absent whatever it would score (in the mock data, INC-252's thread scores ~4
because the cause is in the chat). A real document that scores 0–3 is still deficient, not absent —
otherwise a weak write-up ranks below no write-up at all.

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. An `INC-id` → that one. `all` / no argument → every incident
in `incidents.postmortems`.

### 1 — Score the post-mortems
Apply the rubric. For every point lost, cite where (in the mock data: "INC-247 — Action items (0):
four actions listed, none has an owner or a date (see the Action items section).")
Rank the set into the four bands.

### 2 — On-call coverage
From `incidents.oncall-rota`: pool size per squad (flag < 4), any week with no squad assigned,
any pool where the lead is one of only two responders (escalation collapse).
Cross-reference `recent_load` — a small pool carrying high incident load is worse.

### 3 — Runbook health
For each in-scope incident, is there a linked runbook, and was it reviewed after
the incident? List incidents with no runbook as gaps.

### 4 — Chase list
Everything that needs to happen, as a table: action, the owner who should do it,
the person Marc asks to make it happen, and a by-when. Order by risk. Where a
post-mortem is absent or deficient, the chase item is to write (or rewrite) it
using `templates/post-mortem.md`.

### 5 — Write the report
Put the `Config:` line under the title. Save to `<output_dir>/incident-review-<date>.md`. End with the single most important
follow-up and why.

## House rules

- Cite the gap, don't just assert it — name the section or line.
- "Absent" is a valid and important score. A missing post-mortem is a finding, not a blank.
- A two-person on-call pool is always a finding, even if it has not failed yet.
