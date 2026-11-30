# Growth plan — tomas-guerrero — goal with milestones

Config: example · As of: 2026-09-01 · Tier: private
Sources: `career.lead-ladder`, `career.lead-levels`, `leads.profiles`, `knowledge.ownership`, `initiatives`

## Summary
- **Main finding:** Tomás is a TL1 with TL3-level technical direction and the lowest scores on people development and stakeholder influence; a Platform technology roadmap he builds with his team and takes to Product moves both.
- **Headline numbers:** technical direction 3, people development 1, stakeholder influence 1 (`career.lead-levels`); goal of 5 milestones over 8 months (`career.lead-ladder`).
- **Decisions asked for:** Agree the goal with Tomás at the next 1:1 and enter it in the HR system (Marc, by 2026-09-10).
- **Open questions:** none.

Current level: **TL1** · Target: **TL2** · Last promotion: 2026-06 (into the lead role)
Promotion readiness: **not yet** (matches the ladder rule: only two dimensions are short, but three months into TL1 the current level is not yet consistently solid)

## Where they are (against the ladder)

| Dimension | Score | Read |
|---|---|---|
| Technical direction | 3 | Wrote most of auth-service and the CI pipeline; proposed ADR-017 |
| People development | 1 | 1:1 rhythm still forming; solves things quietly himself |
| Delivery execution | 2 | Highest release-governance adherence, but batching hides date risk |
| Stakeholder influence | 1 | Others learned of the auth-service-v2 slip by asking |
| Organisational impact | 2 | Already thinking beyond Platform (ADR-017) |

## The gap to target

Stakeholder influence and people development. "Solid" here: Platform's dates and trade-offs are known to Product before they slip, and each Platform engineer owns a named part of the squad's direction.

## Goal (HR goal shape)

- **Title:** Builds and runs Platform's 12-month technology roadmap
- **Description:** Tomás writes the roadmap with his engineers, each owning a theme, and takes it to Product and the other leads as the basis for Platform's commitments.
- **Category:** Development
- **Ladder:** `career.lead-ladder`
- **Start:** 2026-09-01
- **Due:** 2027-05-31
- **Measure of success:** Product plans the next two quarters from the roadmap, and every date change since v1 was raised by Tomás before the sprint it hit.
- **Visibility:** the person, their manager, Marc

| Due | Milestone | Competency | Done signal |
|---|---|---|---|
| 2026-10-15 | Inventory of Platform's constraints (release batching, CI runners, auth-service-v2) with a cost for each | Technical direction | The inventory is in the Platform space and the other leads have commented on it |
| 2026-11-30 | Roadmap v1 written with the squad; each engineer owns one theme | People development | Each theme has an engineer's name on it and they present it at the squad review |
| 2027-01-29 | Roadmap reviewed with Product and the other leads; dates negotiated, trade-offs written down | Stakeholder influence | Product's Q1 plan cites the roadmap; the trade-offs are in the decision log |
| 2027-03-31 | First quarter of the roadmap lands on its dates, or each slip was raised the day it was known | Delivery execution | The weekly Platform update shows every date risk before the sprint boundary |
| 2027-05-31 | Roadmap v2 published after a review of what changed and why | Stakeholder influence | v2 is presented at the leads standup without Marc prompting it |

## Near-term coaching thread

Stakeholder communication: send the 5-line weekly Platform update every week through the freeze.

## Marc's commitments

- Book the Product review for January and protect it.
- Ask Kai Nakamura to be Tomás's informal mentor for the stakeholder milestones.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| growth.tomas-guerrero.technical-direction | Technical direction score | 3 | `career.lead-levels` | `python scripts/load-source.py career.lead-levels --get leads.tomas-guerrero.scores.technical_direction` |
| growth.tomas-guerrero.people-development | People development score | 1 | `career.lead-levels` | `python scripts/load-source.py career.lead-levels --get leads.tomas-guerrero.scores.people_development` |
| growth.tomas-guerrero.delivery-execution | Delivery execution score | 2 | `career.lead-levels` | `python scripts/load-source.py career.lead-levels --get leads.tomas-guerrero.scores.delivery_execution` |
| growth.tomas-guerrero.stakeholder-influence | Stakeholder influence score | 1 | `career.lead-levels` | `python scripts/load-source.py career.lead-levels --get leads.tomas-guerrero.scores.stakeholder_influence` |
| growth.tomas-guerrero.organisational-impact | Organisational impact score | 2 | `career.lead-levels` | `python scripts/load-source.py career.lead-levels --get leads.tomas-guerrero.scores.organisational_impact` |
| goal.tomas-guerrero.milestones | Milestones in the goal | 5 | `career.lead-ladder` | `python scripts/goal-check.py tests/baseline/growth-plan-goal.md --fact goal.tomas-guerrero.milestones` |
| goal.tomas-guerrero.months | Goal length in months | 8 | `career.lead-ladder` | `python scripts/goal-check.py tests/baseline/growth-plan-goal.md --fact goal.tomas-guerrero.months` |
