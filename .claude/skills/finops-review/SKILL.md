---
name: finops-review
argument-hint: "[--period ytd|month|<YYYY-MM>]"
description: >
  Review engineering cloud and vendor spend: budget variance by squad and by service with the top
  drivers of the delta, unit economics (cost per transaction and per customer) so growth is
  separated from waste, a prioritised optimization list with dollars-per-month and owners, and the
  committed-spend decisions (savings plans, reserved instances) that are due. Reads the finops and
  vendor sources directly. Activate on "finops review", "/finops-review", "cloud cost review",
  "where's the spend going", "budget variance", "cost optimization", "savings plan decision".
  Produces a report in the configured output_dir.
---

# finops-review

Where the money goes, what of it is waste, and the commitment decisions that are
on the clock. Saved to `<output_dir>/finops-review-<date>.md`.

## Does / does not

**Does:** read the spend, unit-economics, commitment, waste, and vendor sources;
compute variance and trends; rank the fixes; surface the decisions.

**Does not:** change any budget, buy a savings plan, or resize anything. It hands
Marc a costed list and a recommendation per decision.

## Definition of done

- [ ] Budget-variance table: department actual vs budget, latest month + YTD + trend; by squad and by service, actual and the change since the first month on file (if the budget is held at department level only, as in the mock data, there is no per-squad budget to compare against); the top 3 drivers of the delta named.
- [ ] Unit-economics section: cost per transaction and per active customer over the available months, with the plain-English read (is spend up because of growth or because of waste?).
- [ ] Optimization list: every item from `finops.waste` and any on-demand commitment gap, with $/month, recoverable $/month, owner, effort, risk — ranked by (recoverable ÷ effort).
- [ ] Commitment decisions: each savings plan / RI that is expiring or missing, with coverage, the recommendation, the dollar effect, and the deadline.
- [ ] A one-paragraph summary written for `exec-brief --audience board`.
- [ ] Report written to `<output_dir>/finops-review-<date>.md`.

## Data it reads

- `finops.cloud-spend` — monthly, by squad and service, vs budget
- `finops.unit-economics` — cost per transaction / customer
- `finops.commitments` — savings plans / RIs, coverage, decision dates
- `finops.waste` — identified waste, $/month, remediation
- `vendors.vendors` — vendor spend, utilisation, renewal dates
- `org` — headcount cost, for total-cost-of-engineering context

## Phases

### 0 — Period
Parse `$ARGUMENTS`. Default: YTD plus the latest month. "As of" is the `as_of`
in `finops.cloud-spend`.

### 1 — Variance
Actual vs budget for the latest month and YTD. Break the latest month down by
squad and by service, against the first month on file (when no squad- or
service-level budget exists, as in the mock data). Compute the month-over-month trend. Name the top 3 line
items driving the delta and, for each, whether it is a trend or a one-off (the
source may flag some).

### 2 — Unit economics
Cost per transaction and per active customer across the available months. State
the read plainly: total spend is up X%, volume is up Y%, unit cost is
down/flat/up Z%. This is the answer to "why is the cloud bill up" — get it into
one or two sentences.

### 3 — Optimization list
Merge `finops.waste` items and any commitment gap (a steady-state workload running
100% on-demand). For each: $/month now, recoverable $/month, owner, effort, risk.
Rank by recoverable ÷ effort. Sum the recoverable total and compare it to the
current budget overage — can the department get back to budget by cleaning up
waste alone?

### 4 — Commitment decisions
For each savings plan / RI expiring, missing, or under-covered: current coverage,
the recommendation on file, the annual dollar effect, the decision deadline, and
which OKR it affects. Flag any that coincide with the budget-submission date.
State what each saving is measured against (today's bill, or paying full
on-demand price) — only a saving against today's bill reduces the current
overage.

### 5 — Board paragraph
One paragraph, plain language, for the board pack: the cost-vs-growth story plus
the single biggest lever. No service names.

### 6 — Write the report
Put the `Config:` line under the title, then save to `<output_dir>/finops-review-<date>.md`. End with the most time-sensitive
decision and its deadline.

## House rules

- Always normalise against volume before calling spend a problem. A bigger bill on much bigger volume can be a win.
- Every optimization item needs a named owner and a dollar figure, or it is not on the list.
- "Do nothing and it auto-renews / reverts to on-demand" is a decision with a cost. Price it.
