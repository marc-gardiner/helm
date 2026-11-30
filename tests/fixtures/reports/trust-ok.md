# Trust layer test report (good)

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `org`, `knowledge.ownership`, `finops.waste`, `incidents.postmortems`

## Summary
- **Main finding:** Test fixture for scripts/claims-check.py and scripts/drift-check.py. Every figure is right.
- **Headline numbers:** 27 engineers (`org`); 3 systems at bus factor 1 (`knowledge.ownership`)
- **Decisions asked for:** none
- **Open questions:** none

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| org.engineering-headcount | Engineers in the department | 27 | `org` | `python scripts/load-source.py org --get totals.engineering_headcount` |
| knowledge.bus-factor-1 | Systems with bus factor 1 | 3 | `knowledge.ownership` | `python scripts/load-source.py knowledge.ownership --count summary.bus_factor_1` |
| finops.monthly-waste | Identified waste per month (USD) | 32,000 | `finops.waste` | `python scripts/load-source.py finops.waste --get total_monthly_waste_usd` |
| incidents.sev1-count | Sev-1 incidents this quarter | 2 | `incidents.postmortems` | |
