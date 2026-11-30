---
name: knowledge-map
argument-hint: "[squad|all]"
description: >
  Bus-factor and knowledge-concentration analysis: which critical systems have only one person who
  can safely change them, which are one departure away, and a ranked knowledge-transfer plan that
  connects to the delegation-coaching and retention findings. Reads the knowledge-ownership,
  engineers, retention-signals, and initiative sources directly. Activate on "knowledge map",
  "/knowledge-map", "bus factor", "where is knowledge concentrated", "what if <person> leaves",
  "single points of failure". Produces a report in the configured output_dir.
---

# knowledge-map

Where the department has a bus factor of one, and the plan to fix it. Saved to
`<output_dir>/knowledge-map-<date>.md`.

## Does / does not

**Does:** read the ownership map, compute effective bus factor (accounting for
leads with reduced hands-on time and flight-risk secondaries), rank the gaps,
propose transfers.

**Does not:** reassign work or mandate pairing — it hands Marc the risk-ranked
list and a transfer plan.

## Definition of done

- [ ] Table of critical/high systems **plus any system at raw bus factor 1, whatever its criticality** (e.g., in the mock data, data-warehouse-and-pipelines is "medium" but has one owner and no secondary): primary owners, secondary owners, raw bus factor, **effective** bus factor (adjusted for lead status and flight risk), criticality.
- [ ] Ranked risk list: systems at hard bus-factor-1, then "one departure away".
- [ ] For each top risk: who to grow into it, how (pair on a real change, own the next initiative touching it), and roughly how long.
- [ ] Cross-reference: which of these trace to the same root cause as the delegation coaching (`leads.profiles`) and retention watch (`attrition-watch`).
- [ ] Report → `<output_dir>/knowledge-map-<date>.md`.

## Data it reads

- `knowledge.ownership` — systems, owners, depth, bus factor, notes
- `career.engineers` — who could be grown into a system (level, current focus)
- `career.retention-signals` — flight risk on current owners and secondaries
- `career.lead-levels` + `leads.profiles` — where a lead is the primary owner (reduces effective bus factor)
- `initiatives` + `planning.roadmap-candidates` — upcoming work that could be the vehicle for a transfer

## Phases

0. **Scope** — `$ARGUMENTS`: a squad or `all`.
1. **Effective bus factor** — start from the raw count of primary owners. Subtract for: a primary who is now a squad lead (less hands-on, count 0.5), a primary who is high flight risk (count 0.5 — e.g., in the mock data, bella-cruz on experimentation-platform), a secondary who is high flight risk (does not count as coverage), a system with no secondary at all (−0.5). State the adjustment. If `career.retention-signals` has no data, say so in the report and skip the flight-risk adjustment (do not guess who is a flight risk).
2. **Rank** — hard bus-factor-1 on a critical system first; then effective-1; then "one departure away".
3. **Transfer plan** — per top risk: the candidate (from `career.engineers`), the vehicle (a real change or an initiative from the roadmap — in the mock data, the CI overhaul is the vehicle for spreading pipeline ownership), and a rough duration.
4. **Root-cause tie-in** — note which gaps are the same story as a delegation coaching thread or a retention risk. Fixing one fixes several.
5. **Write** — put the `Config:` line under the title, then save the report. End with the single highest-risk system and the first concrete transfer step.

## House rules

- Effective bus factor, not the raw count. A lead who is "primary" on paper is often a 0.5.
- A flight-risk secondary does not count as coverage.
- Every transfer plan names a person and a vehicle. "Spread the knowledge" is not a plan.
- Prefer using already-planned work as the transfer vehicle — don't invent make-work.
