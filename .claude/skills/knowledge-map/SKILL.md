---
name: knowledge-map
argument-hint: "[squad|all] [--compare <hand-run report>]"
description: >
  Bus-factor and knowledge-concentration analysis: which critical systems have only one person who
  can safely change them, which are one departure away, and a ranked knowledge-transfer plan that
  connects to the delegation-coaching and retention findings. Reads the knowledge-ownership,
  engineers, retention-signals, and initiative sources directly. Activate on "knowledge map",
  "/knowledge-map", "bus factor", "where is knowledge concentrated", "what if <person> leaves",
  "single points of failure", "teaching pairs", "transfer plan". With `--compare <report>` it
  checks the at-risk systems against a hand-run bus-factor report and explains each difference.
  Produces a report in the configured output_dir.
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

- [ ] Table of critical/high systems **plus any system at raw bus factor 0 or 1, whatever its criticality** (e.g., in the mock data, data-warehouse-and-pipelines is "medium" but has one owner and no secondary): primary owners, secondary owners, raw bus factor, **effective** bus factor (adjusted for lead status and flight risk), criticality.
- [ ] Ranked risk list: systems nobody owns ("none": raw bus factor 0 or no named primary, counted by the script as no-owner), then hard bus-factor-1, then "one departure away".
- [ ] **Teaching pairs as the transfer plan**: for every at-risk system (nobody owns it, raw 1, or effective below 2), a pair — teacher (the primary whose knowledge is most likely to walk out) and learner — from `scripts/bus-factor.py`, with the vehicle (a real change or a planned initiative), how (pair on it, learner drives, teacher reviews) and roughly how long. A system with no possible learner shows "gap"; a system nobody owns has teacher "gap" (nobody is left to teach) and a learner from the same squad, or "gap".
- [ ] Owner check: each system's squad against `org.ownership-claims` (or the world-model snapshot in `<output_dir>` when one exists; otherwise say "no snapshot"). A disputed owner is a finding: a transfer inside the wrong team doesn't fix it.
- [ ] With `--compare <report>`: the at-risk systems here vs the hand-run report — same, missing, extra — and an explanation for each difference.
- [ ] Cross-reference: which of these trace to the same root cause as the delegation coaching (`leads.profiles`) and retention watch (`attrition-watch`).
- [ ] Every number (raw and effective bus factor, counts) comes from `python scripts/bus-factor.py` and is in the Figures table with its `--fact` Check; `claims-check.py` and `drift-check.py` pass.
- [ ] Report → `<output_dir>/knowledge-map-<date>.md`, opening with the header from `templates/_header.md`.

## Data it reads

- `knowledge.ownership` — systems, owners, depth, bus factor, notes (a department's bus-factor and skill-map export, read through the loader so a `fields` map renames its fields)
- `org.ownership-claims` — who each source says owns each system (the owner check)
- `org` — squad leads and teams (who counts as a lead)
- `career.engineers` — who could be grown into a system (level, current focus)
- `career.retention-signals` — flight risk on current owners and secondaries
- `career.lead-levels` + `leads.profiles` — where a lead is the primary owner (reduces effective bus factor)
- `initiatives` + `planning.roadmap-candidates` — upcoming work that could be the vehicle for a transfer

## Phases

0. **Scope** — `$ARGUMENTS`: a squad or `all`, and `--compare <report>` if given.
   Run `python scripts/bus-factor.py --json` (add `--squad`, `--compare`). It
   reads `knowledge.ownership` through `scripts/load-source.py`, so a local
   config's `fields` map (a real export's own field names) works unchanged.
   **Every number in the report comes from this script.** Copy its notes ("no
   data for ...", "no snapshot") into the report.
1. **Effective bus factor** — the script applies these rules; state them and each system's adjustment: start from the raw count of primary owners. Subtract for: a primary who is now a squad lead (less hands-on, count 0.5), a primary who is high flight risk (count 0.5 — e.g., in the mock data, bella-cruz on experimentation-platform), a secondary who is high flight risk (does not count as coverage), a system with no secondary at all (−0.5). State the adjustment. If `career.retention-signals` has no data, say so in the report and skip the flight-risk adjustment (do not guess who is a flight risk).
2. **Rank** — a system nobody owns first (tier "none": nobody can change it, so it is worse than one departure away); then hard bus-factor-1 on a critical system; then effective-1; then "one departure away".
3. **Transfer plan (teaching pairs)** — start from the script's teacher and learner
   for each at-risk system. Keep them unless the evidence says otherwise (the
   learner is already stretched, or is on the watch list): then pick another and
   say why. Per pair: the candidate (from `career.engineers`), the vehicle (a real change or an initiative from the roadmap — in the mock data, the CI overhaul is the vehicle for spreading pipeline ownership), and a rough duration.
4. **Root-cause tie-in** — note which gaps are the same story as a delegation coaching thread or a retention risk. Fixing one fixes several.
5. **Owner check** — the script's "Owner claims" column: `agreed`, `conflict (a vs b)`,
   `no-owner`, `unclaimed`, or that the claims name another team. A conflict on an
   at-risk system goes in the findings with who to ask.
6. **Compare** (with `--compare`) — list the systems both reports call at risk,
   the ones only this run finds, and the ones only the hand-run report has. Explain
   each difference from the data (a rule the hand-run report didn't apply, a newer
   source, a renamed field). The pilot on a real department's bus-factor data runs
   from that department's own workspace with its local config, not from this repo.
7. **Write** — header from `templates/_header.md` (Config, As of, Tier, Sources,
   Summary), then the report, then the Figures table (Check:
   `python scripts/bus-factor.py --fact <id>`). End with the single highest-risk
   system and the first concrete transfer step.

## House rules

- Effective bus factor, not the raw count. A lead who is "primary" on paper is often a 0.5.
- A flight-risk secondary does not count as coverage.
- Every transfer plan names a person and a vehicle. "Spread the knowledge" is not a plan.
- Prefer using already-planned work as the transfer vehicle — don't invent make-work.
- A teaching pair is two names and a vehicle. A pair whose learner is high flight risk is not a pair.
