> Baseline run on the pre-config skills (commit 49b3387), mock data, today = 2026-09-01.

# FinOps review — as of 2026-08-31 (fixture `as_of`); report date 2026-09-01

Scope: default (YTD + latest month). Sources: `finops/cloud-spend.json`, `finops/unit-economics.json`, `finops/commitments.json`, `finops/waste.json`, `vendors/vendors.json`, `org.json`, plus `calendar/business-events.json` and `okrs/okrs.json` for decision dates and OKR links (README conventions: USD, ISO dates).

**Bottom line:** The August bill is $248k vs a $210k budget (+$38k, +18.1%). The overage is real but it is mostly volume, not unit-cost drift: cost per transaction fell 9.4-9.5% while transactions grew 29%. Cleaning up identified waste ($22.8k/mo) does NOT get the department back to budget (still +$15.2k, +7.2%). The biggest dollar exposure on the clock is the compute Savings Plan expiring 2026-09-30 (+$25k/mo if it lapses); the earliest deadline is the Datawatch notice on 2026-09-11.

---

## 1. Budget variance

### 1.1 Department: actual vs budget (budget is $210,000/month, department level only)

| Month | Actual | Budget | Variance $ | Variance % | MoM change |
|---|---|---|---|---|---|
| 2026-05 | $212,000 | $210,000 | +$2,000 | +1.0% | n/a (first month on file) |
| 2026-06 | $220,000 | $210,000 | +$10,000 | +4.8% (fixture: 5) | +$8,000 (+3.8%) |
| 2026-07 | $235,000 | $210,000 | +$25,000 | +11.9% (fixture: 12) | +$15,000 (+6.8%) |
| **2026-08 (latest)** | **$248,000** | $210,000 | **+$38,000** | **+18.1% (fixture: 18)** | +$13,000 (+5.5%) |
| May to Aug | +$36,000 (+17.0%) | | | | |

| YTD (2026-01 to 2026-08) | Actual | Budget | Variance $ | Variance % |
|---|---|---|---|---|
| YTD | $1,712,000 | $1,680,000 | +$32,000 | +1.9% (fixture: 2) |
| Jan-Apr (derived: 1,712k minus May-Aug 915k) | $797,000 | $840,000 | -$43,000 | -5.1% |
| May-Aug | $915,000 | $840,000 | +$75,000 | +8.9% |

Trend read: the YTD number (+1.9%) hides the problem. Jan-Apr banked $43k of underspend; since then the overage has grown every month (+1.0%, +4.8%, +11.9%, +18.1%). Jun-Aug alone is +$73k over. This is OKR **O3-KR2** (stay within +/-5% of budget): current 18, target 5, status at-risk.

Flat-run-rate projection (derived, not in the fixture): if Sep-Dec stay at the August level ($248k x 4 = $992k), FY26 lands at $2,704k vs a $2,520k budget (8 x 210k + 4 x 210k): +$184k (+7.3%). If the Savings Plan also lapses (+$25k/mo for Oct-Dec = +$75k), +$259k (+10.3%).

### 1.2 By squad (no per-squad budget exists, so: actual and change since first month on file)

| Squad | May | Aug (latest) | Change May to Aug | % change | Aug MoM (Jul to Aug) | Share of Aug |
|---|---|---|---|---|---|---|
| Platform | $88,000 | $95,000 | +$7,000 | +8.0% | +$3,000 | 38.3% |
| Growth | $62,000 | $82,000 | **+$20,000** | **+32.3%** | +$4,000 | 33.1% |
| Ledger | $42,000 | $41,000 | -$1,000 | -2.4% | -$3,000 | 16.5% |
| Mobile | $20,000 | $30,000 | +$10,000 | +50.0% | +$9,000 | 12.1% |
| Total | $212,000 | $248,000 | +$36,000 | +17.0% | +$13,000 | 100% |

### 1.3 By service (same basis)

| Service | May | Aug (latest) | Change | % change | Aug MoM |
|---|---|---|---|---|---|
| compute | $108,000 | $128,000 | **+$20,000** | +18.5% | +$6,000 |
| managed_db | $42,000 | $45,000 | +$3,000 | +7.1% | +$1,000 |
| data_transfer | $20,000 | $25,000 | +$5,000 | +25.0% | +$2,000 |
| observability_passthrough | $14,000 | $15,000 | +$1,000 | +7.1% | $0 |
| storage | $15,000 | $18,000 | +$3,000 | +20.0% | +$1,000 |
| ci | $6,000 | $8,000 | +$2,000 | +33.3% | +$1,000 |
| other | $7,000 | $9,000 | +$2,000 | +28.6% | +$2,000 |
| Total | $212,000 | $248,000 | +$36,000 | +17.0% | +$13,000 |

Both cuts reconcile to the same +$36k. The $20k compute increase equals the $20k Growth increase.

### 1.4 Top 3 drivers of the delta

| # | Driver | Delta | Trend or one-off? | Evidence |
|---|---|---|---|---|
| 1 | **Growth non-prod compute** (24/7 environments, no auto-shutdown) | +$20,000 (non-prod compute $22k to $42k, May to Aug) | **Trend** | `drivers[0]`; Growth squad +$20k; compute service +$20k |
| 2 | **Mobile Aug spike** (device-farm run for the 4.2.0 release) | +$10,000 May to Aug; +$9,000 in Aug alone (21k to 30k) | **One-off** | `drivers[2]`; `ytd.note`. The ~$9k one-off size is my derivation (Jul to Aug Mobile change), not stated in the fixture |
| 3 | **Data transfer creep** with transaction volume | +$5,000 (+25%) | **Trend, volume-driven (expected)** | `drivers[1]`; tracks unit economics (transactions +29%) |

Also noted: Platform is +$7k (+8.0%) with no explanation in the fixtures; it is the 3rd-largest squad delta and the largest squad by spend. Worth a question to Tomás Guerrero, not an assumption.

Normalised view (derived): removing the ~$9k Mobile one-off, August is ~$239k, +$29k (+13.8%) over budget. The overage is still a trend problem, not a one-off problem.

Fixture inconsistency to know about: `drivers` says Growth non-prod compute rose $22k to $42k (+$20k); `waste.json` says the idle-24/7 portion rose ~$8k to ~$18k (+$10k). They are different scopes (all non-prod compute vs the idle-and-shuttable part), so the +$10k gap is Growth non-prod growth that is not classed as waste.

---

## 2. Unit economics

| Month | Cloud cost | Transactions | Active customers | Cost / transaction | Cost / active customer |
|---|---|---|---|---|---|
| 2026-05 | $212,000 | 4,800,000 | 120,000 | $0.0442 | $1.77 |
| 2026-06 | $220,000 | 5,100,000 | 124,000 | $0.0431 | $1.77 |
| 2026-07 | $235,000 | 5,600,000 | 129,000 | $0.0420 | $1.82 |
| 2026-08 | $248,000 | 6,200,000 | 135,000 | $0.0400 | $1.84 |
| **May to Aug** | **+17.0%** | **+29.2%** | **+12.5%** | **-9.5% (fixture rounding; -9.4% from raw 212k/4.8M)** | **+4.0% ($1.77 to $1.84)** |

**Plain-English read:** Total spend is up 17%, volume is up 29%, and unit cost per transaction is down about 9.5%. The bill is up because the business is bigger, not because each transaction got more expensive. At the May unit cost, August volume would have cost about $274k (6.2M x $0.04417); actual is $248k, so efficiency is already saving about $26k/mo (derived). Cost per active customer is slightly up (+4.0%), which is worth watching but is not alarming; customers grew slower (+12.5%) than transactions (+29%).

The budget, though, is flat at $210k and was not scaled for volume, so the variance against budget is real. The fixable part is the non-prod waste line (section 3). O3-KR1 (cost per transaction from $0.042 to $0.038): current $0.0400, target $0.038, status on-track.

If all identified waste ($32k/mo gross) were removed, August cost per transaction would be about $0.0348 ((248k - 32k) / 6.2M, derived), already below the $0.038 target.

Answer to the board question "why is the cloud bill up?": volume, plus a fixable non-prod waste line. Not unit inefficiency.

---

## 3. Optimization list

Ranking method: recoverable $/month divided by effort, with effort scored low = 1, medium = 2 (my scoring; the fixture only gives low/medium). Datapipe and Ledger-orphans recoverable equal the full monthly figure (fixture `recoverable_monthly_usd` of $22,800 only reconciles if they do); the search-cluster RI is added from `commitments.json` as the on-demand commitment gap.

| Rank | Item | $/mo now | Recoverable $/mo | Owner | Effort | Risk | Score (recoverable / effort) | Fix |
|---|---|---|---|---|---|---|---|---|
| 1 | Growth non-prod envs run 24/7 (`growth-nonprod-247`) | $18,000 | **$12,000** | Dana Whitfield | low | low | 12,000 | Scheduled shutdown 8pm-8am weekdays, off weekends, on-demand wake. Blocks O3-KR2 |
| 2 | Oversized CI runners (`platform-ci-runners-oversized`) | $6,000 | $3,500 | Tomás Guerrero | low | medium | 3,500 | 16xlarge to 8xlarge with autoscaling; benchmark p95 build time first. Tied to ADR-017 / GitFlow CI renewal (2026-12-02) |
| 3= | Orphaned load balancers and unattached volumes (`ledger-orphaned-resources`) | $2,500 | $2,500 | Priya Raman | low | none | 2,500 | Delete; snapshot volumes 30 days first |
| 3= | Search cluster 100% on-demand (commitment gap, `search-cluster-ondemand`) | $12,000 eligible | $2,500 | Marc Gardiner (inferred: no owner in fixture; he owns the CloudBase agreement and the 2026-09-30 budget decision) | low (assumed) | low (assumed) | 2,500 | Add a 1-year RI; ~$30k/yr saving. Fold into budget submission |
| 5 | Legacy pipeline double-writes (`datapipe-double-write`) | $4,000 | $4,000 | Dana Whitfield | medium | medium | 2,000 | Confirm no consumers, cut the DataPipe write, do not renew DataPipe (2027-02-01; notice 2026-12-03) |
| 6 | Over-provisioned mobile build cache (`mobile-build-cache-overprovisioned`) | $1,500 | $800 | Kai Nakamura | low | low | 800 | Halve the cluster |

Totals:

| | $/month | $/year |
|---|---|---|
| Gross waste in `waste.json` (18,000 + 6,000 + 4,000 + 2,500 + 1,500) | $32,000 | $384,000 |
| Recoverable from `waste.json` (12,000 + 3,500 + 4,000 + 2,500 + 800) | **$22,800** | $273,600 |
| Plus search-cluster RI | $2,500 | $30,000 |
| Recoverable incl. search RI | $25,300 | $303,600 |

Note: Growth's non-prod waste alone is $12k of the $22.8k (52.6%) and is owned by one person (Dana Whitfield, who owns 2 of the 5 waste items: $16k of $22.8k recoverable, 70%).

**Can waste cleanup alone get back to budget? No.**

| | Monthly spend | vs $210k budget |
|---|---|---|
| August actual | $248,000 | +$38,000 (+18.1%) |
| After recovering $22,800 waste | $225,200 | **+$15,200 (+7.2%)** (fixture: ~7%) |
| After also the Savings Plan's extra coverage ($6,336, against August's run-rate) | $218,864 | +$8,864 (+4.2%) |
| After also adding search RI ($2,500) | $216,364 | **+$6,364 (+3.0%)** (fixture: ~$6.4k, ~3%) |
| After also Datawatch right-size ($4,983/mo, off the observability passthrough line from the 2026-10-26 renewal) | $211,381 | +$1,381 (+0.7%) (fixture: ~$1.4k, ~1%) |

Waste cleanup recovers 60% of the $38k overage ($22.8k / $38k). It would still leave O3-KR2 outside its +/-5% band (7.2% vs 5%) on its own. Adding the Savings Plan's extra coverage and the search RI gets inside +/-5% (3.0%) but not to budget: about $6.4k a month is still over. The Datawatch right-size takes it to within about $1.4k. Only savings against today's bill are counted here; section 4 explains why the Savings Plan counts as $6.3k, not more.

---

## 4. Commitment and vendor decisions

Today is 2026-09-01. FY27 budget submission deadline and the Savings Plan decision are both **2026-09-30** (owner Marc Gardiner) and coincide.

### 4.1 Cloud commitments

| Instrument | Coverage now | Recommendation on file | $ effect | Measured against | Deadline | Days left | OKR |
|---|---|---|---|---|---|---|---|
| **Compute Savings Plan** (1-yr, $66k/mo committed on $128k/mo eligible compute) | 52% | Re-up as 3-year at 70% coverage | ~**$76k/yr** (~$6.3k/mo) against today's bill; ~$376k/yr (~$31.4k/mo) against letting it lapse | **Today's bill** for the first figure (only the extra 18 points of coverage count); a lapse to full on-demand for the second | Expires and decision due **2026-09-30** | 29 | **O3-KR3** (coverage target 70; baseline 55, current 52, behind) |
| Compute SP: cost of doing nothing | Drops to ~0% on expiry | n/a | **+~$25k/mo (+$300k/yr)** added to the bill from 2026-10-01; +$75k in FY26 (Oct-Dec) | Today's bill | 2026-09-30 | 29 | O3-KR3, O3-KR2 |
| **Search cluster** (no commitment) | 0% on $12k/mo eligible | Add 1-year RI | ~**$30k/yr** (~$2.5k/mo) | **Today's bill** (usage is 100% on-demand now), so this one is a true reduction | Decision due **2026-09-30** (fold into budget submission) | 29 | none |
| Managed DB RIs (3-yr) | 80% on $45k/mo | No action, runs to 2028-03-15 | none | n/a | none | n/a | none |

What each saving is measured against, and what that means for the overage:

- **Savings Plan:** today's bill already has 52% coverage in it. Re-upping at the same level mainly avoids the +$25k/mo rise (protecting the bill from getting worse); it does not by itself bring August's $248k down. Only the extra coverage (52% to 70%) lowers today's bill: 18% x $128k x 27.5% = about $6.3k/mo. The 27.5% discount is the fixture's stated assumption (the rate the current plan gives, which is what makes the $25k lapse figure); a 3-year term usually discounts more, so treat $6.3k/mo as a floor. Against letting the plan lapse, the 70% plan is worth about $31.4k/mo (the $25k avoided plus the $6.3k).
- **Search RI:** counts fully against today's bill ($2.5k/mo).
- **Sizing risk on the 3-year term (derived):** eligible compute of $128k/mo includes the Growth non-prod growth (+$20k since May, of which ~$12k/mo is shuttable waste). A 70% plan sized on $128k is ~$89.6k/mo of eligible usage; sized on a cleaned-up ~$116k baseline it is ~$81.2k. Do the Growth shutdown first or size the plan on the post-cleanup baseline, so a 3-year commitment is not locked to waste. The fixture does not give the total $ commitment of the 3-year plan; get that figure before signing.

### 4.2 Vendor renewals (auto-renew means "do nothing" has a price)

| Vendor | Annual cost | Utilisation | Notice deadline | Renewal date | Auto-renew | Owner | Decision and price of doing nothing |
|---|---|---|---|---|---|---|---|
| **Datawatch** | $180,000 ($65,000 platform fee + 250 seats x $460) | 40% (100 of 250 seats) | **2026-09-11** (10 days) | 2026-10-26 | yes | Tomás Guerrero | Cut 250 to 120 seats ($120,200), saves $59,800/yr (~$5k/mo). Do nothing: renews at full $180k. Billed through the cloud marketplace: it *is* the observability_passthrough line ($15k/mo), so the saving comes off the cloud bill and the contract is counted once. Falls the Friday before the 2026-09-15 FY27 kickoff |
| FeatureGate | $36,000 | 83% | 2026-09-11 | 2026-09-25 | yes | Dana Whitfield | Likely straight renewal; no decision started; rolls over silently |
| CrashScope | $30,000 | 72% | 2026-09-10 (9 days) | 2026-10-10 | yes | Kai Nakamura | Renew; make crash-rate alerting setup a renewal condition (INC-252) |
| GitFlow CI | $96,000 | n/a | 2026-11-02 | 2026-12-02 | yes | Tomás Guerrero | Review after INC-247; evaluate ephemeral self-hosted runners; links ADR-017 and the CI runner waste item |
| DataPipe | $72,000 | n/a | 2026-12-03 | 2027-02-01 | no | Dana Whitfield | Cut the double-write first (waste item #5), then do not renew |
| PagerAlert | $24,000 | 90% | 2026-12-16 | 2027-01-15 | no | Tomás Guerrero | Straight renewal |
| DesignHub | $18,000 (50/50 with Design) | 95% | 2026-11-16 | 2026-12-01 | yes | Shared with Design | No action |
| CloudBase (master agreement) | $2,900,000 | n/a | 2027-04-01 | 2027-06-30 | no | Marc Gardiner | Not up until FY27; near-term decision is the Savings Plan |

Vendor deadlines in the next 30 days: CrashScope 2026-09-10, Datawatch and FeatureGate 2026-09-11 (both Friday before kickoff), then Savings Plan / search RI / budget submission 2026-09-30.

### 4.3 Total cost of engineering context (`org.json`; indicative, possible overlap noted)

| Item | Monthly | Annualised |
|---|---|---|
| People (27 engineers, 4 squads) | $670,000 | $8,040,000 |
| Cloud (Aug run-rate) | $248,000 | $2,976,000 |
| Vendors excluding CloudBase, and Datawatch (already in the cloud bill as observability_passthrough) (36k + 96k + 24k + 30k + 18k + 72k) | $23,000 | $276,000 |
| **Total (indicative)** | **~$941,000** | **~$11,292,000** |

Cloud is ~26.4% of this total (people 71.2%, vendors 2.4%). Cloud spend per engineer is ~$9.2k/month ($248k / 27). Datawatch is counted once, inside the cloud line. Overlap caveat: DataPipe may sit partly in cloud spend. The Aug cloud run-rate ($2.976M) is above the $2.9M CloudBase annual agreement value; the contract terms are not in the fixtures, so no conclusion is drawn.

---

## 5. Board paragraph (for `exec-brief --audience board`)

Engineering's infrastructure bill is about 18% over budget for August, but nearly all of the increase comes from the business growing: the number of transactions we process is up 29% since May while the cost of each transaction has fallen about 9%, which puts us on track for our efficiency target. The part that is genuine waste is a set of test environments that run around the clock with nobody using them overnight or at weekends; fixing that alone returns roughly $12k a month, and the full cleanup list returns about $23k a month, which brings us to within about 7% of budget rather than all the way back. The single biggest lever is the renewal of our long-term compute discount agreement, which expires on 30 September: if we do not renew it we pay roughly $25k a month more from October. Renewing it at a higher coverage level saves a further $6k or so a month; with the cleanup and a smaller discount on our search servers that brings us to about 3% over budget, and trimming an under-used monitoring licence takes us to within about 1%. That decision falls on the same day as the FY27 budget submission.

---

## 6. Most time-sensitive decisions

| Order | Decision | Deadline | Why it is on the clock | Owner |
|---|---|---|---|---|
| 1 | **Datawatch seat right-size (250 to 120)** | **2026-09-11** (Friday, 10 days) | Notice deadline; auto-renews 2026-10-26 at $180k; ~$60k/yr saving. Same day as FeatureGate notice; decide during FY27 kickoff prep (2026-09-15 kickoff) | Tomás Guerrero (decision with Marc) |
| 2 | **Compute Savings Plan re-up (3-yr, 70%)** plus search-cluster RI | **2026-09-30** (29 days) | Plan expires; doing nothing is +$25k/mo from October; coincides with FY27 budget submission, which must reflect it. Largest dollar impact | Marc Gardiner |
| 3 | Growth non-prod shutdown schedule | Start now, before the Savings Plan is sized | Largest single recoverable ($12k/mo); shrinks the compute baseline the 3-year plan is sized on | Dana Whitfield |

**Most time-sensitive: Datawatch notice, 2026-09-11 (earliest hard deadline, also CrashScope 2026-09-10). Largest dollar decision: Savings Plan re-up, 2026-09-30.**
