> Baseline run on the pre-config skills (commit 49b3387), mock data, today = 2026-09-01.

# Exec brief — Q3-2026 (quarter, as of 2026-09-01) — audience: Board

Prepared for the Q4 Board meeting on 2026-10-15. Data is as of 2026-09-01 (OKRs, risks, security) and 2026-08-31 (spend).

> Timing note: the board meets after the launch go/no-go (2026-09-15), the launch date (2026-09-22), the Savings Plan and budget deadlines (2026-09-30) and the SOC 2 remediation deadline (2026-10-01). The VP review (QBR, 2026-10-06) also comes first. So the "asks" below are written as: decide now with the VP/CTO, then the board hears the outcome. Refresh this pack before 2026-10-15.

---

## 1. OKR scorecard

**1 of 8 key results is on track.** 1 is at risk, 6 are behind. Owner-stated statuses: 1 on-track, 2 at-risk, 4 behind, 1 not-started.

| KR | What we promised | Baseline → Now → Target | Progress to target | Owner confidence (0-10) | What the numbers say | Owner status |
|---|---|---|---|---|---|---|
| O1-KR1 | New checkout live to all customers by 2026-09-22 | 0 → 60 → 100 (% of scope done) | 60% | 5 | At risk, leaning behind (confidence gap, see below) | At risk |
| O1-KR2 | Checkout conversion up from 68.0% to 69.5% | 68.0 → 68.0 → 69.5 (%) | 0% | 3 | Behind: cannot start until the new checkout is live | Not started |
| O2-KR1 | Share of planned work finished each sprint holds at 85% | 85 → 83 → 85 (%) | Breached: 2 points under the floor (recomputed 83.3%) | 6 | Behind: 89.9% in S15, 83.3% in S18 | Behind |
| O2-KR2 | Share of releases that cause a problem stays at or under 15% | 12 → 18 → 15 (%) | Breached: 3 points over the ceiling (recomputed 17.6%) | 4 | Behind: Ledger squad 8% to 22% in four sprints | Behind |
| O2-KR3 | Time from finished code to customers at or under 48 hours | 45 → 58 → 48 (hours) | Breached: 10 hours over the ceiling (recomputed 58.4h) | 4 | Behind: Platform squad at 120h pulls the average up | Behind |
| O3-KR1 | Cloud cost per transaction down 10%, $0.042 to $0.038 | 0.042 → 0.0400 → 0.038 ($) | 50% | 8 | On track, but needs September to drop as far as August did ($0.0020) | On track |
| O3-KR2 | Monthly cloud spend within 5% of budget | 5 → 18 → 5 (% over) | Breached: 13 points over (August +18.1%) | 4 | Behind: cannot be recovered in Q3 by clean-up alone (see section 2) | At risk |
| O3-KR3 | 70% of steady compute covered by the long-term discount plan | 55 → 52 → 70 (%) | -20% (moved the wrong way) | 6 | Behind: depends on one decision on 2026-09-30 | Behind |

How progress is scored: for "hold" KRs (O2-KR1, O2-KR2, O2-KR3, O3-KR2) the starting point already met the target, so no percentage is computed. They are marked breached, with the gap shown. For lower-is-better KRs, progress is measured toward the ceiling.

**The one that matters most: O1-KR1.** The new checkout is a chain of four pieces that must each finish before the next can, and the first one (the shared sign-in component, 70% done) is due 2026-09-11, four weeks later than first planned. That leaves 6 working days before the 2026-09-22 launch, and a 2-day soak test is also needed. A go/no-go call is due 2026-09-15; the early-warning check is that sign-in work is at 90% by 2026-09-08. The marketing campaign is booked against 2026-09-22, so a slip means paying to re-book it, and the fallback date of 2026-10-06 lands nine days before this board meeting.

**Where owner confidence is higher than the data supports** (details in appendix A): O1-KR1 (5, data supports about 3), O1-KR2 (3, about 1-2), O2-KR1 (6, about 4), O2-KR2 (4, about 2-3), O2-KR3 (4, about 2), O3-KR2 (4, about 2), O3-KR3 (6, about 5 and only if the 2026-09-30 decision is made). Surprises would all go in the downside direction. O3-KR1 is the only KR where owner and data agree.

---

## 2. Cost vs growth

**Why is the cloud bill up?** Because volume grew much faster than the bill, plus one fixable waste line. August spend was $248,000 against a $210,000 monthly budget (+$38,000, +18.1%), up from +1% in May, +5% in June and +12% in July. Over the same May-to-August window spend rose 17.0% ($212,000 to $248,000) while transactions rose 29.2% (4.8M to 6.2M) and active customers rose 12.5%, so cost per transaction fell 9.5% ($0.0442 to $0.0400). At May's cost per transaction, August volume would have cost about $274,000, so the bill is about $26,000 lower than growth alone would predict. Cost per customer is flat to slightly up (+4.0%, $1.77 to $1.84): worth watching, not alarming.

**Why it still needs action:** the year-to-date figure ($1,712,000 vs $1,680,000 budget, +1.9%) hides the trend, because January to April ran about 5% under budget. The overage is all in the last three months. Three things drive it:
1. Growth squad test environments left running around the clock: about $22,000 to $42,000 a month since May (+$20,000). A trend, fixable. The waste file puts the idle portion at $18,000 a month with about $12,000 a month recoverable by a scheduled shutdown (low effort, low risk).
2. A one-off device-testing run for the Mobile 4.2.0 release in August: Mobile $21,000 in July to $30,000 in August (about +$9,000). Not a trend.
3. Data transfer rising with transaction volume ($20,000 to $25,000): expected, tracks growth.

**The single biggest lever:** clean-up alone does not get back to budget. All identified waste is $32,000 a month, of which $22,800 a month is recoverable. That takes August to about $225,200, still 7.2% over, outside the 5% band. Two commitment decisions help but do not close the gap. Today's bill already includes the current compute discount plan, so renewing it at higher coverage saves only the extra coverage: about $6,300 a month (about $76,000 a year) against today's bill. A one-year commitment on the steady search workload saves about $2,500 a month (about $30,000 a year). With the clean-up, that leaves August about $6,400 a month (about 3%) over budget: inside the 5% band, not back to budget. The compute plan expires 2026-09-30, the same day as the FY27 budget submission; if nobody acts, the covered compute reverts to full price, about +$25,000 a month (roughly $300,000 a year) against today's bill. Separately, trimming an under-used monitoring licence from 250 to 120 seats saves $59,800 a year (about $5,000 a month off the cloud bill, where that licence is billed); that would leave about $1,400 a month over. Its notice deadline is 2026-09-11.

**Decision on the clock:** approve the compute discount plan re-up by 2026-09-30 (recommendation on file: 3-year term at 70% coverage). Owner: Marc Gardiner.

---

## 3. Strategic risks

| Risk | Impact if unmanaged | Mitigation in flight | Ask of the board |
|---|---|---|---|
| **Unified Checkout misses the 2026-09-22 launch.** Likelihood 4 of 5, impact 4 of 5 (exposure 16, the highest on the register). A shared sign-in component is 70% done and late; three other teams are queued behind it. | Paid marketing campaign and partner communications re-booked; this quarter's conversion goal (O1-KR2) and the checkout goal (O1-KR1) both missed; FY27 pricing work (a must-do) depends on it. | Proposal on the table to dedicate one Platform engineer and ship daily for this workstream. Not yet approved. Early-warning check 2026-09-08; go/no-go 2026-09-15. Fallback launch date 2026-10-06. | **Air cover:** support a no-go decision on 2026-09-15 and the 2026-10-06 fallback if the early-warning check fails, rather than a launch on a thin safety margin. |
| **Payment problem during launch week.** Likelihood 3, impact 5 (exposure 15). Ledger's rate of problem releases went from 8% to 22% in four sprints after the embedded test engineer left in June; the new checkout also changes how card data flows and the required PCI scoping review is not yet scheduled. | Payments failures at launch hit customers and revenue directly and could affect PCI standing. | No mitigation on the register ("none in place"). Backfill role open 11 weeks against a 6-week target with no offer yet. | **Decision:** back the test-engineer hire and a PCI scoping review before launch, and treat the headcount ask in the FY27 budget (due 2026-09-30) as a priority. |
| **SOC 2 Type II exception puts about $800,000 ARR at risk.** An unreviewed emergency change during the 2026-08-25 build outage was logged as an exception. The observation period needs 6 clean consecutive months and is at month 2 with 1 exception. | 3 enterprise deals (about $800,000 ARR) are contingent on Type II; target date is 2027-02. | Remediation plan is owed to the auditor by 2026-10-01. The outage review's follow-up actions currently have no named owners and no follow-up date. | **Air cover:** hold enterprise deal timelines to the 2027-02 Type II date until the auditor responds to the plan. No budget decision needed this quarter. |

Also watched, no board action needed: 3 critical security fixes open, 2 past their deadline (22 days against 7; 14 days with no owner), being worked by engineering. The annual penetration test is 2 months overdue and unbudgeted; it will go into the FY27 budget submission on 2026-09-30.

---

## 4. Delivery (compressed)

- Headline initiative: Unified Checkout is at risk for 2026-09-22 (sign-in component 70% done, due 2026-09-11; go/no-go 2026-09-15).
- Predictability: 83% of planned sprint work was finished in the latest sprint, below the 85% goal and down from about 90% in S15.

---

## Appendix A — Confidence vs reality (jargon allowed)

| KR | Owner conf. | What the data supports | Gap and direction |
|---|---|---|---|
| O1-KR1 | 5 | All four upstream milestones must finish, then a 48h soak, before 2026-09-22. auth-service-v2 70% (due 09-11, slipped from 08-14); payment-intents-api 85% but blocked on it, with a stale 09-04 due date that is earlier than its blocker; checkout-ui 60% due 09-15, blocked; experiment-wrapper 40%, due 09-18 (was 09-11), Growth over WIP. Only 2 working days between auth-service-v2 landing and the checkout-ui date. | About 2 points too high; surprise is downside. |
| O1-KR2 | 3 | No experiments can run until GA; Q3 ends 8 days after the GA date and experiment-wrapper is 40% done. | About 1-2 points too high. |
| O2-KR1 | 6 | 83.3% vs floor 85; Growth 81% (26/32) and Platform 80% (8/10); two sprints (S19, S20) left in the quarter. | About 2 points too high. |
| O2-KR2 | 4 | 17.6% vs 15; Ledger 22% rising four sprints, Growth 19% rising, QA req unfilled, no mitigation (RISK-02). | About 1-2 points too high. |
| O2-KR3 | 4 | 58.4h vs 48; Platform 120h alone adds about 10.4h to the weighted average. Platform would need to reach about 73h to hit the target. | About 2 points too high. |
| O3-KR1 | 8 | $0.0400 now; a $0.0020 drop in September (equal to August's) is needed to land on $0.0380. Agrees with owner status. | Roughly aligned (7-8). |
| O3-KR2 | 4 | 18.1% over. Full waste recovery gets to 7.2%; adding the Mobile one-off falling away (about $9k) would give about $216,200 (+2.95%) but only if everything lands in September. | About 2 points too high. |
| O3-KR3 | 6 | Coverage 55 to 52 and drifting down; plan expires 09-30 and coverage goes to about 0% without action. Only reaches 70% if the re-up is decided and live on 09-30. | About 1 point too high; binary on one decision. |

Most likely surprise at quarter end: O1-KR1. A 6-working-day buffer, a 48h soak and three queued integrations leave no room for a further slip.

## Appendix B — Verification of "current" values against source data

| KR | `current` in OKR file | Recomputed | Note |
|---|---|---|---|
| O2-KR1 | 83 | 60/72 = 83.3% (S18 planned-weighted; completed 15+8+26+11, planned 18+10+32+12) | Agrees. S15 = 62/69 = 89.9%; S16 = 66/73 = 90.4%; S17 = 61/74 = 82.4% |
| O2-KR2 | 18 | (22x7 + 13x6 + 19x8 + 15x6)/27 = 474/27 = 17.6% | Rounded up; agrees with the KR note |
| O2-KR3 | 58 | (30x7 + 120x6 + 48x8 + 44x6)/27 = 1578/27 = 58.4h | Agrees |
| O3-KR1 | 0.0400 | 248,000 / 6,200,000 = 0.0400 | Agrees |
| O3-KR2 | 18 | 248,000 / 210,000 = +18.1% | Agrees |
| O3-KR3 | 52 | commitments file: 52% (66k committed / 128k eligible = 51.6%) | Agrees |
| O1-KR1 | 60 | Unweighted mean of 5 milestones (70, 85, 60, 40, 0) = 51%; mean of the four upstream pieces = 63.75% | 60 is not exactly reproducible; between the two. Minor. |

Data notes: (1) the waste file puts Growth non-prod waste at $18,000 a month (from about $8,000), while the spend file's driver line puts Growth non-prod compute at $22,000 to $42,000 a month; the waste line is the idle portion of a larger line. (2) The compute plan's saving against today's bill is only its extra coverage (52% to 70%): 18% of $128,000 eligible compute at the 27.5% discount the fixture states as its assumption, about $6,300 a month. Against letting the plan lapse it is worth about $31,400 a month (the avoided +$25,000 plus that). A 3-year term usually discounts more, so these are floors. (3) The monitoring licence (Datawatch) is billed through the cloud marketplace: it is the observability line on the cloud bill, counted once.

## Appendix C — Spend line (jargon allowed)

| Month | Actual | Budget | Variance | Cost per txn | Cost per customer |
|---|---|---|---|---|---|
| 2026-05 | $212,000 | $210,000 | +1% | $0.0442 | $1.77 |
| 2026-06 | $220,000 | $210,000 | +5% | $0.0431 | $1.77 |
| 2026-07 | $235,000 | $210,000 | +12% | $0.0420 | $1.82 |
| 2026-08 | $248,000 | $210,000 | +18% | $0.0400 | $1.84 |
| YTD Jan-Aug | $1,712,000 | $1,680,000 | +1.9% | | |

August by squad: Platform $95,000, Growth $82,000, Ledger $41,000, Mobile $30,000. Change since May: Growth +$20,000, Mobile +$10,000, Platform +$7,000, Ledger -$1,000 (net +$36,000). By service, change since May: compute +$20,000 ($108,000 to $128,000), data transfer +$5,000, storage +$3,000, managed database +$3,000, CI +$2,000, other +$2,000, observability +$1,000. Engineering people cost is $670,000 a month ($8.04M annualised), so cloud is about 27% of combined people + cloud cost ($248,000 of $918,000).

Optimisation list, ranked by recoverable / effort (all owners named): Growth non-prod shutdown (Dana Whitfield, $18,000 now, $12,000 recoverable, low effort, low risk); Ledger orphaned resources (Priya Raman, $2,500, $2,500, low, none); Mobile build cache (Kai Nakamura, $1,500, $800, low, low); CI runner right-size (Tomás Guerrero, $6,000, $3,500, low, medium); legacy double-write (Dana Whitfield, $4,000, $4,000, medium, medium); search-cluster commitment ($12,000 eligible, about $2,500 a month, decision 2026-09-30). Total waste $32,000 a month, recoverable $22,800.

Decisions and dates on the calendar: CrashScope notice 2026-09-10; Datawatch (cut 250 to 120 seats, about $60,000 a year) and FeatureGate (silent auto-renew 2026-09-25) notices 2026-09-11; go/no-go 2026-09-15; launch 2026-09-22; Savings Plan and FY27 budget 2026-09-30; SOC 2 remediation plan 2026-10-01; QBR 2026-10-06; Board 2026-10-15.
