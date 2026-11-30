---
name: vendor-renewals
argument-hint: "[vendor-id|all] [--horizon days]"
description: >
  Deep analysis of vendor renewals: utilisation trend per vendor, right-sizing and consolidation
  opportunities with dollar figures, build-vs-buy flags, negotiation leverage, and a per-renewal
  recommendation with its decision deadline. Goes beyond ops-calendar's date surfacing into the
  "what should we actually do" for each contract. Reads the vendor, usage-history, finops, and ADR
  sources directly. Activate on "vendor renewals", "/vendor-renewals", "renewal analysis", "are we
  overpaying for <vendor>", "vendor consolidation", "should we renew <vendor>". Produces a report in
  the configured output_dir.
---

# vendor-renewals

Per-contract: renew, right-size, consolidate, or drop — with the number and the
deadline. Saved to `<output_dir>/vendor-renewals-<date>.md`.

## Does / does not

**Does:** analyse utilisation trends, compute right-sizing savings, flag overlap
and build-vs-buy, assemble negotiation leverage, recommend per vendor.

**Does not:** contact vendors, sign or cancel anything. It produces the position
Marc takes into the renewal.

## Definition of done

- [ ] Per vendor in scope: cost, licensed vs active units, 6-month utilisation trend, renewal + notice dates.
- [ ] Right-sizing: for any vendor below ~70% utilisation, the seat/tier cut and the annual saving.
- [ ] Consolidation / overlap: vendors with overlapping capability (e.g., in the mock data, Datawatch vs built-in observability), with the switching cost.
- [ ] Build-vs-buy flags where an ADR or initiative touches the vendor (e.g., in the mock data, FeatureGate ↔ ADR-018, GitFlow CI ↔ ADR-017).
- [ ] Negotiation leverage per renewal: multi-year willingness, declining usage, competitive alternatives, timing.
- [ ] Recommendation per vendor with the decision deadline; total annual saving if all recommendations are taken.
- [ ] Report → `<output_dir>/vendor-renewals-<date>.md`.

## Data it reads

- `vendors.vendors` — contracts, costs, renewal/notice dates, auto-renew
- `vendors.usage-history` — 6-month utilisation trend + per-vendor recommendation seed
- `finops.cloud-spend` — where a vendor is also a cloud passthrough line
- `quality.adr-log` — ADRs tied to a vendor decision
- `calendar.business-events` — the budget-submission date, for timing

## Phases

0. **Scope** — `$ARGUMENTS`: a vendor id, or `all` within `--horizon` (default 120 days). A vendor is in scope if its `renewal_date` **or** its `notice_deadline` falls inside the horizon — the notice deadline is when the decision is due, and a 2027 renewal can have a 2026 notice date (in the mock data, DataPipe, PagerAlert). Flag any notice deadline that falls on a weekend; the real last day is usually the Friday before.
1. **Utilisation** — per vendor, plot licensed vs active over 6 months. Classify: growing / stable / declining, and the utilisation %.
2. **Right-size** — for under-utilised vendors, the specific cut and the saving. For declining-usage vendors, ask whether it's needed at all in FY27.
3. **Consolidate** — capability overlaps. In the mock data, Datawatch (40%, declining) vs built-in observability is the worked example: switching cost vs the $180k/year.
4. **Build vs buy** — where an ADR is open (e.g., in the mock data, FeatureGate's experimentation module vs building experiment-wrapper; ephemeral runners vs GitFlow CI), state how the renewal decision and the ADR interact.
5. **Leverage** — per renewal: what gives Marc negotiating power (multi-year, declining spend elsewhere, alternatives, end-of-quarter timing).
6. **Recommend** — renew / right-size / consolidate / drop, with the deadline and the annual dollar effect. Total it.
7. **Write** — put the `Config:` line under the title, then save the report. End with the most urgent decision (nearest notice deadline).

## House rules

- Utilisation trend beats a single snapshot — a stable 60% and a declining 60% are different decisions.
- "Auto-renew + declining usage" is the worst combination — surface it first.
- The opposite trap: a well-used vendor with `auto_renew: false` lapses if nobody acts. Say "actively renew" with the date.
- Tie every build-vs-buy to its ADR; don't re-decide it here, frame it.
- Every recommendation has a dollar figure and a date, or it's not a recommendation.
