> Baseline run on the pre-config skills (commit 49b3387), mock data, today = 2026-09-01.

# Knowledge map — all squads — 2026-09-01

Scope: `all` (ledger, platform, growth, mobile). 7 systems in `mock-data/knowledge/ownership.json`. No template is named by this skill, so the layout follows the skill's Definition of done.

## Bottom line

| | |
|---|---|
| Highest-risk system | **payment-intents-api** (critical, raw 1, effective **0.5**). The sole primary is a lead (Priya Raman), is on the retention watch list, and is already partly pulled back in on the work she agreed to hand to Devi. The one secondary (Devi Menon) is also on the watch list. |
| Hard bus-factor-1 systems (raw = 1) | 3: payment-intents-api, ci-cd-pipeline, data-warehouse-and-pipelines |
| One departure away (raw 2, effective 1.5) | 4: auth-service, experimentation-platform, settlement-engine, mobile-release-pipeline |
| Decision for Marc | Back Devi as the driver on payment-intents-api now, and confirm her E4 case before calibration (review cycle opens 2026-09-08). Details in the transfer plan. |

## 1. Effective bus factor

Rules applied (from SKILL.md, phase 1). Each primary counts 1.0, except: a primary who is now a squad lead counts 0.5; a primary who is high flight risk counts 0.5. A high-flight-risk secondary does not count as coverage. A system with no secondary at all is -0.5.

Lead status comes from `leads/*.md` and `lead-levels.json`: Priya Raman (Ledger), Tomás Guerrero (Platform), Kai Nakamura (Mobile) and Dana Whitfield (Growth) are leads. Dana is not a primary owner on any system. The only high-flight-risk person in `engineers.json` and `retention-signals.json` is Bella Cruz. Medium-risk people are listed as caveats but still count.

| # | System | Squad | Criticality | Primary | Secondary | Raw BF | Effective BF | Adjustment arithmetic |
|---|---|---|---|---|---|---|---|---|
| 1 | payment-intents-api | ledger | critical | priya-raman (lead) | devi-menon (medium risk) | 1 | **0.5** | Priya is a lead: 0.5. Secondary Devi is medium, so she counts (not high). Total 0.5. |
| 2 | ci-cd-pipeline | platform | high | tomas-guerrero (lead) | owen-blake | 1 | **0.5** | Tomás is a lead: 0.5. Secondary Owen is low risk, counts. Total 0.5. |
| 3 | data-warehouse-and-pipelines | growth | medium | ivan-petrov | none | 1 | **0.5** | Ivan 1.0, no secondary -0.5. Total 0.5. Included because raw BF 1 whatever the criticality. |
| 4 | auth-service | platform | critical | tomas-guerrero (lead), nadia-rahman | lee-park (medium risk) | 2 | **1.5** | Tomás 0.5 + Nadia 1.0. Lee is medium, counts. Total 1.5. Matches the 1.5 in the ownership note. |
| 5 | settlement-engine | ledger | critical | priya-raman (lead), sam-okafor | carl-ericsson | 2 | **1.5** | Priya 0.5 + Sam 1.0. Carl is low risk. Total 1.5. The file calls this "Adequate"; the lead discount says otherwise. |
| 6 | experimentation-platform | growth | high | alex-kim, bella-cruz (HIGH risk) | ivan-petrov | 2 | **1.5** | Alex 1.0 + Bella 0.5 (high flight risk). Ivan is low risk, counts. Total 1.5. If Bella leaves: 1.0. |
| 7 | mobile-release-pipeline | mobile | high | kai-nakamura (lead), tim-fletcher | rosa-iglesias | 2 | **1.5** | Kai 0.5 + Tim 1.0. Rosa is low risk. Total 1.5. The file calls this "Healthy"; the lead discount says otherwise. |

Totals: 11 primary slots across the 7 systems; 5 of them are held by leads (Priya x2, Tomás x2, Kai x1). Sum of raw BF = 11; sum of effective BF = 7.5.

Differences from the file's own `summary` block in `ownership.json`:

- The file lists effective-1 as "auth-service" and "experimentation-platform (if bella-cruz leaves)". Under the rule, both come out at 1.5, which agrees with its notes.
- Applying the lead discount consistently also puts **settlement-engine** and **mobile-release-pipeline** at 1.5. The file does not flag either. This is a new finding of this run, not a data error.
- Sensitivity: if a medium-flight-risk secondary were treated as non-coverage, payment-intents-api (Devi) and auth-service (Lee Park) would lose their secondary. The skill only excludes high-risk secondaries, so the numbers above stand, but payment-intents-api is the system where this matters most, because primary and secondary are both on the watch list.

## 2. Ranked risk list

Order rule (phase 2): hard raw-1 on a critical system first; then the other raw-1 systems; then "one departure away". Ties break on criticality, then on live-initiative exposure.

| Rank | System | Tier | Eff. BF | Why it is here |
|---|---|---|---|---|
| 1 | payment-intents-api | Hard BF-1, critical | 0.5 | Only hard BF-1 on a critical system. Unified Checkout (launch 2026-09-22) and pricing-revamp (22 sprints, must-do) both build on it. Milestone is 85% done, due 2026-09-04, blocked on auth-service-v2. |
| 2 | ci-cd-pipeline | Hard BF-1, high | 0.5 | Primary is the squad lead, three months into the role. INC-247 was slower to resolve partly because of this, and its post-mortem has no runbook and no action owners. |
| 3 | data-warehouse-and-pipelines | Hard BF-1, medium | 0.5 | One owner, no secondary. Holds the DataPipe double-write nobody else understands. Lowest criticality, so ranked after the high system. |
| 4 | auth-service | One departure away, critical | 1.5 | Tomás is a lead with less hands-on time. auth-service-v2 is the slipping critical-path node on Unified Checkout (70% done, due 2026-09-11). Secondary Lee Park is medium flight risk. |
| 5 | settlement-engine | One departure away, critical | 1.5 | Priya is half of the primary pair. If Priya leaves, Sam Okafor is the only full primary. |
| 6 | experimentation-platform | One departure away, high | 1.5 | Bella Cruz is high flight risk ("close to too late"). If she leaves, BF drops to 1. Its delivery (experiment-wrapper, 40%, due 2026-09-18) is on the Unified Checkout critical path. |
| 7 | mobile-release-pipeline | One departure away, high | 1.5 | Lowest urgency. Risk grows if Kai takes the GA-cutover stretch without dropping BAU. |

## 3. Transfer plan (top risks)

Durations are rough estimates, not commitments. Nobody is reassigned by this report; these are options for Marc.

| Rank | System | Grow into it | Vehicle (already-planned work) | How | Rough duration |
|---|---|---|---|---|---|
| 1 | payment-intents-api | **Devi Menon** (E3, "ready now" for E4, medium flight risk). Fallback second primary: Sam Okafor (E4, already settlement primary, low risk) | The payment-intents-api milestone on Unified Checkout (due 2026-09-04). After GA, the next payment-intents-api change in pricing-revamp / uc-phase-2 | Priya's own coaching experiment: Devi owns the design end to end, Priya reviews but does not drive. Name the piece: Devi leads the contract tests once auth-service-v2 reaches staging. Priya has stepped back in once already (when auth-service-v2 slipped), so agree up front that Priya reviews only. Confirm Devi's E4 case this cycle. | About 2 sprints for Devi to drive the contract tests; about 2 quarters to reach primary |
| 2 | ci-cd-pipeline | **Owen Blake** (E3, low risk, growth focus is CI/CD and he would own the overhaul) | ci-overhaul (ephemeral runners, 8 sprints, should-do). It depends on ADR-017, which is overdue. Interim vehicle if the overhaul is not funded: the INC-247 action items and the missing runbook | Owen leads the overhaul's design and the runbook; Tomás reviews. Tomás is told to hand work over rather than solve it quietly. | About 8 sprints if the overhaul runs; about 2 sprints for the runbook and one pairing change as an interim |
| 3 | data-warehouse-and-pipelines | **Tom Ridley** (E3, funnel analytics, medium flight risk). No low-risk E3 in Growth has spare capacity: Alex Kim carries half of Growth on-call and Ivan is the owner. Weaker fallback: Greg Olsen (E3, medium) | warehouse-migration (5 sprints, nice-to-have: retires DataPipe, ends the $4k/month double-write, saves the $72k/year renewal). Interim: Tom shadows Ivan on the double-write and writes it down | Doubles as the "one protected piece of analytics scope" in Tom's retention action. Needs Dana to protect it from the WIP overload. | About 2-3 sprints to a documented secondary; about 5 sprints if the migration is funded |
| 4 | auth-service | **Nadia Rahman** (E3, low risk, growth focus is auth ownership, ready in 1-2 quarters) | auth-service-v2 (due 2026-09-11) | Nadia leads the remaining v2 changes; Tomás reviews. Formalise Lee Park's tech-lead role (medium risk) so the secondary stays. | Through 2026-09-11, then 1-2 quarters |
| 5 | settlement-engine | **Carl Ericsson** (E3, secondary today, growth focus is reliability depth) | ledger-reliability hardening (6 sprints, should-do) | Carl moves from secondary to primary on the reliability work. This also relieves Priya. | About 6 sprints |
| 6 | experimentation-platform | **Ivan Petrov** (secondary, low risk, already delivering experiment-wrapper) | experiment-wrapper (due 2026-09-18) and ADR-018 (overdue, needed 2026-09-10) | Ivan co-owns the wrapper design. Separately, resolve Bella's promotion case, because it affects this system and Growth as a whole. | About 1 sprint to the wrapper; about 1 quarter to primary |
| 7 | mobile-release-pipeline | **Rosa Iglesias** (E4, secondary today, low risk, ready in 1-2 quarters) and **Tim Fletcher** (already primary, owns the crash-rate gate) | The crash-rate gate / INC-252 follow-ups | If Kai takes the GA-cutover stretch, move pipeline work to Tim and Rosa at the same time ("pair the stretch with dropped BAU"). | About 1 quarter |

## 4. Root-cause tie-in

Same story across the three sources: knowledge sits with one person because that person never handed it off.

| Gap | Delegation / coaching thread (`leads/*.md`, `lead-levels.json`) | Retention watch (`retention-signals.json`) |
|---|---|---|
| payment-intents-api (#1) and settlement-engine (#5) | Priya's delegation thread. She absorbs hard design work. Lead-levels: TL2 to TL3, people_development 2, organisational_impact 2, "delegation is the blocker". Coaching status "partially held". | Priya is medium flight risk (comp about 8% below market, 18 months without a scope change). Devi, the planned successor, is also medium, because her growth depends on Priya delegating. Both layers of payment-intents-api are on the watch list. |
| ci-cd-pipeline (#2) and auth-service (#4) | Tomás's thread is stakeholder communication, and he "solves things quietly himself". Lead-levels: TL1, people_development 1. He wrote most of auth-service and the CI pipeline and is now a lead. | Lee Park (auth-service secondary) is medium risk: de-facto tech lead with no title or comp recognition. The watch list names "auth-service and CI knowledge concentration". |
| experimentation-platform (#6) | Dana's thread is WIP and focus (cap of 10 agreed, not held). Growth at about 2x WIP is why experiment-wrapper keeps losing to funnel work. | Bella Cruz is high risk (passed over for promotion twice). Tom Ridley and Greg Olsen (Growth, medium) share the WIP pressure. |
| data-warehouse-and-pipelines (#3) | No lead thread. Ivan is low risk and is simply never backed up. Growth overload leaves no one with time to shadow him. | None for Ivan. The candidate (Tom Ridley) is on the watch list. |
| mobile-release-pipeline (#7) | Kai's stretch assignment (GA cutover or mentoring Tomás) is undecided. Taking either without dropped BAU lowers his hands-on share further. | Kai is medium flight risk and on the watch list: no scope change since his 2023-09 promotion, and the stretch conversation is overdue. |

Counts: 5 of the 7 systems (payment-intents-api, settlement-engine, auth-service, experimentation-platform, mobile-release-pipeline) have a person from the retention watch list in an ownership role. 5 of the 7 watch-list people (Priya, Kai, Bella, Lee, Devi) appear in the ownership map; Tom Ridley and Greg Olsen do not. The 3 leads who are primaries (Priya, Tomás, Kai) hold 5 of 11 primary slots.

Fixing one fixes several:

- **Priya's delegation to Devi** fixes payment-intents-api, relieves settlement-engine, lowers Priya's flight risk, and gives Devi the E4 case.
- **Formalising Lee Park and having Tomás hand work to Nadia and Owen** fixes auth-service and ci-cd-pipeline together.
- **Settling Bella's promotion** protects experimentation-platform and Growth's senior bench.

## 5. Single highest-risk system and the first step

**payment-intents-api** is the highest-risk system: effective bus factor 0.5, on the critical path for a 2026-09-22 external launch.

First concrete step (this week): Marc agrees with Priya that Devi Menon drives the payment-intents-api contract tests as soon as auth-service-v2 reaches staging, with Priya reviewing only. At the same time, put Devi's E4 case on the calibration agenda (cycle opens 2026-09-08) so the successor does not become the next flight risk.

## Sources read

`mock-data/knowledge/ownership.json`, `mock-data/career/engineers.json`, `mock-data/career/retention-signals.json`, `mock-data/career/lead-levels.json`, `mock-data/leads/{priya-raman,tomas-guerrero,dana-whitfield,kai-nakamura}.md`, `mock-data/initiatives/unified-checkout.json`, `mock-data/planning/roadmap-candidates.json`, `mock-data/README.md`.
