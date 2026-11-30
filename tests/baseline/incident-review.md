> Baseline run on the pre-config skills (commit 49b3387), mock data, today = 2026-09-01.

# Incident review — 2026-09-01

Scope: `all` (no argument) — 3 incident files present: INC-241, INC-247, INC-252.
Sources: `mock-data/incidents/INC-*.md`, `incidents/oncall-rota.json`, `runbooks/payment-webhook-backlog.md` (the only runbook), `metrics/dora.json`. Context from `risks/register.json`, `security/posture.json`, `support/tickets.json`, `initiatives/unified-checkout.json`.

## Bottom line

| | |
|---|---|
| Learning from incidents? | 1 of 3 incidents was handled properly end to end. The 2 most recent (8/25, 8/27) have no usable post-mortem. |
| Biggest exposure | INC-247 (CI outage) has no owners, no review date, no runbook, and is the logged SOC 2 Type II exception (remediation due 2026-10-01, ~$800k ARR gated). The cause is not fixed: no automated cleanup, no disk alert. |
| On-call | Growth pool = 2 people (lead is one of the two). Week of 2026-09-15 has no squad. Growth's on-call week (2026-09-22) is the Unified Checkout launch date. |
| Decision for Marc | Direct Platform (Tomás) to put owners and dates on INC-247 this week, and name a Growth cover plan for 2026-09-22. Details in the chase list. |

---

## 1 — Post-mortem scores

Rubric: 0 absent / 1 partial / 2 solid per dimension, 6 dimensions, max 12. Bands: 10–12 reference, 7–9 adequate, 0–6 deficient, absent = no document.

| Dimension | INC-241 (Ledger) | INC-247 (Platform) | INC-252 (Mobile) — shadow score |
|---|---|---|---|
| Root cause depth | 2 | 1 | 1 |
| Blameless language | 2 | 0 | 2 |
| Action items | 2 | 0 | 0 |
| Follow-up | 2 | 0 | 0 |
| Runbook | 2 | 0 | 0 |
| Customer impact | 2 | 1 | 1 |
| **Total / 12** | **12** | **2** | **4 (not counted)** |
| **Band** | **Reference** | **Deficient** | **Absent** |

### Ranking (best to worst)

| Rank | Incident | Band | Score |
|---|---|---|---|
| 1 | INC-241 — Payment webhook backlog (SEV-2, 2026-08-12) | Reference | 12/12 |
| 2 | INC-247 — CI outage (SEV-2, 2026-08-25) | Deficient | 2/12 |
| 3 | INC-252 — Mobile crash spike after 4.2.0 (SEV-2, 2026-08-27) | **Absent** | n/a (a pasted Slack thread; would score ~4 — shadow 4) |

House rule: a pasted chat thread is not a post-mortem, so INC-252 is banded absent and ranks below INC-247 even though its shadow score (4) is higher than INC-247's real score (2).

### INC-241 — 12/12, no points lost

- Root cause: 5 whys at lines 24-30 reach a systemic cause (scaling-ceiling alerting was never part of the queue's runbook).
- Blameless: describes the cap and the missing alert, names no failure of a person. (Sam Okafor appears only in the timeline as acknowledging.)
- Actions (lines 36-42): 3 items, each with owner and due date.
- Follow-up: review set for 2026-08-26, held, notes appended (lines 44-46).
- Runbook: linked on line 9, reviewed 2026-08-13 (the day after); runbook "Last reviewed" matches.
- Customer impact (line 14): ~1,200 confirmations delayed up to 40 min; "No payments were lost or double-processed".
- Not a lost point, but note: the review notes say "Closing" while action 3 (Priya Raman, partner onboarding batch-pattern question) is still In progress, due 2026-09-04. Closing with one open action is a small drift from the template ("Only then is the incident closed").

### INC-247 — 2/12, deficient

| Dimension | Score | Why, with citation |
|---|---|---|
| Root cause depth | 1 | "Root cause" section (lines 25-27) is one paragraph, no 5 whys. It gets as far as "no automated cleanup" for accumulating caches, but never asks why there is no cleanup, no disk alert, or why detection took 40+ min. Partial, not systemic. |
| Blameless language | 0 | Line 27: "The on-call didn't check the disk dashboards early" — attributes the delay to a person's omission instead of a system gap (no alert, symptoms look like flaky tests). |
| Action items | 0 | Lines 31-34: four actions, no owner and no due date on any. Line 38: "Tomás to figure out owners" — still unresolved 6 days after the 2026-08-26 standup. |
| Follow-up | 0 | Line 10: "not scheduled". Only a standup mention (line 38). |
| Runbook | 0 | Line 9: "none". "Write a CI runbook" is itself an unowned action. |
| Customer impact | 1 | Impact section (line 14) is explicit on scope: all squads blocked, ~30 engineer-hours, Ledger and Growth releases slipped a day, auth-service-v2 lost a day. Does not state "no data loss / no financial impact" and no mention of the SOC 2 consequence. |

Timeline gaps worth rewriting for: failures began ~12:40, first look at 13:20 (40 min detected only through #eng-help reports, no alert), disk filled again at 16:10 after the first cleanup (cleanup treated the symptom). Detected-to-resolved = 4h10m (13:20 to 17:30); onset-to-resolved = 4h50m.

### INC-252 — absent

- The file is a Slack paste (line 8 says so). No structured timeline, root cause, actions, runbook, follow-up date. Status line 6: "no post-mortem written". The last line: "no write-up posted as of 2026-09-01". Kai Nakamura promised a write-up on 2026-08-28 09:00.
- Severity "assigned after the fact" (line 5).
- Shadow score 4: root cause 1 (cause is in the chat — new analytics SDK, synchronous main-thread init, throws on older Android — but no whys), blameless 2 (no blame language), customer impact 1 (crash rate 0.3% to 4.1%, 50% staged rollout; nothing on duration, users affected, or data loss), actions 0, follow-up 0, runbook 0.
- Facts that must end up in the real write-up: detected by user reports and store reviews, not alerting ("we don't alert on crash rate"); rollback submitted 10:05, most users back on 4.1.3 and crash rate under 0.5% by 15:20 on 2026-08-27; two open decisions (analytics SDK; crash-rate alerting). Support corroboration: TICK-MOB-01, 128 tickets, P1, trend declining, store rating dropped 0.4, permanent fix "not yet scheduled".

---

## 2 — On-call coverage

### Pool size

| Squad | Pool | Responders | Healthy? | Recent load (incidents, last 4 sprints) | Incidents per responder |
|---|---|---|---|---|---|
| Ledger | 4 | Sam Okafor, Devi Menon, Carl Ericsson, Priya Raman | yes | 2 | 0.50 |
| Platform | 4 | Lee Park, Nadia Rahman, Owen Blake, Tomás Guerrero | yes | 3 | 0.75 |
| Growth | **2** | Alex Kim, Dana Whitfield | **no (< 4)** | 1 | 0.50 |
| Mobile | 4 | Kai Nakamura, Rosa Iglesias, Tim Fletcher, Bea Santos | yes | 2 | 0.50 |

All 4 pools = 14 responder slots; 1 pool under the threshold of 4 (Growth). Pools of exactly 4 are at the minimum with no slack.

### Rota (4 weeks)

| Week of | Squad | Primary | Secondary | Finding |
|---|---|---|---|---|
| 2026-09-01 | Ledger | Sam Okafor | Devi Menon | OK |
| 2026-09-08 | Platform | Lee Park | Nadia Rahman | OK |
| **2026-09-15** | **none** | none | none | **UNASSIGNED — no squad scheduled. Nobody is on the hook for an incident that week.** |
| 2026-09-22 | Growth | Alex Kim | Dana Whitfield | **2-person pool; lead is the secondary. Same week as the Unified Checkout launch commitment (2026-09-22).** |

### Findings

| # | Finding | Evidence | Severity |
|---|---|---|---|
| 1 | One unassigned week: 2026-09-15 | `rota[2]`: squad/primary/secondary all null, "UNASSIGNED" | High — 14 days out |
| 2 | Growth two-person pool; always a finding even though it has not failed | `pools.growth.size` = 2, healthy false | High |
| 3 | Lead-escalation collapse (Growth only) | Escalation: primary -> secondary (15 min) -> squad lead (30 min) -> Marc. Growth's primary Alex Kim and secondary Dana Whitfield, who is also the squad lead. After 15 min there is no one else: step 3 is the same person as step 2, so the chain goes straight from 2 people to Marc. Ledger, Platform and Mobile leads are in pools of 4, so no collapse there. | High |
| 4 | Growth's on-call week lands on 2026-09-22 = launch date | `unified-checkout.json` launch_commitment 2026-09-22; RISK-03 trigger_date 2026-09-22 | High |
| 5 | RISK-03 already tracks this but is "open-accepted"; mitigation is cross-training 2 more Growth engineers "in Q4" — after the 2026-09-22 trigger date | `risks/register.json` RISK-03: likelihood 2, impact 3, exposure 6, owner Dana Whitfield | Medium — mitigation arrives after the risk window |
| 6 | Mobile has no slot in the 4-week rota window, yet INC-252 happened on Mobile | Rota lists Ledger, Platform, none, Growth. The unassigned week is plausibly where Mobile should be (inference, not stated in data) | Medium |
| 7 | Load check: the small pool does not carry the highest load. Platform carries the most (3 incidents, 0.75 per responder). Growth 1 incident across 2 people (0.50), same per-head as Ledger/Mobile | `recent_load` | Context |
| 8 | Incident documentation covers 3 of 8 recent incidents. `recent_load` sums to 8 (2+3+1+2); only 3 incident files exist (Ledger 1 of 2, Platform 1 of 3, Mobile 1 of 2, Growth 0 of 1). 5 incidents have no file to review. | rota `recent_load` vs `incidents/` | Medium — cannot audit what is not written down |

### MTTR context (`dora.json`, S15 to S18)

| Squad | MTTR S15 | S17 | S18 | Note |
|---|---|---|---|---|
| Ledger | 3.0h | 5.0h | 6.0h | Doubled; tracks CFR 8% to 22% |
| Platform | 6.0h | 8.0h | **20.0h** | 3.3x S15. INC-247 itself was 4h10m (detected to resolved), so INC-247 alone does not explain the 20h median |
| Growth | 4.0h | 5.0h | 5.0h | Stable |
| Mobile | 5.0h | 6.0h | **18.0h** | 3.6x S15. Consistent with INC-252 being found through user reports, not alerting |

Detection method across the three incidents: INC-241 alert (healthy). INC-247 engineers reporting in chat (no alert). INC-252 user reports and store reviews (no alert). Two of the three were found by people, not monitoring.

---

## 3 — Runbook health

Only 1 runbook exists in `mock-data/runbooks/`: `payment-webhook-backlog.md`.

| Incident | Runbook linked? | Reviewed after incident? | Status |
|---|---|---|---|
| INC-241 | Yes (`runbooks/payment-webhook-backlog.md`, line 9) | Yes — 2026-08-13, one day after; runbook mentions the new alert and the ceiling of 20 | Covered, current |
| INC-247 | No ("none", line 9). "Write a CI runbook" is an unowned action item | n/a | **GAP** |
| INC-252 | No (no document to link from) | n/a | **GAP** — also no crash-rate alert to anchor one on |

Coverage: 1 of 3 in-scope incidents (33%). The 2 gaps are the two most recent incidents.

---

## 4 — Chase list (ordered by risk)

"Marc asks" = the person Marc goes to; "Owner" = who should do the work.

| # | Action | Owner | Marc asks | By when | Why / source |
|---|---|---|---|---|---|
| 1 | Put a named owner and due date on each of the 4 INC-247 actions (automated cache/Docker cleanup; CI-host disk alerting; CI runbook; ephemeral-runner evaluation); schedule the follow-up review | Tomás Guerrero (Platform lead) | Tomás | 2026-09-03 | INC-247 Action items (0), Follow-up (0). Same failure can recur: no cleanup, no alert. |
| 2 | Rewrite INC-247 as a proper post-mortem on `templates/post-mortem.md`: real 5-whys (including why detection took 40+ min with no alert), blameless wording for line 27, customer-impact statement, runbook link | Tomás Guerrero / Lee Park (on-call at the time) | Tomás | 2026-09-08 | Deficient, 2/12 |
| 3 | Make the INC-247 remediation plan for the SOC 2 Type II exception use the owned actions from #1 | Tomás Guerrero with security owner | Tomás | before 2026-10-01 (target 2026-09-15) | `security/posture.json`: exception logged, remediation due 2026-10-01, ~$800k ARR gated on Type II (3 enterprise deals) |
| 4 | Assign a squad (suggest Mobile, which has no slot) to the week of 2026-09-15 | Marc (rota owner) | Kai Nakamura (Mobile lead) | 2026-09-04 | Unassigned week, 14 days out |
| 5 | Name cover for Growth's on-call week of 2026-09-22: add a third and fourth responder (borrow from another squad or cross-train early, not Q4) and agree who is the lead-escalation instead of Dana for that week | Dana Whitfield | Dana | 2026-09-11 | 2-person pool, lead escalation collapse, launch date 2026-09-22, RISK-03 mitigation is Q4 |
| 6 | Write the INC-252 post-mortem on `templates/post-mortem.md` (timeline, whys, decision on the analytics SDK, crash-rate alert, owners, dates, review date) | Kai Nakamura | Kai | 2026-09-04 (promised 2026-08-28) | Absent; TICK-MOB-01 128 tickets, permanent fix not scheduled |
| 7 | Add a crash-rate alert (baseline 0.3%, spike 4.1%, rollback target under 0.5%) and a mobile rollback runbook | Mobile (Kai to assign) | Kai | 2026-09-18 | INC-252 found via user reports; no alert on crash rate |
| 8 | Confirm INC-241 action 3 (partner onboarding batch-pattern question) lands, then formally close INC-241 | Priya Raman | Priya | 2026-09-04 | Action 3 In progress; review notes said "Closing" |
| 9 | Get the other 5 recent incidents (Ledger 1, Platform 2, Growth 1, Mobile 1) documented or confirmed as sub-threshold | Squad leads | Each lead | 2026-09-15 | `recent_load` = 8 incidents, 3 files |
| 10 | Rewrite the post-mortem review habit: no incident is "closed" without a scheduled review date and every action owned | Marc | Leads at the next leads meeting | 2026-09-11 | Pattern: only INC-241 met the template |

## 5 — Single most important follow-up

**INC-247: get owners and dates on the four actions this week (chase #1), by 2026-09-03.**

Why this one: it is the only incident where the cause is still live. There is no automated cleanup and no disk alert, so the CI host can fill up again and stop all four squads from merging, one month before the Unified Checkout launch (2026-09-22) with auth-service-v2 already on the critical path. It is also the logged SOC 2 Type II exception, with a remediation plan due 2026-10-01 and ~$800k ARR gated on Type II, and a remediation plan cannot be credible with four unowned actions. Six days after the incident the only follow-through is "Tomás to figure out owners".

Close behind: the unassigned on-call week (2026-09-15) and Growth's two-person pool on launch week (2026-09-22).
