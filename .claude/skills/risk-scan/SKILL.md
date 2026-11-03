---
name: risk-scan
argument-hint: "[initiative|all]"
description: >
  Proactive project risk analysis: validate the risks leadership already tracks, then surface the
  ones not yet on the register — schedule, dependency, capacity, quality, key-person, external, and
  financial. Each risk gets a likelihood x impact exposure score, a leading indicator to watch, and
  an act-by date past which mitigation is too late. Reads the initiative, risk register, metrics,
  calendar, vendor, quality, and career fixtures directly. Activate on "risk scan",
  "/risk-scan", "what could go wrong with <initiative>", "project risk analysis", "risk register",
  "what risks are we not tracking". Produces a report in .untracked/.
---

# risk-scan

The risks that will hurt are usually the ones nobody wrote down. This skill checks
the register and then goes looking. Saved to `.untracked/risk-scan-<scope>-<date>.md`.

## Does / does not

**Does:** read the current state across every fixture, score risks, name the
leading indicator and the act-by date for each, compare to the standing register.

**Does not:** own the mitigations or make the go/no-go call. It gives Marc a ranked
register and the dates the decisions are due.

## Definition of done

- [ ] Every risk in `risks/register.json` re-scored against current data, with its status updated (still open / worse / better / can be closed).
- [ ] New risks surfaced — anything with real exposure not on the register — each tagged **new**.
- [ ] Every risk has: category, likelihood (1–5), impact (1–5), exposure (L×I), a **leading indicator** (the specific signal, and where it lives), and an **act-by date**.
- [ ] Register table sorted by exposure. Top risks written up in detail.
- [ ] "Changes since last scan" and "This week" (the 1–3 risks whose act-by date is closest).
- [ ] Report written to `.untracked/risk-scan-<scope>-<date>.md`.

## Data it reads

- `mock-data/risks/register.json` — the standing risk register + the L/I scale
- `mock-data/initiatives/*.json` — milestones, critical path, launch commitments, open asks
- `mock-data/metrics/*.json` + `mock-data/quality/*.json` — trend-based risks (CFR, WIP, escaped defects, shift-left)
- `mock-data/incidents/oncall-rota.json` — coverage / key-person risk
- `mock-data/quality/adr-log.json` — decision-latency risk (overdue `proposed` ADRs)
- `mock-data/vendors/vendors.json` + `mock-data/calendar/business-events.json` — external and timing risk (renewals, collisions)
- `mock-data/career/lead-levels.json` — key-person / retention risk
- `mock-data/finops/*` — budget / commitment risk
- `mock-data/security/posture.json` — compliance deadlines (SOC 2 remediation 2026-10-01), unowned critical vulns, PCI scoping
- `mock-data/knowledge/ownership.json` + `mock-data/career/retention-signals.json` — bus-factor-1 systems and flight risk on their owners
- `mock-data/support/tickets.json` — customer-facing risk (rising clusters, churn threats)
- `mock-data/hiring/pipeline.json` — reqs open past target that a mitigation depends on

## Where to look for unregistered risk

Walk these deliberately — each has produced a real risk in this department:

1. **Single-threaded critical path.** A milestone with one squad, one owner, no
   slack, and everything stacked behind it (auth-service-v2).
2. **Key person.** A named individual who is the only one who can do a
   critical-path piece (Priya on payment-intents), or a two-person on-call pool.
3. **Decision latency.** A `proposed` ADR past or close to its `decision_needed_by`
   that blocks a milestone (ADR-018, due 2026-09-10).
4. **Trend crossing a threshold.** A metric that, if it keeps moving, causes an
   incident in a high-stakes window (Ledger CFR into launch week).
5. **Timing collision.** Two high-stakes events close together competing for the
   same people (budget submission and the Savings Plan decision on 2026-09-30;
   vendor notice deadlines the Friday before planning kickoff; a launch slip to the
   Oct 6 fallback landing on the QBR). Check the actual dates — don't assume.
6. **Sunk external commitment.** A booked campaign, a partner comm, a customer
   promise that a slip makes expensive, not just late.
7. **Silent default.** An `auto_renew` vendor or an expiring commitment where
   inaction is itself a bad decision.

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. An initiative id → risks touching that initiative. `all` /
none → department-wide (includes cross-initiative and timing risks).

### 1 — Re-score the register
For each standing risk, pull the current value of its `early_warning` signal and
decide: unchanged, worse, better, or closeable. Update likelihood/impact if the
data moved.

### 2 — Hunt for new risk
Walk the seven patterns above against the fixtures. For each real one: state what
is true *today* that makes it live (not a generic "things could slip"). Score it.
Tag it **new**.

### 3 — Leading indicators and act-by dates
Every risk gets a signal to watch (with the fixture path) and a date past which
mitigation no longer works — a go/no-go date, a vendor notice deadline, the sprint
before a launch.

### 4 — Assemble and rank
Fill `templates/risk-register.md`. Sort by exposure. Detail the top risks. Write
"changes since last scan" and "this week".

### 5 — Write the report
Save to `.untracked/risk-scan-<scope>-<date>.md`. End with the single highest-
exposure risk and the decision it needs, with its date.

## House rules

- A risk needs a "why now" grounded in today's data. "The project might slip" is not a risk entry.
- Every risk has an act-by date. A risk with no deadline gets deprioritised and then it is too late.
- Distinguish likelihood from impact. A low-likelihood, critical-impact risk (payment incident) still ranks.
- If the register has a risk the data no longer supports, say so and propose closing it — a stale register is noise.
