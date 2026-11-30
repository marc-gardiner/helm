# Security findings — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: private
Sources: `security.findings`, `work.tickets`

## Summary
- **Main finding:** Two critical findings are open. One of them, SF-02 (growth-web), has a ticket but no owner team on the finding. SF-03 (settlement-engine, secret scanning off) has an owner but no ticket at all.
- **Headline numbers:** findings — 5 (`security.findings`); critical — 2 (`security.findings`); unowned — 1, SF-02 (`security.findings`); untracked — 1, SF-03 (`security.findings`); open tickets — 4 (`work.tickets`)
- **Decisions asked for:** confirm Growth owns SF-02 (Growth lead, this week). Raise the SF-03 ticket on Ledger's board (Ledger lead, this week).
- **Open questions:** none

Private: this detail stays local until security has it. Not for sharing.

## Findings

| Priority | Finding | Repo | Severity | Owner team | Ticket | Ticket status |
|---|---|---|---|---|---|---|
| P1 | SF-01 | auth-service | critical | platform | PLT-207 | To Do |
| P1 | SF-02 | growth-web | critical | **UNOWNED** | GRW-313 | To Do |
| P2 | SF-03 | settlement-engine | high | ledger | **UNTRACKED** | — |
| P3 | SF-04 | mobile-app | medium | mobile | MOB-419 | To Do |
| P3 | SF-05 | data-pipelines | medium | growth | GRW-314 | To Do |

## Drafts (not filed)

| Finding | Draft |
|---|---|
| SF-02 | Owner team: growth, to confirm. The ticket GRW-313 is already on Growth's board. |
| SF-03 | New ticket on Ledger's board: "settlement-engine: turn on secret scanning", priority High, label `security`. |

Most urgent: SF-02, a critical with no owner team.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| security.findings.total | findings | 5 | `security.findings` | `python scripts/security-findings.py --fact security.findings.total` |
| security.findings.critical | critical findings | 2 | `security.findings` | `python scripts/security-findings.py --fact security.findings.critical` |
| security.findings.unowned-ids | findings with no owner team | SF-02 | `security.findings` | `python scripts/security-findings.py --fact security.findings.unowned-ids` |
| security.findings.untracked-ids | findings with no ticket | SF-03 | `security.findings` | `python scripts/security-findings.py --fact security.findings.untracked-ids` |
| security.findings.p1 | P1 findings | 2 | `security.findings` | `python scripts/security-findings.py --fact security.findings.p1` |
| security.findings.open-tickets | findings whose ticket is open | 4 | `work.tickets` | `python scripts/security-findings.py --fact security.findings.open-tickets` |
