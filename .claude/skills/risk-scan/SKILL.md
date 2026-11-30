---
name: risk-scan
argument-hint: "[initiative|all] [--share leads]"
description: >
  Proactive project risk analysis: validate the risks leadership already tracks, then surface the
  ones not yet on the register — schedule, dependency, capacity, quality, key-person, external, and
  financial. Each risk gets a likelihood x impact exposure score, a leading indicator to watch, and
  an act-by date past which mitigation is too late. Reads the initiative, risk register, metrics,
  calendar, vendor, quality, escalation, release, and career sources directly. --share leads =
  the leads version: no private sources and no personal names, so a lead can run "what could go
  wrong with this plan" and pass it on. Activate on "risk scan", "/risk-scan", "what could go
  wrong with <initiative>", "what could go wrong with this plan", "project risk analysis", "risk
  register", "what risks are we not tracking", "risk scan for the leads". Produces a report in
  the configured output_dir.
---

# risk-scan

The risks that will hurt are usually the ones nobody wrote down. This skill checks
the register and then goes looking. Saved to `<output_dir>/risk-scan-<scope>-<date>.md`
(the leads version: `<output_dir>/risk-scan-<scope>-leads-<date>.md`).

## Does / does not

**Does:** read the current state across every source, score risks, name the
leading indicator and the act-by date for each, compare to the standing register.

**Does not:** own the mitigations or make the go/no-go call. It gives Marc a ranked
register and the dates the decisions are due.

## Definition of done

- [ ] Every risk in `risks.register` re-scored against current data, with its status updated (still open / worse / better / can be closed).
- [ ] New risks surfaced — anything with real exposure not on the register — each tagged **new**.
- [ ] Every risk has: category, likelihood (1–5), impact (1–5), exposure (L×I), a **leading indicator** (the specific signal, and where it lives), and an **act-by date**.
- [ ] Register table sorted by exposure. Top risks written up in detail.
- [ ] "Changes since last scan" and "This week" (the 1–3 risks whose act-by date is closest).
- [ ] Header from `templates/_header.md` and the Summary block; a Figures table for every number, each from `python scripts/risk-signals.py` or `python scripts/release-readiness.py`; `python scripts/claims-check.py` and `python scripts/drift-check.py` pass.
- [ ] Escalation hot spots (team and product with the most escalations in 90 days), systems nobody owns (`risk.no-owner`: bus factor 0, ranked above bus factor 1), bus-factor-1 systems, and freeze readiness walked as risk sources.
- [ ] Report written to `<output_dir>/risk-scan-<scope>-<date>.md`.

### Leads version (`--share leads`)
- [ ] Reads no private key: skips `career.lead-levels`, `career.retention-signals` and `hiring.pipeline`, and writes "left out of the leads version" for what they would have added. `Sources:` lists only the keys read; the header tier is internal or shareable.
- [ ] No personal names or person ids anywhere: owners are roles ("Platform lead"), a key person is "one engineer", a bus-factor risk names the system and its squad, never the holder. Never copy a source's free text that carries a name (e.g., an `early_warning` line); restate it.
- [ ] No customer names (an escalation's `customer` field is never read).
- [ ] Passes `python scripts/share-check.py <report> --share leads` (no private source, leak check clean). If it fails, fix the report; don't share it.
- [ ] Report → `<output_dir>/risk-scan-<scope>-leads-<date>.md`.

## Data it reads

- `risks.register` — the standing risk register + the L/I scale
- `initiatives` — milestones, critical path, launch commitments, open asks
- `metrics.*` + `quality.adr-log` + `quality.quality-signals` + `quality.shift-left` + `quality.tech-debt` — trend-based risks (CFR, WIP, escaped defects, shift-left)
- `incidents.oncall-rota` — coverage / key-person risk
- `quality.adr-log` — decision-latency risk (overdue `proposed` ADRs)
- `vendors.vendors` + `calendar.business-events` — external and timing risk (renewals, collisions)
- `career.lead-levels` — key-person / retention risk
- `finops.*` — budget / commitment risk
- `security.posture` — compliance deadlines (e.g., in the mock data, SOC 2 remediation 2026-10-01), unowned critical vulns, PCI scoping
- `knowledge.ownership` + `career.retention-signals` — systems nobody owns, bus-factor-1 systems, and flight risk on their owners
- `support.tickets` — customer-facing risk (rising clusters, churn threats)
- `hiring.pipeline` — reqs open past target that a mitigation depends on
- `incidents.escalations` — escalation hot spots by team and product over 90 days (counts only; never the `customer` fields)
- `release.checklists` + `work.tickets` — freeze readiness and release gaps (no go/no-go owner, no rollback step) on the releases a plan depends on

## Where to look for unregistered risk

Walk these deliberately. Examples in brackets are from the mock data:

1. **Single-threaded critical path.** A milestone with one squad, one owner, no
   slack, and everything stacked behind it (e.g., auth-service-v2).
2. **Key person.** A named individual who is the only one who can do a
   critical-path piece (e.g., Priya on payment-intents), or a two-person on-call pool.
3. **Decision latency.** A `proposed` ADR past or close to its `decision_needed_by`
   that blocks a milestone (e.g., ADR-018, due 2026-09-10).
4. **Trend crossing a threshold.** A metric that, if it keeps moving, causes an
   incident in a high-stakes window (e.g., Ledger CFR into launch week).
5. **Timing collision.** Two high-stakes events close together competing for the
   same people (e.g., in the mock data, budget submission and the Savings Plan decision on 2026-09-30;
   vendor notice deadlines the Friday before planning kickoff; a launch slip to the
   Oct 6 fallback landing on the QBR). Check the actual dates — don't assume.
6. **Sunk external commitment.** A booked campaign, a partner comm, a customer
   promise that a slip makes expensive, not just late.
7. **Silent default.** An `auto_renew` vendor or an expiring commitment where
   inaction is itself a bad decision.
8. **Escalation hot spot.** A team or product carrying the most top-priority
   escalations, on or next to a critical path (`python scripts/risk-signals.py`).
9. **Freeze readiness.** Work due to land inside a freeze that is not started or
   stuck, and releases with no go/no-go owner or no rollback step
   (`python scripts/release-readiness.py`: the window is the release freeze in
   `calendar.business-events`; `--freeze <start> <end>` overrides it).

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. An initiative id → risks touching that initiative. `all` /
none → department-wide (includes cross-initiative and timing risks). `--share leads`
→ the leads version: drop the private keys from "Data it reads" before reading
anything, and write without names throughout.

### 1 — Re-score the register
For each standing risk, pull the current value of its `early_warning` signal and
decide: unchanged, worse, better, or closeable. Update likelihood/impact if the
data moved.

### 2 — Hunt for new risk
Walk the seven patterns above against the sources. For each real one: state what
is true *today* that makes it live (not a generic "things could slip"). Score it.
Tag it **new**.

### 3 — Leading indicators and act-by dates
Every risk gets a signal to watch (with the source key) and a date past which
mitigation no longer works — a go/no-go date, a vendor notice deadline, the sprint
before a launch.

### 4 — Assemble and rank
Fill `templates/risk-register.md`. Sort by exposure. Detail the top risks. Write
"changes since last scan" and "this week". Every count (escalations, no-owner and bus-factor-1
systems, freeze items, release gaps) comes from `python scripts/risk-signals.py` or
`python scripts/release-readiness.py`, with a `--fact` Check in the Figures table.

### 5 — Write the report
Open with the `templates/_header.md` block (Config, As of, Tier, Sources, Summary),
then the report. Save to `<output_dir>/risk-scan-<scope>-<date>.md` (leads version:
`-leads-`). End with the single highest-exposure risk and the decision it needs,
with its date. Run `python scripts/claims-check.py <report>` and
`python scripts/drift-check.py <report>`; for the leads version also
`python scripts/share-check.py <report> --share leads`.

## House rules

- A risk needs a "why now" grounded in today's data. "The project might slip" is not a risk entry.
- Every risk has an act-by date. A risk with no deadline gets deprioritised and then it is too late.
- Distinguish likelihood from impact. A low-likelihood, critical-impact risk (payment incident) still ranks.
- If the register has a risk the data no longer supports, say so and propose closing it — a stale register is noise.
- The leads version is about the plan, not the people. Key-person risk is "one engineer can lead changes to <system>", never who.
