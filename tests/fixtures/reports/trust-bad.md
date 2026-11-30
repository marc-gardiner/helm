# Trust layer test report (bad)

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `org`, `knowledge.ownership`, `finops.waste`, `incidents.postmortems`

## Summary
- **Main finding:** Test fixture with two planted faults: one wrong figure and one contradicted fact.
- **Headline numbers:** 28 engineers (`org`)
- **Decisions asked for:** none
- **Open questions:** none

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| org.engineering-headcount | Engineers in the department (planted wrong: the data says 27) | 28 | `org` | `python scripts/load-source.py org --get totals.engineering_headcount` |
| knowledge.bus-factor-1 | Systems with bus factor 1 | 3 | `knowledge.ownership` | `python scripts/load-source.py knowledge.ownership --count summary.bus_factor_1` |
| incidents.sev1-count | Sev-1 incidents this quarter (planted: history/ says 2 for the same date) | 3 | `incidents.postmortems` | |
