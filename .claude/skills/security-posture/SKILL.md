---
name: security-posture
argument-hint: "[--audience eng|board]"
description: >
  Assess the department's security and compliance posture: SOC 2 and PCI status and what gates
  revenue, the vulnerability backlog against SLA, control coverage (secret scanning, SAST,
  dependency scanning, least-privilege), pen-test currency, and the security-review bottleneck —
  ending with a ranked risk list and the items that must land in the FY27 budget. eng audience is
  operational detail; board audience is the compliance-and-revenue summary. Reads the security
  source plus incidents and calendar. Activate on "security posture", "/security-posture",
  "security review", "are we SOC 2 ready", "vuln backlog", "compliance status". Produces a report in
  the configured output_dir.
---

# security-posture

The security picture an eng leader has to own (in the mock data, a payments company), with the decisions
and the budget lines. Saved to `<output_dir>/security-posture-<audience>-<date>.md`.

## Does / does not

**Does:** read the posture data, rank risks by (likelihood × business impact,
weighted for revenue-gating and compliance deadlines), name owners and budget
lines.

**Does not:** run scans, remediate, or make the compliance attestation. It tells
Marc what to fund, fix, and escalate.

## Definition of done

- [ ] Compliance section: SOC 2 (Type II observation status, the open exception and its deadline, ARR gated) and PCI (status, the scoping-review gap for any initiative that triggers PCI scoping; in the mock data, Unified Checkout).
- [ ] Vulnerability backlog: counts by severity, SLA breaches (esp. critical past SLA), each breach with an owner or "**unowned**".
- [ ] Controls table: coverage % for secret scanning, SAST, dependency scanning, least-privilege review, with the gaps named.
- [ ] Pen test currency and the security-review SLA vs actual (in the mock data, the Lee Park bottleneck).
- [ ] Ranked risk list; the subset that must be in the FY27 budget submission (in the mock data, 2026-09-30).
- [ ] Board audience: a one-page compliance-and-revenue summary instead of the operational detail.
- [ ] Report → `<output_dir>/security-posture-<audience>-<date>.md`.

## Data it reads

- `security.posture` — compliance, vulns, controls, pen test, review SLA, training
- `incidents.postmortems` — the post-mortem behind any compliance exception (in the mock data, INC-247)
- `initiatives` — the initiative that triggers PCI scoping and its GA date (in the mock data, Unified Checkout)
- `calendar.business-events` — the budget-submission and board dates
- `hiring.pipeline` — any open security-engineer req

## Phases

0. **Audience** — `$ARGUMENTS`: `eng` (default) or `board`.
1. **Compliance** — SOC 2 Type II: months into the clean window, any open exception and its remediation deadline, the ARR gated (in the mock data, the INC-247 exception, the 2026-10-01 remediation deadline, $800k ARR). PCI: the scoping review an initiative needs before its GA date (in the mock data, Unified Checkout, GA three weeks out).
2. **Vulnerabilities** — the backlog vs SLA. Every critical past SLA gets a line: age, why, owner or "unowned", and the decision (e.g., in the mock data, patch v1 now vs wait for auth-service-v2).
3. **Controls** — the coverage grid. Name the specific gaps (e.g., in the mock data, 2 Ledger repos not in secret scanning, Growth pipeline has no SAST).
4. **Capacity** — pen test currency and security-review speed against its SLA (in the mock data, pen test overdue and unbudgeted; security review running 12 days against a 5-day SLA with no dedicated engineer).
5. **Rank & budget** — risks by likelihood × business impact, revenue-gating weighted up. Flag which need a line in the FY27 budget (pen test, security engineer, tooling).
6. **Audience cut** — for `board`, collapse to: compliance status, ARR at risk, the 3 decisions, one line on the vuln backlog. No repo names.
7. **Write** — put the `Config:` line under the title, then save. End with the item whose deadline is nearest (in the mock data, the SOC 2 remediation, 2026-10-01).

## House rules

- Lead with what gates revenue. For a payments company that is SOC 2 and PCI, not the low-vuln count.
- An unowned critical vulnerability is the finding — assign it in the report as a recommendation.
- Tie every "we should" to a budget line or an owner. Security work that isn't funded doesn't happen.
- Board audience never sees repo names or CVE detail — compliance, money, decisions.
