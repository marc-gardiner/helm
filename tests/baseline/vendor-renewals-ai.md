# Vendor renewals — AI tool adoption — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `tools.ai-adoption`

## Summary
- **Main finding:** of 54 paid AI seats, 44 have usage data and 30 of those were used in the last 30 days; the review tool is a third used, and the testing tool has no usage data at all, so whether it is used is unknown.
- **Headline numbers:** 4 tools, 54 seats (`tools.ai-adoption`); 14 idle seats among tools with data; TestForge: no usage data (10 seats); ReviewLens 33% used, seat cut 7 (`tools.ai-adoption`).
- **Decisions asked for:** get TestForge's admin export before its renewal (tool owner); cut ReviewLens to 5 seats at renewal (Marc).
- **Open questions:** what does each seat cost? `tools.ai-adoption` has no prices, so no saving is stated. (Finance / tool owners)

## Seats vs evidence of use

| Tool | Seats | Active (30 d) | Use % | Idle seats | Class | Usage export |
|---|---|---|---|---|---|---|
| CodeMate | 27 | 21 | 78 | 6 | well used | admin-export:codemate-2026-08 |
| ReviewLens | 12 | 4 | 33 | 8 | under-used | admin-export:reviewlens-2026-08 |
| TestForge | 10 | no usage data | — | — | no usage data | none: admin export needed |
| SpecDraft | 5 | 5 | 100 | 0 | well used | admin-export:specdraft-2026-08 |

Totals cover only the three tools with data. TestForge's use is unknown, not zero: no estimate is made for it.

**Right-size:** ReviewLens — cut 7 seats (to ~85% use). Cost unknown, so no dollar figure.

## SDLC-stage map

| Stage | Tools | Coverage |
|---|---|---|
| planning | SpecDraft | evidence of use |
| requirements | SpecDraft | evidence of use |
| design | — | no tool |
| coding | CodeMate | evidence of use |
| review | CodeMate, ReviewLens | evidence of use |
| testing | TestForge | seats, no usage data |
| release | — | no tool |
| operations | — | no tool |

Testing is covered only by a tool with no usage data: a gap in evidence, not proof of use.

Most urgent decision: the TestForge admin export, before anyone renews it blind.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| ai.tools | AI tools paid for | 4 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.tools` |
| ai.seats | AI seats paid for | 54 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.seats` |
| ai.seats-with-data | seats on tools with usage data | 44 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.seats-with-data` |
| ai.active-with-data | active users on those tools | 30 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.active-with-data` |
| ai.idle-seats | idle seats on tools with data | 14 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.idle-seats` |
| ai.no-usage-data | tools with no usage data | TestForge | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.no-usage-data` |
| ai.seats-no-usage-data | seats with no usage data | 10 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.seats-no-usage-data` |
| ai.codemate.use-pct | CodeMate use % | 78 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.codemate.use-pct` |
| ai.reviewlens.use-pct | ReviewLens use % | 33 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.reviewlens.use-pct` |
| ai.reviewlens.seat-cut | ReviewLens seat cut to ~85% use | 7 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.reviewlens.seat-cut` |
| ai.testforge.use-pct | TestForge use % | no usage data | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.testforge.use-pct` |
| ai.specdraft.use-pct | SpecDraft use % | 100 | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.specdraft.use-pct` |
| ai.stages-no-tool | SDLC stages with no AI tool | design, release, operations | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.stages-no-tool` |
| ai.stages-no-evidence | stages covered only by tools without data | testing | `tools.ai-adoption` | `python scripts/ai-adoption.py --fact ai.stages-no-evidence` |
