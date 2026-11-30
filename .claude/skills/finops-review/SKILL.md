---
name: finops-review
argument-hint: "[--period ytd|month|<YYYY-MM>] [--focus ci]"
description: >
  Review engineering cloud and vendor spend: budget variance by squad and by service with the top
  drivers of the delta, unit economics (cost per transaction and per customer) so growth is
  separated from waste, a prioritised optimization list with dollars-per-month and owners, and the
  committed-spend decisions (savings plans, reserved instances) that are due. Reads the finops and
  vendor sources directly. Activate on "finops review", "/finops-review", "cloud cost review",
  "where's the spend going", "budget variance", "cost optimization", "savings plan decision",
  "CI minutes", "Actions minutes", "CI waste". Also CI minutes as a spend line: by repo, workflow
  and runner OS, with the wasteful patterns and estimated minutes saved (`--focus ci` for that
  section alone). Produces a report in the configured output_dir.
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
- [ ] CI minutes line (from `python scripts/ci-usage.py`): minutes and cost by repo, workflow and runner OS for the period; waste minutes (superseded + duplicate runs) and their cost; each wasteful pattern (no cancel-in-progress, full-history checkout, Windows where Linux would do, duplicate checks) with the workflow, estimated minutes and dollars saved, and the basis of the estimate, or "not measurable" where the run data can't say. Investigate only.
- [ ] Commitment decisions: each savings plan / RI that is expiring or missing, with coverage, the recommendation, the dollar effect, and the deadline.
- [ ] A one-paragraph summary written for `exec-brief --audience board`.
- [ ] Report opens with `templates/_header.md` and ends with a Figures table; every spend, waste and commitment figure has a `python scripts/finops-spend.py --fact <id>` Check, every CI figure a `python scripts/ci-usage.py --fact <id>` Check, and `claims-check.py` and `drift-check.py` pass.
- [ ] Report written to `<output_dir>/finops-review-<date>.md` (`--focus ci`: `<output_dir>/finops-ci-<date>.md`, the CI section only).

## Data it reads

- `finops.cloud-spend` — monthly, by squad and service, vs budget
- `finops.unit-economics` — cost per transaction / customer
- `finops.commitments` — savings plans / RIs, coverage, decision dates
- `finops.waste` — identified waste, $/month, remediation
- `vendors.vendors` — vendor spend, utilisation, renewal dates
- `org` — headcount cost, for total-cost-of-engineering context
- `ci.usage` — CI minutes and cost by repo, workflow and runner, the rates, and the run list
- `repos.settings` — workflow settings behind the CI waste patterns (cancel-in-progress, checkout depth, runner OS)

## Phases

### 0 — Period
Parse `$ARGUMENTS`. Default: YTD plus the latest month. "As of" is the `as_of`
in `finops.cloud-spend`. `--focus ci` runs only phases 3b and 6.

### 1 — Variance
Run `python scripts/finops-spend.py` (`--json` for everything). Take every spend
number in phases 1 to 4 from it: monthly actual vs budget and variance ($ and %),
YTD and the months before the ones on file, month-on-month, by squad and by service
against the first month on file, the run-rate and the fiscal-year projection (with
and without a commitment lapse), unit economics, waste and its recoverable part, the
ranked optimization list, the commitment savings, the gap left over budget after
each step, and the total cost of engineering. The script's docstring states each
rule; a key with no data comes back as "no data for <key>" (say so, never 0).

Actual vs budget for the latest month and YTD. Break the latest month down by
squad and by service, against the first month on file (when no squad- or
service-level budget exists, as in the mock data). Compute the month-over-month trend. Name the top 3 line
items driving the delta and, for each, whether it is a trend or a one-off (the
source may flag some).

### 2 — Unit economics
Cost per transaction and per active customer across the available months (the
script computes the change from the raw cost and volume, not the source's rounded
per-unit figures). State
the read plainly: total spend is up X%, volume is up Y%, unit cost is
down/flat/up Z%. This is the answer to "why is the cloud bill up" — get it into
one or two sentences.

### 3 — Optimization list
Merge `finops.waste` items and any commitment gap (a steady-state workload running
100% on-demand). For each: $/month now, recoverable $/month, owner, effort, risk.
Rank by recoverable ÷ effort (the script's ranked list; a commitment gap with no
effort on file counts as low, assumed: say so). Sum the recoverable total and compare it to the
current budget overage — can the department get back to budget by cleaning up
waste alone? Then add only the commitment savings measured against today's bill
(phase 4) and state the gap that is left: the script gives the gap after the
waste, after each commitment's saving against today's bill, and after each
right-size of a vendor billed through the cloud bill.

### 3b — CI minutes
Run `python scripts/ci-usage.py` (`--json` for everything). Take every number from
it: total minutes and cost, by repo / workflow / OS, waste minutes, and the
per-pattern estimate. The script counts waste as superseded-run minutes plus
duplicate-run minutes, and estimates savings per pattern: cancel-in-progress saves
a superseded run's minutes less about one minute per run; a duplicate workflow saves
all its minutes; a Windows-to-Linux move saves dollars, not minutes; a full-history
checkout can't be costed from run data, so say "not measurable" rather than guess.
State the gap between waste and the saving (the minutes that stay). Put the CI total
next to the cloud bill for scale; a small line can still be the cheapest fix. Each
pattern gets the repo's owning team as owner. If `ci.usage` has no data, write "no
data for ci.usage" and skip this section.

### 4 — Commitment decisions
For each savings plan / RI expiring, missing, or under-covered: current coverage,
the recommendation on file, the annual dollar effect, the decision deadline, and
which OKR it affects. Flag any that coincide with the budget-submission date.
State what each saving is measured against (today's bill, or paying full
on-demand price) — only a saving against today's bill reduces the current
overage. A plan that already covers part of the bill saves, against today's
bill, only its extra coverage: use the source's `saving_vs_run_rate_monthly_usd`
and the `discount_vs_on_demand_pct` it rests on when the source states them, and
name the discount as an assumption. The script computes the lapse cost, the
saving against today's bill and the saving against a lapse from those fields.

### 5 — Board paragraph
One paragraph, plain language, for the board pack: the cost-vs-growth story plus
the single biggest lever. No service names.

### 6 — Write the report
Open with `templates/_header.md` (Config, As of, Tier, Sources, Summary). End with
the Figures table: spend, waste and commitment rows use the fact ids
`scripts/finops-spend.py` prints under "Facts (use with --fact)", each with a
`python scripts/finops-spend.py --fact <id>` Check; CI rows use the fact ids `scripts/ci-usage.py` defines (waste minutes,
minutes saved, per repo and OS; listed by `python scripts/ci-usage.py --fact list`)
with `python scripts/ci-usage.py --fact <id>` Checks.
Board numbers get the challenge step (CLAUDE.md rule 9). Save to
`<output_dir>/finops-review-<date>.md` (or `finops-ci-<date>.md` with `--focus ci`).
End with the most time-sensitive decision and its deadline.

## House rules

- Always normalise against volume before calling spend a problem. A bigger bill on much bigger volume can be a win.
- Every optimization item needs a named owner and a dollar figure, or it is not on the list.
- "Do nothing and it auto-renews / reverts to on-demand" is a decision with a cost. Price it.
- Count each dollar once. A vendor billed through the cloud bill (`billed_via` in
  `vendors.vendors`, `passthrough_lines` in `finops.cloud-spend`; in the mock data,
  Datawatch is the `observability_passthrough` line) is already inside the cloud
  total: in any total that adds vendors to cloud spend, leave that vendor out of
  the vendor side, and say so. Its right-size saving comes off the cloud line.
  `scripts/finops-spend.py` applies this rule; take its vendor and total figures.
- CI waste is investigated, not fixed. The report names the workflow and the setting; the owning team changes it.
