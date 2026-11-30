# Support triage — code health vs customer pain — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `support.tickets`, `code.activity`

## Summary
- **Main finding:** partial match. Three of the five code hot spots are also where customers hurt (payment webhooks, web checkout declines, the mobile analytics SDK), so paying those down is also a support fix; the other two hot spots are a team cost only, and two pain areas are not hot code at all.
- **Headline numbers:** hot spots 5, pain modules 5, matches 3, overlap 43% (`code.activity`, `support.tickets`); verdict: partial match.
- **Decisions asked for:** fund paydown on the three matched modules as one support-reduction case (Marc with the Ledger and Mobile leads, at FY27 planning); make the CI-runner and experiment-assignment case on flow and quality grounds instead.
- **Open questions:** the login cluster and the slow dashboard hurt customers without hot code: who owns the reset-email delivery, and who schedules the dashboard query fix? (Platform lead; Product)

Scope note: this sample shows the `--code-health` section only; the ranked clusters are in a full run.

## Code health vs customer pain

**Match test (fixed before the data was read)**

| Term | Definition |
|---|---|
| hot spot | 40+ commits and 5+ defect-fix commits in 90 days |
| pain | mapped clusters hold 20+ tickets |
| match | both |
| overlap | matches ÷ modules hot or in pain |
| verdict | 60%+ shapes match · 30–59% partial match · under 30% shapes differ |

**Map** (cluster → module, and why): `--map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01`

| Cluster | Module | Why (from the cluster's cause) |
|---|---|---|
| TICK-PAY-01 | payments-api/src/webhooks/ | "webhook consumer scaling ... new regressions" |
| TICK-CHK-01 | web-checkout/src/decline/ | "older decline-handling path that retries incorrectly" |
| TICK-MOB-01 | mobile-app/sdk/analytics/ | "analytics SDK does a synchronous init" |
| TICK-AUTH-01 | auth-service/src/refresh/ | "token-refresh edge case" |
| TICK-PERF-01 | growth-web/src/activity-feed/ | "N+1 query on the activity feed" |
| TICK-RPT-01 | data-pipelines/export/ | "unpaginated query ... exceed the timeout" |
| TICK-BILL-01 | settlement-engine/src/tax/ | "tax-rule edge case" |

Unmapped: TICK-UI-01 (assorted cosmetic bugs), TICK-MISC (long tail) — no single code home.

| Module | Team | Churn | Defect fixes | Tickets | Cell |
|---|---|---|---|---|---|
| payments-api/src/webhooks/ | ledger | 58 | 9 | 44 | match |
| web-checkout/src/decline/ | ledger | 46 | 7 | 31 | match |
| mobile-app/sdk/analytics/ | mobile | 41 | 6 | 128 | match |
| ci-pipeline/runners/ | platform | 44 | 6 | 0 | hot, no pain |
| experimentation/src/assignment/ | growth | 72 | 8 | 0 | hot, no pain |
| auth-service/src/refresh/ | platform | 35 | 4 | 27 | pain, not hot |
| growth-web/src/activity-feed/ | growth | 6 | 1 | 22 | pain, not hot |

Four modules that are neither are left out of the table.

**Result:** partial match — overlap 43% (3 of 7). The shapes agree where it matters most, the payment and crash clusters, so paydown there doubles as support relief. They disagree twice each way: churn in CI runners and experiment assignment costs the teams but not customers, and the login and dashboard pain comes from known defects in quiet code, which more paydown would not find.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| codehealth.hot | modules that are hot spots | 5 | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.hot` |
| codehealth.pain | modules in support pain | 5 | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.pain` |
| codehealth.match | modules that are both | 3 | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.match` |
| codehealth.hot-or-pain | modules hot or in pain (or both) | 7 | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.hot-or-pain` |
| codehealth.overlap-pct | overlap, % of modules hot or in pain | 43 | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.overlap-pct` |
| codehealth.verdict | the verdict | partial match | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.verdict` |
| codehealth.match-modules | hot spots that are also support pain | payments-api/src/webhooks/, web-checkout/src/decline/, mobile-app/sdk/analytics/ | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.match-modules` |
| codehealth.hot-no-pain | hot spots without support pain | ci-pipeline/runners/, experimentation/src/assignment/ | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.hot-no-pain` |
| codehealth.pain-no-hot | support pain without a hot spot | auth-service/src/refresh/, growth-web/src/activity-feed/ | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.pain-no-hot` |
| codehealth.unmapped-clusters | clusters with no code home | TICK-UI-01, TICK-MISC | `code.activity`, `support.tickets` | `python scripts/code-pain-match.py --map payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,settlement-engine/src/tax/=TICK-BILL-01 --fact codehealth.unmapped-clusters` |
