---
name: okr-review
argument-hint: "review [quarter] | retro [quarter] | draft [quarter]"
description: >
  review = assess the department OKRs: a scorecard with baseline-current-target and percent-to-target
  per key result, at-risk KRs traced to their blocking cause, a confidence-vs-reality check, and a
  board-ready narrative; every scorecard number traces to a source line (scripts/okr-scorecard.py).
  retro = the review plus OKR-retro prep (what each objective taught, keep / change / drop, questions
  for the retro). draft = propose the next quarter's OKRs from the roadmap plan, the current
  risks, and the standards gaps, with a cascade suggestion to squad level. Reads the OKR, initiative,
  metrics, planning, and risk sources directly. Activate on "okr review", "/okr-review", "how are we
  tracking on OKRs", "okr scorecard", "which key results are at risk", "draft next quarter's OKRs",
  "okr narrative for the board", "okr retro prep", "prepare the okr retro". Produces a report in the configured output_dir.
---

# okr-review

The check that stops a quarter ending in a surprise. Saved to
`<output_dir>/okr-review-<quarter>-<date>.md`.

## Does / does not

**Does:** score each KR against its own baseline and target, trace the at-risk ones
to a cause, compare owner confidence to the metric, write the narrative.

**Does:** pull the real numbers behind metric-backed KRs from the metrics and
finops sources rather than trusting the `current` field alone — and flag any
disagreement.

**Does not:** rewrite the OKRs, set new targets, or grade people.

## Definition of done

- [ ] Report opens with the `templates/_header.md` block (Config, As of, Tier, Sources, Summary).
- [ ] Scorecard from `templates/okr-scorecard.md`: every KR with baseline → current → target, % to target, owner confidence, Helm's read of the trend, the owner's status, and the **source line** its numbers come from.
- [ ] Every score, gap and source line comes from `scripts/okr-scorecard.py` and sits in the Figures table with its `--fact` Check; `python scripts/claims-check.py <report>` passes.
- [ ] "% to target" handles lower-is-better KRs correctly (progress toward the ceiling), and hold KRs (baseline already meets the target) are scored holding / breached, not as a %.
- [ ] Each at-risk / behind KR traced to a specific squad, dependency, or decision — not just labelled red.
- [ ] Confidence-vs-reality section: every KR where owner confidence and the metric disagree, with the gap named.
- [ ] Narrative: 3-4 sentences per objective, board/QBR-ready.
- [ ] **OKR-retro prep** (retro mode, or review within 30 days of the quarter end): per objective — result, the cause, keep / change / drop, a carry-forward KR candidate — plus the questions the retro must answer.
- [ ] Report written to `<output_dir>/okr-review-<quarter>-<date>.md`.

## Data it reads

- `okrs` — objectives, KRs, baselines, targets, owner confidence, hints
- `initiatives` — status of any `linked_initiative`
- `metrics.dora` + `metrics.flow` — the real numbers behind delivery KRs
- `finops.unit-economics` + `finops.cloud-spend` — the real numbers behind cost KRs
- `planning.roadmap-candidates` + `planning.capacity` + `risks.register` + `metrics.standards` — inputs for **draft** mode

## Phases

### 0 — Mode & quarter
Parse `$ARGUMENTS`: `review` (default), `retro` (review plus phase 5a) or `draft`,
plus an optional quarter. Default quarter: the `quarter` in `okrs` for review and
retro, the next quarter for draft.
"As of" is the `as_of` date in `okrs`.

### draft mode
If `draft`: propose 3 objectives with 2–4 KRs each for the next quarter, drawn
from — the must-do roadmap candidates (what the business is committing to), the
open risks (what needs a measurable improvement), and the standards gaps (CFR,
say/do, coverage). Every KR is measurable with a baseline from current data and a
target. `planning.roadmap-candidates` covers the `planning_horizon` in
`planning.capacity` (in the mock data, FY27 Q1). If the draft quarter comes before that
horizon, treat the must-dos as what this quarter has to *set up* (e.g., in the mock data, reach
Unified Checkout GA, keep SOC 2 clean), and say so at the top of the draft. Add a one-level cascade suggestion: for each objective, the squad-level KR
that rolls up to it. Then stop — the review phases below are for `review` mode.
Put the `Config:` line under the title, then save to `<output_dir>/okr-draft-<quarter>-<date>.md`.

### 1 — Score each KR
Run `python scripts/okr-scorecard.py --json`. It applies the rules below to every KR
and gives each one's kind (progress / hold), score, gap and **source**: the record's
own `source` field when it has one, else the file and line of its `current` value.
Copy those into the scorecard; every score and gap goes in the Figures table with its
`--fact` Check (`okr.<KR id>.score`, `okr.<KR id>.gap`, `okr.<KR id>.source`). The
rules, for reading the output:
- higher-is-better: `(current - baseline) / (target - baseline)`
- lower-is-better: progress from baseline toward the target ceiling; if `current`
  is worse than baseline, that is negative progress — say so.
- **hold KRs:** when the baseline already meets the target (equal to it, or
  already on the right side of it), there is no distance to cover — the formula
  divides by zero or reads as over 100%. Do not compute a %. Score the KR
  **holding** (current meets the target) or **breached** (it does not) and show
  the gap to the threshold. Apply this test to every KR rather than trusting a
  list (in the mock data it gives four hold KRs — O2-KR1, O2-KR2, O2-KR3,
  where baseline 45h is already under the 48h ceiling, and O3-KR2).

Add Helm's read of the trend (on-track / at-risk / behind) from the direction and
pace, next to the owner's stated status.

### 2 — Verify metric-backed KRs
Where a KR is backed by a metric that also lives in another source (CFR, lead
time, say/do, cost per transaction, spend vs budget), recompute it from that
source and compare to the `current` field. Note any gap — a stale `current` is
itself a finding.

### 3 — Trace the at-risk KRs
For each at-risk or behind KR, name the blocking cause: which squad, which
dependency, which pending decision. Use the linked initiative's milestone data.
(e.g., in the mock data, "O1-KR1 is at risk because Platform's auth-service-v2 (its critical-path
milestone) is 70% done with an ETA six working days before the launch date.")

### 4 — Confidence vs reality
For each KR, compare `owner_confidence` to what the metric and pace support. Flag
every disagreement: stated confidence, what the data supports, the gap, and which
way the surprise would go. Use the `confidence_check_hints` in `okrs` as a
starting point but do your own read.

### 5 — Narrative
3-4 sentences per objective: where it stands, why, what happens next, any decision
it depends on. Plain language — this feeds `exec-brief --audience board`.

### 5a — OKR-retro prep
In `retro` mode, or in `review` mode when the quarter ends within 30 days of "as of",
add the retro prep section of `templates/okr-scorecard.md`. Per objective: the result
so far (hit / partly / missed, from the scorecard), the cause (phase 3's trace), what
to keep, change or drop next quarter, and one carry-forward KR candidate with its
baseline taken from this scorecard. Then 3–5 questions the retro must answer — the
ones where the data and the owners disagree (phase 4) come first. It prepares the
conversation; it does not grade the owners.

Product's quality key results are scored the same way when the `okrs` source holds
them (as extra objectives): the script reads every objective it is given.

### 6 — Write the report
Open with the `templates/_header.md` block, then save to `<output_dir>/okr-review-<quarter>-<date>.md`
(`okr-retro-<quarter>-<date>.md` in retro mode). End with the one KR most likely to be a
surprise at quarter end and what would change that. Run
`python scripts/claims-check.py <report>` and fix any failure.

## House rules

- A KR is only "on track" if both the owner and the metric agree. If they disagree, it is "at risk — confidence gap".
- Trace, don't label. "Behind" with no cause is not a finding.
- A scorecard number without a source line is not on the scorecard.
- The narrative is for people who do not know the squads. No squad-internal shorthand.
