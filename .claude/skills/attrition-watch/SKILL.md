---
name: attrition-watch
argument-hint: "[squad|all]"
description: >
  Retention risk analysis: a ranked flight-risk watch list with the signals behind each score and
  the impact if that person leaves (including bus-factor exposure), the department's tenure
  distribution and YTD regretted vs non-regretted attrition, and a recommended action per at-risk
  person with a by-when. Reads the retention-signals, engineers, knowledge-ownership, and
  lead-levels sources directly. Activate on "attrition watch", "/attrition-watch", "retention
  risk", "who might leave", "flight risk", "am I about to lose anyone". Produces a report in
  the configured output_dir.
---

# attrition-watch

Who is a flight risk, why, what it costs if they go, and what to do this month.
Saved to `<output_dir>/attrition-watch-<date>.md`.

## Does / does not

**Does:** rank flight risk from the documented signals, tie each to impact and
bus-factor, recommend an action with a deadline, show the org-level tenure and
attrition picture.

**Does not:** predict individuals with false precision, run comp analysis it
doesn't have data for, or take the action. The signals are the evidence; the
score is a prompt to act.

## Definition of done

- [ ] Watch list ranked by (flight-risk level × impact-if-they-leave), each row with: the specific signals, the systems/knowledge at risk, and the recommended action + by-when.
- [ ] Bus-factor cross-reference: for each at-risk person, which critical systems they are the primary (or only) owner of.
- [ ] Org picture: tenure distribution with the read, YTD attrition (regretted / non-regretted / annualised rate), and the one structural observation.
- [ ] "Act this month" — the 1–3 people where the window is closing.
- [ ] Report → `<output_dir>/attrition-watch-<date>.md`.

## Data it reads

- `career.retention-signals` — the watch list, signals, tenure distribution, attrition YTD
- `career.engineers` — roster, levels, promotion readiness, flight_risk flags
- `career.lead-levels` — lead-level retention risk
- `knowledge.ownership` — bus-factor exposure per person
- `leads.profiles` — context on the named individuals

## Phases

0. **Scope** — `$ARGUMENTS`: a squad or `all`.
1. **Build the watch list** — everyone flagged medium/high in the sources. For each: the signals (comp gap, tenure plateau, passed for promotion, manager change, engagement dip), stated plainly.
2. **Impact** — for each, what the department loses: the role, the seniority, and — from `knowledge.ownership` — the systems where they are primary or sole owner. A high-risk person on a bus-factor-1 system ranks top.
3. **Rank** — flight-risk level × impact. Not raw risk alone; a low-risk person on a critical single-threaded system may still need action.
4. **Recommend** — per person: comp review, promotion case, scope change, formal role, knowledge transfer — with a by-when tied to the next calibration or review cycle.
5. **Org picture** — tenure distribution, attrition YTD, the structural note (e.g., in the mock data, "no E5s, thin over-5-year band").
6. **Write** — put the `Config:` line under the title, then save the report. End with the single person to talk to this week and why the window is closing.

## House rules

- The signals justify the score. Never assert "flight risk" without them.
- Cross-reference bus factor every time — retention risk and knowledge risk compound.
- Recommendations are actions with dates, not "keep an eye on it".
- "Passed for promotion twice with a real case" is close to too late — treat it as this-week, not this-quarter.
