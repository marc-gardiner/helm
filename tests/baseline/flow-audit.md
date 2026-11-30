> Baseline run on the pre-config skills (commit 49b3387), mock data, today = 2026-09-01.

# Flow Audit — Helm Engineering — 2026-09-01

**Scope:** all four squads (Ledger, Platform, Growth, Mobile), full history S15–S18 (S18 ended 2026-08-28). No arguments.
**Sources:** `metrics/dora.json`, `metrics/flow.json`, `metrics/standards.json`, `initiatives/unified-checkout.json`, `org.json`, plus `README.md` for through-line context. No flow-audit template exists in `templates/`; the layout follows SKILL.md.

## Reading rules used (so a re-run can match)

| Rule | Definition |
|---|---|
| Baseline | S15 value (the 4-sprint mean is shown in the detail table) |
| Arrow | Direction of change S18 vs S15. ▲ up, ▼ down, ▬ if within ±5% of S15. Arrow only says direction; "reg" says it moved the wrong way |
| Sustained trend | Every sprint-to-sprint step S15→S16→S17→S18 is worse (3 consecutive worsening steps). Per house rule, 2 points is noise |
| Emerging | Last 3 sprints (S16→S17→S18) worsen on each step, but S15→S16 did not |
| Thresholds (SKILL.md) | CFR > 15%, lead time > 48h, context-switch index > 3, WIP avg > limit. Strictly greater: a value equal to the threshold is not flagged |
| Say/do | `completed_items / planned_items` (flow.json) |

---

## 1. DORA — current sprint (S18) vs S15 baseline

Lower is better for lead time, CFR, MTTR, cycle time. Higher is better for deploy frequency and throughput.

| Squad | Deploys/wk | Lead time (h) | CFR (%) | MTTR (h) | Throughput (stories) | Cycle time (d) |
|---|---|---|---|---|---|---|
| **Ledger** | 3.5 ▼ (4.2) **reg** | 30 ▲ (20) **reg** | 22 ▲ (8) **reg, >15%** | 6.0 ▲ (3.0) **reg** | 15 ▼ (18) **reg** | 4.6 ▲ (3.2) **reg** |
| **Platform** | 0.8 ▼ (1.0) **reg** | 120 ▲ (90) **reg, >48h** | 13 ▲ (12) minor, +1pp | 20.0 ▲ (6.0) **reg, outlier** | 8 ▼ (10) **reg** | 12.0 ▲ (8.0) **reg** |
| **Growth** | 9.0 ▲ (6.0) improved | 48 ▲ (30) **reg**, at threshold | 19 ▲ (14) **reg, >15%** | 5.0 ▲ (4.0) **reg** (mild) | 26 ▲ (22) improved | 7.0 ▲ (4.0) **reg** |
| **Mobile** | 2.5 ▬ (2.5) | 44 ▲ (40) **reg** (+10%) | 15 ▲ (9) **reg**, at threshold | 18.0 ▲ (5.0) **reg, outlier** | 11 ▼ (12) **reg** | 6.0 ▲ (5.0) **reg** |

### Detail: all four sprints, 4-sprint mean, and trend class

| Squad | Metric | S15 | S16 | S17 | S18 | 4-sprint mean | Trend |
|---|---|---|---|---|---|---|---|
| Ledger | Deploys/wk | 4.2 | 4.0 | 3.8 | 3.5 | 3.875 | Sustained decline |
| Ledger | Lead time h | 20 | 22 | 26 | 30 | 24.5 | Sustained worsening |
| Ledger | CFR % | 8 | 10 | 16 | 22 | 14.0 | Sustained worsening (+14pp; >15% since S17) |
| Ledger | MTTR h | 3.0 | 3.5 | 5.0 | 6.0 | 4.375 | Sustained worsening |
| Ledger | Throughput | 18 | 17 | 16 | 15 | 16.5 | Sustained decline |
| Ledger | Cycle d | 3.2 | 3.5 | 4.1 | 4.6 | 3.85 | Sustained worsening |
| Platform | Deploys/wk | 1.0 | 0.9 | 1.1 | 0.8 | 0.95 | Noisy, low (about 1 per week) |
| Platform | Lead time h | 90 | 96 | 110 | 120 | 104 | Sustained worsening (above 48h in every sprint) |
| Platform | CFR % | 12 | 10 | 14 | 13 | 12.25 | Flat / noise (never above 15%) |
| Platform | MTTR h | 6.0 | 5.0 | 8.0 | 20.0 | 9.75 | Emerging (5.0 to 8.0 to 20.0); S18 is 3.2x the S16–S17 mean of 6.5 |
| Platform | Throughput | 10 | 11 | 9 | 8 | 9.5 | Emerging decline (11 to 9 to 8) |
| Platform | Cycle d | 8.0 | 9.0 | 10.0 | 12.0 | 9.75 | Sustained worsening |
| Growth | Deploys/wk | 6.0 | 7.0 | 8.0 | 9.0 | 7.5 | Sustained increase (good direction, but see CFR) |
| Growth | Lead time h | 30 | 34 | 40 | 48 | 38 | Sustained worsening (steps +4, +6, +8; sits exactly at the 48h line) |
| Growth | CFR % | 14 | 16 | 18 | 19 | 16.75 | Sustained worsening (>15% since S16) |
| Growth | MTTR h | 4.0 | 4.0 | 5.0 | 5.0 | 4.5 | Mild, not sustained |
| Growth | Throughput | 22 | 25 | 24 | 26 | 24.25 | Up |
| Growth | Cycle d | 4.0 | 5.0 | 6.0 | 7.0 | 5.5 | Sustained worsening |
| Mobile | Deploys/wk | 2.5 | 2.5 | 2.0 | 2.5 | 2.375 | Flat |
| Mobile | Lead time h | 40 | 42 | 45 | 44 | 42.75 | Flat-ish (below 48h) |
| Mobile | CFR % | 9 | 8 | 10 | 15 | 10.5 | Emerging (8 to 10 to 15); at, not above, the 15% line |
| Mobile | MTTR h | 5.0 | 5.0 | 6.0 | 18.0 | 8.5 | Emerging (5.0 to 6.0 to 18.0); S18 is 3.4x the S15–S17 mean of 5.33 |
| Mobile | Throughput | 12 | 13 | 12 | 11 | 12.0 | Mild decline |
| Mobile | Cycle d | 5.0 | 5.0 | 6.0 | 6.0 | 5.5 | Mild, not sustained |

Department totals (sum of squads, not weighted): throughput 62 (S15) to 60 (S18); deploys/wk 13.7 to 15.8 (the rise is all Growth).

### Flags

| Flag | Squad(s) | Evidence |
|---|---|---|
| Wrong way for 3+ consecutive steps (all 6 metrics) | **Ledger** | Every DORA metric worsened every sprint S15 to S18 |
| Wrong way for 3+ consecutive steps | **Platform** | Lead time 90 to 96 to 110 to 120; cycle time 8 to 9 to 10 to 12 |
| Wrong way for 3+ consecutive steps | **Growth** | Lead time 30 to 34 to 40 to 48; CFR 14 to 16 to 18 to 19; cycle time 4 to 5 to 6 to 7 |
| Emerging (last 3 sprints) | Platform MTTR, throughput; Mobile CFR, MTTR | See detail table |
| CFR above 15% | **Ledger 22%** (since S17), **Growth 19%** (since S16) | Mobile 15% is at the line, not over |
| Lead time above 48h | **Platform 120h** (every sprint) | Growth 48h is exactly at the line; it has risen +4, +6, +8h per sprint |
| MTTR outlier | **Platform 20h**, **Mobile 18h** | Other squads are 5–6h |

### CFR cause check against `standards.json`

Expectations in the file: coverage >= 75, review turnaround <= 8h, release governance >= 90, unreviewed merges = 0.

| Squad | CFR move | Standards story (S15 to S18) | Cause in one line |
|---|---|---|---|
| **Ledger** | 8% to 22% | Coverage 78 to 67 (below 75 since S17), review turnaround 6h to 14h (over 8h since S17), governance 95 to 80 (below 90 since S17), unreviewed merges 0 to 4 | Every quality gate eroded in step with CFR. README ties this to the embedded QA engineer leaving in June without backfill (shift-left slipped); that link is from the data dictionary, not from these metrics files |
| **Growth** | 14% to 19% | Coverage 65 to 58 (below 75 in every sprint), governance 80 to 68, unreviewed merges 3 to 8; review turnaround stays fast at 4–6h | Growth is not waiting on reviews. It is skipping them and running at 17 WIP vs 8 limit (section 2). Speed is bought with quality |
| **Mobile** | 9% to 15% (not over 15%) | Coverage 80 to 80, review turnaround 8h to 10h (over 8h since S17), governance 90 to 85 (below 90 since S17), unreviewed merges 0 to 1 | Mild gate slippage only. Does not explain the whole jump. Not enough evidence in these fixtures to name a firm cause |
| **Platform** | 12% to 13% (noise) | Coverage 82, governance 100, unreviewed merges 0. Review turnaround 20h to 30h (3.75x the 8h expectation) | Platform has no quality problem. Its problem is wait time: review turnaround rose 10h while lead time rose 30h |

Not explained by the files this skill reads: the Platform (20h) and Mobile (18h) MTTR spikes. The initiative file says INC-247 cost auth-service-v2 "a further day"; README links the Mobile crash cluster to INC-252. Neither incident file was read for this skill, so no root cause is asserted here.

---

## 2. Flow health — current sprint (S18)

| Squad | WIP avg / limit | Over by | Cycle time (d) S15 to S18 | Say/do S18 (S15) | Context-switch index (S15) | Status |
|---|---|---|---|---|---|---|
| **Ledger** | 9 / 6 | +3 (150%) **OVER** | 3.2 to 4.6 (+44%) ▲ sustained | 15/18 = 83.3% (90.0%) | 2.3 (1.6) ok | Red: WIP and cycle time |
| **Platform** | 9 / 5 | +4 (180%) **OVER** | 8.0 to 12.0 (+50%) ▲ sustained | 8/10 = 80.0% (83.3%) | 3.0 (2.4) at line, not over | Red: WIP, cycle time |
| **Growth** | 17 / 8 | +9 (212.5%) **OVER** | 4.0 to 7.0 (+75%) ▲ sustained | 26/32 = 81.3% (91.7%) | 4.4 (3.2) **>3** | Red: WIP, context switch, cycle time |
| **Mobile** | 5 / 5 | 0 (100%) at limit | 5.0 to 6.0 (+20%) mild | 11/12 = 91.7% (92.3%) | 1.9 (1.4) ok | Healthy |

Department: WIP 40 vs combined limit 24 (167%); say/do 60/72 = 83.3% in S18 vs 62/69 = 89.9% in S15.

### Trend detail

| Squad | WIP avg S15 / S16 / S17 / S18 | Say/do S15 / S16 / S17 / S18 | Context-switch S15 / S16 / S17 / S18 |
|---|---|---|---|
| Ledger (limit 6) | 6 / 7 / 8 / 9 | 90.0 / 89.5 / 80.0 / 83.3 | 1.6 / 1.8 / 2.1 / 2.3 |
| Platform (limit 5) | 6 / 7 / 8 / 9 | 83.3 / 91.7 / 81.8 / 80.0 | 2.4 / 2.6 / 2.8 / 3.0 |
| Growth (limit 8) | 12 / 14 / 15 / 17 | 91.7 / 89.3 / 80.0 / 81.3 | 3.2 / 3.6 / 4.1 / 4.4 |
| Mobile (limit 5) | 4 / 4 / 5 / 5 | 92.3 / 92.9 / 92.3 / 91.7 | 1.4 / 1.5 / 1.6 / 1.9 |

(Planned/completed per sprint: Ledger 20/18, 19/17, 20/16, 18/15; Platform 12/10, 12/11, 11/9, 10/8; Growth 24/22, 28/25, 30/24, 32/26; Mobile 13/12, 14/13, 13/12, 12/11. DORA throughput equals flow completed_items in every squad and sprint, so the two files agree.)

**Furthest from healthy: Growth.** Over WIP limit, context-switch index above 3 in every sprint, cycle time up 75%, say/do down from 91.7% to 81.3%, plus the CFR above 15%. Its planned items grew 24 to 32 while its WIP limit stayed at 8.
**Single worst signal: Growth WIP 17 against a limit of 8 (2.1x, +9 items).** It has risen every sprint (12 to 14 to 15 to 17), and this is the signal behind both the cycle time and the CFR move. Per README, the S16 retro action to cap Growth WIP did not hold (14 to 17).

**Closest runner-up (by delivery impact, not flow score): Platform.** WIP is 1.8x its limit, lead time 120h, deploys about once a week, and it owns the critical-path node of the only live initiative (section 3). The Platform context-switch index is 3.0, one 0.2 step from breaching.

---

## 3. Dependency and critical-path map — Unified Checkout

Status `at-risk`. Owner Marc Gardiner, sponsor VP Engineering, linked OKR O1. **External launch commitment 2026-09-22** (paid marketing campaign and partner comms booked against it). Only one initiative file exists in `initiatives/`.

```mermaid
graph LR
    AUTH["platform: auth-service-v2<br/>in-progress, 70%<br/>due 08-14 to 09-11 (+28 days)<br/>SLIPPING NODE"]:::slip
    PI["ledger: payment-intents-api<br/>BLOCKED, 85%<br/>due 09-04"]:::blocked
    UI["mobile: checkout-ui<br/>BLOCKED, 60%<br/>due 09-15"]:::blocked
    EW["growth: experiment-wrapper<br/>in-progress, 40%<br/>due 09-11 to 09-18 (+7 days)"]:::late
    GA["ga-cutover (all squads)<br/>not-started, 0%<br/>due 09-22 EXTERNAL<br/>needs 48h soak"]:::ga

    AUTH ==>|"must be in staging"| PI
    PI ==>|"contract stable"| UI
    UI ==> GA
    EW ==> GA

    classDef slip fill:#fecaca,stroke:#b91c1c,stroke-width:3px,color:#000;
    classDef blocked fill:#fed7aa,stroke:#c2410c,stroke-width:2px,color:#000;
    classDef late fill:#fef08a,stroke:#a16207,stroke-width:2px,color:#000;
    classDef ga fill:#e5e7eb,stroke:#374151,stroke-width:2px,color:#000;
```

Critical path (as listed in the file, all five nodes flagged `on_critical_path: true`): `auth-service-v2` to `payment-intents-api` to `checkout-ui` to `experiment-wrapper` to `ga-cutover`. Edges above follow each node's `blocker` text: auth-service-v2 blocks payment-intents-api, which blocks checkout-ui; experiment-wrapper has no upstream dependency and is held up only by Growth's WIP; ga-cutover needs all four. The file's list order puts experiment-wrapper after checkout-ui, but nothing in the blocker text says it waits on checkout-ui, so it is drawn in parallel.

| Milestone | Squad | Original due | Current due | Slip | % complete | Status | Blocker |
|---|---|---|---|---|---|---|---|
| **auth-service-v2** (slipping node) | Platform | 2026-08-14 | 2026-09-11 | +28 days (4 weeks) | 70 | in-progress | Release batching: changes sit for days before shipping; INC-247 cost a further day |
| payment-intents-api | Ledger | 2026-09-04 | 2026-09-04 | 0 | 85 | blocked | Cannot integrate or finish contract tests until auth-service-v2 is in staging |
| checkout-ui | Mobile | 2026-09-15 | 2026-09-15 | 0 | 60 | blocked | Blocked on the payment-intents-api contract |
| experiment-wrapper | Growth | 2026-09-11 | 2026-09-18 | +7 days | 40 | in-progress | Growth over WIP limit; keeps losing to funnel experiments |
| ga-cutover | all | 2026-09-22 | 2026-09-22 | 0 | 0 | not-started | Needs all four upstream milestones plus a 48h soak |

Date checks (computed from the file, today 2026-09-01 is a Tuesday):
- Working days from 2026-09-11 (auth-service-v2) to 2026-09-22 (GA), exclusive of both ends: 6 (Sep 14, 15, 16, 17, 18, 21). This matches the "6-working-day buffer" in the file.
- Between auth-service-v2 landing (Fri 09-11) and checkout-ui's due date (Tue 09-15) there are only 2 working days (Sep 14, 15), and that window must hold payment-intents-api's final 15% and contract tests plus checkout-ui's remaining 40%.
- **Date inconsistency in the plan:** payment-intents-api is due 09-04, a full week before the node that blocks it (09-11). Its due date cannot be met as the plan stands, even though the file shows it as unchanged. Treat its real date as "after auth-service-v2".
- experiment-wrapper (09-18) plus a 48h soak ends 09-20 (Sunday), so it has about 2 calendar days of float before GA on 09-22 (assumes the soak can run over the weekend).
- Remaining work today: auth-service-v2 has 30% left with 8 working days to 09-11 (Sep 2 to Sep 11).

**Cascade risk:** auth-service-v2 already slipped four weeks; if it slips again past 2026-09-11, payment-intents-api, checkout-ui and ga-cutover each move one-for-one (the chain has no float and only 2 working days sit between auth landing and checkout-ui's due date), so the 2026-09-22 external launch is missed and the paid campaign has to be re-booked. The file's own fallback is a 2026-10-06 launch (+14 days).

Open decisions recorded in the initiative file: (1) pull one Platform engineer off BAU to protect auth-service-v2, or move launch to Oct 6; (2) Growth freezes new funnel experiments for one sprint so experiment-wrapper lands.

---

## 4. Ranked interventions

Ranked by (delivery impact x how soon it lands) / cost. Scores are 1–5 judgement calls, shown so a re-run can see the logic: impact, speed, cost. Score = impact x speed / cost.

| # | Intervention | Squad | Owner | Expected effect | Tradeoff |
|---|---|---|---|---|---|
| 1 | **Auth-service-v2 fast lane until GA.** Stop weekly batching for this service: deploy to staging on merge, and put an 8h review turnaround on its PRs (Platform is at 30h vs the 8h expectation). Keep the release checklist, which sits at 100% governance. (Impact 5, speed 5, cost 2 = 12.5) | Platform | Tomás Guerrero (Platform lead) | Removes the stated blocker ("changes sit for days before shipping"). Gets auth-service-v2 into staging as soon as it is built, which is the one thing Priya Raman's payment-intents-api contract tests are waiting on. Targets holding the 09-11 date and the 120h lead time (5 days) | More production changes on the auth path in a squad with CFR 13% and a 20h MTTR in S18, so keep the governance checklist. Review SLA pulls reviewer time from other Platform work, which is already at WIP 9 vs 5 |
| 2 | **Pull one Platform engineer off BAU onto auth-service-v2 until GA (09-22).** This is decision 1 in the initiative file. Pair it with a Platform WIP cut toward the limit of 5 so the move is not additive. (Impact 4, speed 3, cost 3 = 4.0) | Platform | Tomás Guerrero executes; Marc Gardiner decides (the alternative is moving launch to 10-06) | Adds capacity on the remaining 30% of the node. Protects the 09-11 date and the 6-working-day buffer behind it | 1 of 5 Platform engineers (20% of capacity) for about 3 weeks. Platform BAU and tooling backlog slips, and Platform throughput is already down 10 to 8 |
| 3 | **Growth freezes new funnel experiments for one sprint and works WIP back toward its limit of 8.** This is decision 2 in the initiative file. (Impact 3, speed 4, cost 2 = 6.0) | Growth | Dana Whitfield (Growth lead) | experiment-wrapper (40% done, due 09-18, about 2 days of float to GA) gets finished instead of deprioritised. Starts attacking the 17 vs 8 WIP, the context-switch index of 4.4, the CFR of 19% and the 8 unreviewed merges | Funnel experiments pause for a sprint, and Growth's 26-story throughput (highest in the department) will fall. The S16 retro action to cap WIP did not hold (14 to 17 per README), so this needs Marc's explicit sponsorship and a check at the Sep 11 sprint end |

Considered and not in the top 3:
- **Ledger shift-left reset and QA backfill (Priya Raman).** Addresses CFR 22%, coverage 67%, 4 unreviewed merges. Highest long-run payoff for Ledger quality, but it lands after the 09-22 date, so it ranks below the three above on speed.
- **Mobile and Platform MTTR incident follow-up.** MTTR 18h and 20h are outliers, but the causes are not in the fixtures this skill reads, so no concrete action is ranked.

---

## 5. Summary

1. **Biggest flow problem:** Growth runs at 17 WIP against a limit of 8 (2.1x), with context-switch index 4.4 and CFR 19%. Platform is the bigger delivery constraint, at 120h lead time and about 1 deploy a week.
2. **Initiative most at risk:** Unified Checkout. auth-service-v2 (Platform, 70%, due 09-11, already +28 days) is the slipping critical-path node, with only 6 working days of buffer before the external 09-22 launch.
3. **Do this week:** Tomás Guerrero puts auth-service-v2 on a fast lane (staging on merge, 8h review turnaround) while Marc decides on the engineer pull and Dana freezes new funnel experiments.

## Data notes and gaps

- No `templates/flow-audit.md` exists; layout follows SKILL.md.
- `org.json` lists S15–S18 only. S19 is not in the data; from the 2-week cadence it would run 2026-08-31 to 2026-09-11, ending the same day auth-service-v2 is due. This is inferred, not in the data.
- Headcount-weighted department averages were not needed; totals shown are plain sums.
- Incident files and the OKR files were not read, because flow-audit does not list them.
