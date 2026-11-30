---
name: vendor-renewals
argument-hint: "[vendor-id|all|ai|portfolio] [--horizon days]"
description: >
  Deep analysis of vendor renewals: utilisation trend per vendor, right-sizing and consolidation
  opportunities with dollar figures, build-vs-buy flags, negotiation leverage, and a per-renewal
  recommendation with its decision deadline. Goes beyond ops-calendar's date surfacing into the
  "what should we actually do" for each contract. Also covers AI tool adoption: seats vs evidence of
  use per AI tool and an SDLC-stage map of where AI tools are used, from scripts/ai-adoption.py; a
  tool with no usage data is reported as unknown, never guessed. Mode `portfolio` = the whole tool
  estate at once: cost per engineer per category, overlapping tools in one category, and utilisation,
  from scripts/vendor-portfolio.py, with a vendor billed through the cloud bill counted once. Reads the
  vendor, usage-history, finops, ADR and org sources directly. Activate on "vendor renewals",
  "/vendor-renewals", "renewal analysis", "are we overpaying for <vendor>", "vendor consolidation",
  "should we renew <vendor>", "ai tool adoption",
  "are we using our AI seats", "where do we use AI in the SDLC"; `portfolio` on "tool estate",
  "tool portfolio", "what do we spend on tools per engineer", "overlapping tools". Produces a report in
  the configured output_dir.
---

# vendor-renewals

Per-contract: renew, right-size, consolidate, or drop — with the number and the
deadline. Saved to `<output_dir>/vendor-renewals-<date>.md`. The `portfolio`
mode looks at the whole estate instead of one renewal at a time; see "Mode:
portfolio".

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
- [ ] **AI tool adoption** (`all` and `ai`): per tool — seats, 30-day active users, use %, idle seats, class (well used / under-used / no usage data), the usage export it rests on; an SDLC-stage map (stage, tools, coverage); every figure from `scripts/ai-adoption.py` in the Figures table with its `--fact` Check, and `python scripts/claims-check.py <report>` passes.
- [ ] Every AI tool without usage data is named as such ("no usage data — admin export needed"), with no use %, no idle-seat count and no right-sizing number for it.
- [ ] Report → `<output_dir>/vendor-renewals-<date>.md` (`vendor-renewals-ai-<date>.md` for `ai`), opening with the `templates/_header.md` block.

## Mode: portfolio — definition of done

- [ ] The estate in one table: every tool (vendors and AI tools) with annual cost (engineering's share), seats, active, use %, class and 6-month trend; cloud infrastructure named as excluded (finops-review covers the cloud bill).
- [ ] Cost per engineer per category, and for the whole estate, against `org`'s engineering headcount; tools with no price on file named as "cost unknown", never estimated.
- [ ] Overlaps: every category with two or more tools, with the tools and what each is used for; a recommendation per overlap (keep both, consolidate, or get data first).
- [ ] Utilisation: the under-used and declining tools, and the tools with no usage data.
- [ ] A vendor billed through the cloud bill is counted once, at its contract cost; the report names the cloud line it is (in the mock data, Datawatch is `observability_passthrough`) and says it is not added again.
- [ ] Right-size effect: the saving on file and the estate cost and cost per engineer after it.
- [ ] Every figure from `python scripts/vendor-portfolio.py` in the Figures table with its `--fact` Check; `claims-check.py` and `drift-check.py` pass.
- [ ] Report → `<output_dir>/vendor-renewals-portfolio-<date>.md` using `templates/vendor-renewals-portfolio.md`, opening with the `templates/_header.md` block (Tier: internal).

## Data it reads

- `vendors.vendors` — contracts, costs, renewal/notice dates, auto-renew
- `vendors.usage-history` — 6-month utilisation trend + per-vendor recommendation seed
- `finops.cloud-spend` — where a vendor is also a cloud passthrough line
- `quality.adr-log` — ADRs tied to a vendor decision
- `calendar.business-events` — the budget-submission date, for timing
- `tools.ai-adoption` — AI tools: seats, the SDLC stages each is meant for, 30-day active users where an admin export exists
- `org` — engineering headcount, for cost per engineer (`portfolio`)

## Phases

0. **Scope** — `$ARGUMENTS`: a vendor id, `ai` (only phase 6a), `portfolio` (only phase 6b), or `all` (phases 1–6 and 6a) within `--horizon` (default 120 days). A vendor is in scope if its `renewal_date` **or** its `notice_deadline` falls inside the horizon — the notice deadline is when the decision is due, and a 2027 renewal can have a 2026 notice date (in the mock data, DataPipe, PagerAlert). Flag any notice deadline that falls on a weekend; the real last day is usually the Friday before.
1. **Utilisation** — per vendor, plot licensed vs active over 6 months. Classify: growing / stable / declining, and the utilisation %.
2. **Right-size** — for under-utilised vendors, the specific cut and the saving. For declining-usage vendors, ask whether it's needed at all in FY27.
3. **Consolidate** — capability overlaps. In the mock data, Datawatch (40%, declining) vs built-in observability is the worked example: switching cost vs the $180k/year.
4. **Build vs buy** — where an ADR is open (e.g., in the mock data, FeatureGate's experimentation module vs building experiment-wrapper; ephemeral runners vs GitFlow CI), state how the renewal decision and the ADR interact.
5. **Leverage** — per renewal: what gives Marc negotiating power (multi-year, declining spend elsewhere, alternatives, end-of-quarter timing).
6. **Recommend** — renew / right-size / consolidate / drop, with the deadline and the annual dollar effect. Total it.
6a. **AI tool adoption** — run `python scripts/ai-adoption.py --json`. If it says "no data for `tools.ai-adoption`" (the key is none until admin access exists), write exactly that and skip the section. Otherwise:
   - **Seats vs evidence of use:** one row per tool from the script. A tool with no `usage` block is **no usage data** — its use is unknown, not zero. Say which export is missing; do not estimate its use, idle seats or a saving. Totals (idle seats, active users) cover only tools with data, and say so.
   - **Right-size:** for an under-used tool (use under 70%), the script's seat cut (to ~85% use; `ai.<tool>.seat-cut`); dollar effect only if a contract cost exists in `vendors.vendors`, else "cost unknown".
   - **SDLC-stage map:** the script's stage table — each stage, the tools meant for it, and coverage: evidence of use / seats, no usage data / no tool. A stage covered only by a tool without data is a gap in evidence, not proof of use.
   - **Decision asked for:** usually "get the admin export for <tool> before its renewal", and any seat cut.
6b. **Portfolio** — run `python scripts/vendor-portfolio.py --json`. **Every number comes from it**; do not add, scale or round any yourself. Copy each "no data for <key>" it gives into the report.
   - **Estate:** one row per tool from the script. An AI tool has no price on file: its cost is "cost unknown" and it is out of every total, which say so.
   - **Per engineer:** the category table (annual, per engineer) and the estate total, before and after the right-size on file.
   - **Overlaps:** each category the script flags (an AI tool's category is the SDLC stage it serves). Say what each tool in it is for and what the overlap costs, or that the cost is unknown; recommend keep, consolidate, or get the usage export first. Overlap with a capability no contract covers (in the mock data, Datawatch vs the cloud's built-in observability) comes from the usage-history notes, not the script: label it as such.
   - **Count once:** for each passthrough the script lists, name the cloud line and say the vendor is counted once at its contract cost.
   - **Decision asked for:** the nearest deadline among the under-used or overlapping tools.
7. **Write** — open with the `templates/_header.md` block (Config, As of, Tier, Sources, Summary), then save the report. End with the most urgent decision (nearest notice deadline). Every computed figure goes in the Figures table; run `python scripts/claims-check.py <report>`.

## House rules

- Utilisation trend beats a single snapshot — a stable 60% and a declining 60% are different decisions.
- "Auto-renew + declining usage" is the worst combination — surface it first.
- The opposite trap: a well-used vendor with `auto_renew: false` lapses if nobody acts. Say "actively renew" with the date.
- Tie every build-vs-buy to its ADR; don't re-decide it here, frame it.
- Every recommendation has a dollar figure and a date, or it's not a recommendation.
- No usage data is a finding, not a zero. Never infer an AI tool's use from its seats, its stage, or another tool.
- Count each dollar once. A vendor billed through the cloud bill (`billed_via` in `vendors.vendors`; in the mock data, Datawatch is the cloud bill's `observability_passthrough` line) is one contract: its right-size saving comes off the cloud line, and no total adds the contract and the cloud line together.
