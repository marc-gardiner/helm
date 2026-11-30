# Support triage — customer impact of releases — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `support.trends`, `release.checklists`, `code.pull-requests`, `incidents.escalations`, `support.tickets`

## Summary
- **Main finding:** of 13 release × product pairings, 4 moved worse and none better. Only mobile-4.2.0 is a sharp step: mobile tickets went from 4.0 to 131.0 a week and CSAT fell 28.3 points, the week the analytics SDK upgrade shipped. The other three sit on support trends that were already rising or overlap other releases, so they are leads to check, not findings. Every pairing is a correlation, not a cause.
- **Headline numbers:** pairings 13, worse 4, better 0 (`support.trends`, `release.checklists`, `code.pull-requests`); mobile-4.2.0 tickets +3175%, CSAT -28.3 points; growth-2026.08.1 dashboard tickets +34% (`support.trends`).
- **Decisions asked for:** none from this report; it asks two checks. Mobile lead: confirm the crash tickets name 4.2.0 (they very likely do: INC-252). Growth lead: check whether the dashboard tickets since 2026-08-10 are about the activity feed changed in that release.
- **Open questions:** payments support has risen since July across three Ledger releases; is it one change or the CFR climb in general? (Ledger lead)

Scope: the `impact` mode only. Releases not shipped yet, so nothing to line up: auth-v2-cutover, checkout-2026.09.22 (`release.checklists`).

## Customer impact

**Test (fixed before the data was read)**

| Term | Definition |
|---|---|
| event | a release live on or before today (`release.checklists`, plus releases named by released PRs) |
| products | the products whose repos the release's PRs touched (by team when it has none) |
| before / after | up to 3 weeks before the release week / the release week and up to 2 after |
| worse / better | tickets per week up / down 25%+, or CSAT down / up 5+ points |
| caveats | already rising · short after-window · overlaps another release · a shipped PR was reverted later |

| Release | Date | Product | Tickets/week (change) | CSAT % (change) | Escalations | Signal | Caveats | Label |
|---|---|---|---|---|---|---|---|---|
| platform-2026.07.1 | 2026-07-17 | auth | +21% | -1.6 | — | no clear move | already rising | correlation, not cause |
| growth-2026.07.3 | 2026-07-21 | dashboard | +14% | -0.7 | — | no clear move | none | correlation, not cause |
| mobile-4.1.3 | 2026-07-22 | mobile-app | -9% | -0.4 | — | no clear move | none | correlation, not cause |
| ledger-2026.07.2 | 2026-07-27 | payments | +20% | -2.6 | — | no clear move | already rising; overlaps ledger-2026.08.1 | correlation, not cause |
| ledger-2026.08.1 | 2026-08-04 | payments | +21% | -3.4 | — | no clear move | overlaps ledger-2026.07.2; overlaps ledger-2026.08.2; reverted later: payments-api#487 | correlation, not cause |
| ledger-2026.08.1 | 2026-08-04 | checkout | 0% | -0.7 | — | no clear move | overlaps ledger-2026.08.2; overlaps ledger-hotfix-2026.08.21 | correlation, not cause |
| platform-2026.08.1 | 2026-08-07 | auth | +11% | -1.7 | — | no clear move | overlaps platform-2026.07.1; reverted later: auth-service#412 | correlation, not cause |
| growth-2026.08.1 | 2026-08-10 | dashboard | 8.0 → 10.7 (+34%) | 81.0 → 78.8 (-2.2) | 0 → 0 | **worse** | overlaps growth-2026.07.3; overlaps growth-2026.08.3 | correlation, not cause |
| ledger-2026.08.2 | 2026-08-18 | payments | 12.0 → 15.5 (+29%) | 83.3 → 77.9 (-5.4) | 1 → 1 | **worse** | already rising; overlaps ledger-2026.07.2; overlaps ledger-2026.08.1 | correlation, not cause |
| ledger-2026.08.2 | 2026-08-18 | checkout | +4% | -0.8 | — | no clear move | overlaps ledger-2026.08.1; overlaps ledger-hotfix-2026.08.21; reverted later: web-checkout#241 | correlation, not cause |
| ledger-hotfix-2026.08.21 | 2026-08-21 | checkout | +4% | -0.8 | — | no clear move | overlaps ledger-2026.08.1; overlaps ledger-2026.08.2 | correlation, not cause |
| growth-2026.08.3 | 2026-08-24 | dashboard | 9.0 → 13.0 (+44%) | 80.3 → 77.0 (-3.3) | 0 → 0 | **worse** | already rising; short after-window; overlaps growth-2026.08.1; reverted later: growth-web#661 | correlation, not cause |
| mobile-4.2.0 | 2026-08-26 | mobile-app | 4.0 → 131.0 (+3175%) | 86.3 → 58.0 (-28.3) | 1 → 1 | **worse** | short after-window; reverted later: mobile-app#314 | correlation, not cause |

Worse rows show before → after; the others show the change only. Escalations are shown for the worse rows.

**Reading the worse pairings**

### mobile-4.2.0 / mobile-app — worse
- **What moved:** tickets from 4.0 to 131.0 a week, CSAT from 86.3% to 58.0%, in the release week itself.
- **What else could explain it:** little. No other mobile release overlaps, and the tickets were flat before. The after-window is one week, so the size of the move is not settled yet.
- **What would confirm it:** crash tickets that name 4.2.0, and the crash rate by app version (INC-252 already records the crash spike on 4.2.0). The SDK upgrade `mobile-app#314` was reverted later; tickets falling once users are back on 4.1.3 would close it. Mobile lead.

### ledger-2026.08.2 / payments — worse
- **What moved:** tickets from 12.0 to 15.5 a week (+29%), CSAT down 5.4 points.
- **What else could explain it:** payments tickets were already rising every week before the release, and two earlier Ledger releases sit inside the same windows. This looks like the slow climb that tracks Ledger's change failure rate, not one release.
- **What would confirm it:** payment tickets tagged with the feature or the release; the confirmation-delay error rate before and after 2026-08-18. Ledger lead.

### growth-2026.08.1 / dashboard — worse
- **What moved:** tickets from 8.0 to 10.7 a week (+34%); CSAT down 2.2 points, under the test's bar.
- **What else could explain it:** growth-2026.08.3 shipped inside the after-window, so the two can't be told apart.
- **What would confirm it:** dashboard tickets about slow loading since 2026-08-10, and page load time by account size. The release carried an activity-feed change that loads comments with each post, which fits the N+1 cause in the slow-dashboard cluster. A lead, not proof. Growth lead.

### growth-2026.08.3 / dashboard — worse
- **What moved:** tickets from 9.0 to 13.0 in one week.
- **What else could explain it:** the dashboard tickets were already rising after growth-2026.08.1, and there is only one week of data after. Most likely the same trend, not this release.
- **What would confirm it:** another week or two of data; the referral banner it shipped (`growth-web#661`) was reverted, but the revert has not shipped yet.

**No clear move:** the other nine pairings, including the auth releases (auth tickets drift up slowly, with no step at either release) and the checkout releases (escalation ESC-112 came the day after ledger-2026.08.2, but weekly tickets did not move and the decline-code change was reverted by a hotfix three days later). No mark the test can see is not the same as no effect.

Most worth investigating: growth-2026.08.1 and the dashboard, because nobody owns the slow-dashboard cluster yet. Growth lead to check the tickets this week.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| impact.events | shipped releases lined up | 11 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.events` |
| impact.not-shipped | releases not shipped yet | auth-v2-cutover, checkout-2026.09.22 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.not-shipped` |
| impact.pairings | release x product pairings | 13 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.pairings` |
| impact.worse | pairings that moved worse | 4 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.worse` |
| impact.worse-pairings | which | growth-2026.08.1 / dashboard, ledger-2026.08.2 / payments, growth-2026.08.3 / dashboard, mobile-4.2.0 / mobile-app | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.worse-pairings` |
| impact.better | pairings that moved better | 0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.better` |
| impact.platform-2026.07.1.auth.tickets-change-pct | platform-2026.07.1 / auth: tickets change (%) | 21 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.07.1.auth.tickets-change-pct` |
| impact.platform-2026.07.1.auth.csat-change | platform-2026.07.1 / auth: CSAT change (points) | -1.6 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.07.1.auth.csat-change` |
| impact.platform-2026.07.1.auth.signal | platform-2026.07.1 / auth: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.07.1.auth.signal` |
| impact.platform-2026.07.1.auth.caveats | platform-2026.07.1 / auth: caveats | already rising | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.07.1.auth.caveats` |
| impact.growth-2026.07.3.dashboard.tickets-change-pct | growth-2026.07.3 / dashboard: tickets change (%) | 14 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.07.3.dashboard.tickets-change-pct` |
| impact.growth-2026.07.3.dashboard.csat-change | growth-2026.07.3 / dashboard: CSAT change (points) | -0.7 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.07.3.dashboard.csat-change` |
| impact.growth-2026.07.3.dashboard.signal | growth-2026.07.3 / dashboard: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.07.3.dashboard.signal` |
| impact.growth-2026.07.3.dashboard.caveats | growth-2026.07.3 / dashboard: caveats | none | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.07.3.dashboard.caveats` |
| impact.mobile-4.1.3.mobile-app.tickets-change-pct | mobile-4.1.3 / mobile-app: tickets change (%) | -9 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.1.3.mobile-app.tickets-change-pct` |
| impact.mobile-4.1.3.mobile-app.csat-change | mobile-4.1.3 / mobile-app: CSAT change (points) | -0.4 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.1.3.mobile-app.csat-change` |
| impact.mobile-4.1.3.mobile-app.signal | mobile-4.1.3 / mobile-app: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.1.3.mobile-app.signal` |
| impact.mobile-4.1.3.mobile-app.caveats | mobile-4.1.3 / mobile-app: caveats | none | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.1.3.mobile-app.caveats` |
| impact.ledger-2026.07.2.payments.tickets-change-pct | ledger-2026.07.2 / payments: tickets change (%) | 20 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.07.2.payments.tickets-change-pct` |
| impact.ledger-2026.07.2.payments.csat-change | ledger-2026.07.2 / payments: CSAT change (points) | -2.6 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.07.2.payments.csat-change` |
| impact.ledger-2026.07.2.payments.signal | ledger-2026.07.2 / payments: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.07.2.payments.signal` |
| impact.ledger-2026.07.2.payments.caveats | ledger-2026.07.2 / payments: caveats | already rising; overlaps ledger-2026.08.1 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.07.2.payments.caveats` |
| impact.ledger-2026.08.1.payments.tickets-change-pct | ledger-2026.08.1 / payments: tickets change (%) | 21 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.payments.tickets-change-pct` |
| impact.ledger-2026.08.1.payments.csat-change | ledger-2026.08.1 / payments: CSAT change (points) | -3.4 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.payments.csat-change` |
| impact.ledger-2026.08.1.payments.signal | ledger-2026.08.1 / payments: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.payments.signal` |
| impact.ledger-2026.08.1.payments.caveats | ledger-2026.08.1 / payments: caveats | overlaps ledger-2026.07.2; overlaps ledger-2026.08.2; reverted later: payments-api#487 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.payments.caveats` |
| impact.ledger-2026.08.1.checkout.tickets-change-pct | ledger-2026.08.1 / checkout: tickets change (%) | 0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.checkout.tickets-change-pct` |
| impact.ledger-2026.08.1.checkout.csat-change | ledger-2026.08.1 / checkout: CSAT change (points) | -0.7 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.checkout.csat-change` |
| impact.ledger-2026.08.1.checkout.signal | ledger-2026.08.1 / checkout: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.checkout.signal` |
| impact.ledger-2026.08.1.checkout.caveats | ledger-2026.08.1 / checkout: caveats | overlaps ledger-2026.08.2; overlaps ledger-hotfix-2026.08.21 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.1.checkout.caveats` |
| impact.platform-2026.08.1.auth.tickets-change-pct | platform-2026.08.1 / auth: tickets change (%) | 11 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.08.1.auth.tickets-change-pct` |
| impact.platform-2026.08.1.auth.csat-change | platform-2026.08.1 / auth: CSAT change (points) | -1.7 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.08.1.auth.csat-change` |
| impact.platform-2026.08.1.auth.signal | platform-2026.08.1 / auth: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.08.1.auth.signal` |
| impact.platform-2026.08.1.auth.caveats | platform-2026.08.1 / auth: caveats | overlaps platform-2026.07.1; reverted later: auth-service#412 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.platform-2026.08.1.auth.caveats` |
| impact.growth-2026.08.1.dashboard.tickets-before | growth-2026.08.1 / dashboard: tickets per week before | 8.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.tickets-before` |
| impact.growth-2026.08.1.dashboard.tickets-after | growth-2026.08.1 / dashboard: tickets per week after | 10.7 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.tickets-after` |
| impact.growth-2026.08.1.dashboard.tickets-change-pct | growth-2026.08.1 / dashboard: tickets change (%) | 34 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.tickets-change-pct` |
| impact.growth-2026.08.1.dashboard.csat-before | growth-2026.08.1 / dashboard: CSAT before (%) | 81.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.csat-before` |
| impact.growth-2026.08.1.dashboard.csat-after | growth-2026.08.1 / dashboard: CSAT after (%) | 78.8 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.csat-after` |
| impact.growth-2026.08.1.dashboard.csat-change | growth-2026.08.1 / dashboard: CSAT change (points) | -2.2 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.csat-change` |
| impact.growth-2026.08.1.dashboard.escalations-before | growth-2026.08.1 / dashboard: escalations before | 0 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.escalations-before` |
| impact.growth-2026.08.1.dashboard.escalations-after | growth-2026.08.1 / dashboard: escalations after | 0 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.escalations-after` |
| impact.growth-2026.08.1.dashboard.signal | growth-2026.08.1 / dashboard: signal | worse | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.signal` |
| impact.growth-2026.08.1.dashboard.caveats | growth-2026.08.1 / dashboard: caveats | overlaps growth-2026.07.3; overlaps growth-2026.08.3 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.1.dashboard.caveats` |
| impact.ledger-2026.08.2.payments.tickets-before | ledger-2026.08.2 / payments: tickets per week before | 12.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.tickets-before` |
| impact.ledger-2026.08.2.payments.tickets-after | ledger-2026.08.2 / payments: tickets per week after | 15.5 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.tickets-after` |
| impact.ledger-2026.08.2.payments.tickets-change-pct | ledger-2026.08.2 / payments: tickets change (%) | 29 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.tickets-change-pct` |
| impact.ledger-2026.08.2.payments.csat-before | ledger-2026.08.2 / payments: CSAT before (%) | 83.3 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.csat-before` |
| impact.ledger-2026.08.2.payments.csat-after | ledger-2026.08.2 / payments: CSAT after (%) | 77.9 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.csat-after` |
| impact.ledger-2026.08.2.payments.csat-change | ledger-2026.08.2 / payments: CSAT change (points) | -5.4 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.csat-change` |
| impact.ledger-2026.08.2.payments.escalations-before | ledger-2026.08.2 / payments: escalations before | 1 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.escalations-before` |
| impact.ledger-2026.08.2.payments.escalations-after | ledger-2026.08.2 / payments: escalations after | 1 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.escalations-after` |
| impact.ledger-2026.08.2.payments.signal | ledger-2026.08.2 / payments: signal | worse | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.signal` |
| impact.ledger-2026.08.2.payments.caveats | ledger-2026.08.2 / payments: caveats | already rising; overlaps ledger-2026.07.2; overlaps ledger-2026.08.1 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.payments.caveats` |
| impact.ledger-2026.08.2.checkout.tickets-change-pct | ledger-2026.08.2 / checkout: tickets change (%) | 4 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.checkout.tickets-change-pct` |
| impact.ledger-2026.08.2.checkout.csat-change | ledger-2026.08.2 / checkout: CSAT change (points) | -0.8 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.checkout.csat-change` |
| impact.ledger-2026.08.2.checkout.signal | ledger-2026.08.2 / checkout: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.checkout.signal` |
| impact.ledger-2026.08.2.checkout.caveats | ledger-2026.08.2 / checkout: caveats | overlaps ledger-2026.08.1; overlaps ledger-hotfix-2026.08.21; reverted later: web-checkout#241 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-2026.08.2.checkout.caveats` |
| impact.ledger-hotfix-2026.08.21.checkout.tickets-change-pct | ledger-hotfix-2026.08.21 / checkout: tickets change (%) | 4 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-hotfix-2026.08.21.checkout.tickets-change-pct` |
| impact.ledger-hotfix-2026.08.21.checkout.csat-change | ledger-hotfix-2026.08.21 / checkout: CSAT change (points) | -0.8 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-hotfix-2026.08.21.checkout.csat-change` |
| impact.ledger-hotfix-2026.08.21.checkout.signal | ledger-hotfix-2026.08.21 / checkout: signal | no clear move | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-hotfix-2026.08.21.checkout.signal` |
| impact.ledger-hotfix-2026.08.21.checkout.caveats | ledger-hotfix-2026.08.21 / checkout: caveats | overlaps ledger-2026.08.1; overlaps ledger-2026.08.2 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.ledger-hotfix-2026.08.21.checkout.caveats` |
| impact.growth-2026.08.3.dashboard.tickets-before | growth-2026.08.3 / dashboard: tickets per week before | 9.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.tickets-before` |
| impact.growth-2026.08.3.dashboard.tickets-after | growth-2026.08.3 / dashboard: tickets per week after | 13.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.tickets-after` |
| impact.growth-2026.08.3.dashboard.tickets-change-pct | growth-2026.08.3 / dashboard: tickets change (%) | 44 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.tickets-change-pct` |
| impact.growth-2026.08.3.dashboard.csat-before | growth-2026.08.3 / dashboard: CSAT before (%) | 80.3 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.csat-before` |
| impact.growth-2026.08.3.dashboard.csat-after | growth-2026.08.3 / dashboard: CSAT after (%) | 77.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.csat-after` |
| impact.growth-2026.08.3.dashboard.csat-change | growth-2026.08.3 / dashboard: CSAT change (points) | -3.3 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.csat-change` |
| impact.growth-2026.08.3.dashboard.escalations-before | growth-2026.08.3 / dashboard: escalations before | 0 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.escalations-before` |
| impact.growth-2026.08.3.dashboard.escalations-after | growth-2026.08.3 / dashboard: escalations after | 0 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.escalations-after` |
| impact.growth-2026.08.3.dashboard.signal | growth-2026.08.3 / dashboard: signal | worse | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.signal` |
| impact.growth-2026.08.3.dashboard.caveats | growth-2026.08.3 / dashboard: caveats | already rising; short after-window; overlaps growth-2026.08.1; reverted later: growth-web#661 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.growth-2026.08.3.dashboard.caveats` |
| impact.mobile-4.2.0.mobile-app.tickets-before | mobile-4.2.0 / mobile-app: tickets per week before | 4.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.tickets-before` |
| impact.mobile-4.2.0.mobile-app.tickets-after | mobile-4.2.0 / mobile-app: tickets per week after | 131.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.tickets-after` |
| impact.mobile-4.2.0.mobile-app.tickets-change-pct | mobile-4.2.0 / mobile-app: tickets change (%) | 3175 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.tickets-change-pct` |
| impact.mobile-4.2.0.mobile-app.csat-before | mobile-4.2.0 / mobile-app: CSAT before (%) | 86.3 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.csat-before` |
| impact.mobile-4.2.0.mobile-app.csat-after | mobile-4.2.0 / mobile-app: CSAT after (%) | 58.0 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.csat-after` |
| impact.mobile-4.2.0.mobile-app.csat-change | mobile-4.2.0 / mobile-app: CSAT change (points) | -28.3 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.csat-change` |
| impact.mobile-4.2.0.mobile-app.escalations-before | mobile-4.2.0 / mobile-app: escalations before | 1 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.escalations-before` |
| impact.mobile-4.2.0.mobile-app.escalations-after | mobile-4.2.0 / mobile-app: escalations after | 1 | `incidents.escalations`, `support.trends` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.escalations-after` |
| impact.mobile-4.2.0.mobile-app.signal | mobile-4.2.0 / mobile-app: signal | worse | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.signal` |
| impact.mobile-4.2.0.mobile-app.caveats | mobile-4.2.0 / mobile-app: caveats | short after-window; reverted later: mobile-app#314 | `support.trends`, `release.checklists`, `code.pull-requests` | `python scripts/release-impact.py --fact impact.mobile-4.2.0.mobile-app.caveats` |
