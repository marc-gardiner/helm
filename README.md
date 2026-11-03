# Helm

An operating companion for running a software engineering department. Helm is a
Claude Code project: open a session in this directory and Claude acts as **Helm**,
an operational partner to the Director of Engineering, working across delivery,
people, governance, and finance.

It runs against a **mock department** (`mock-data/`) so every capability works
end-to-end before any real system is connected. The fixtures are invented but
interconnected — one root-cause story runs through the metrics, the initiative, the
OKRs, the support backlog, and the cloud bill.

## Use it

Start a session here and ask, or invoke a skill directly. A few of the 22:

| Ask | Skill |
|---|---|
| "Where are we slow?" | `flow-audit` |
| "Does the FY27 roadmap fit our capacity?" | `capacity-plan` |
| "Prep my 1:1 with Tomás" | `one-on-one-kit tomas-guerrero` |
| "Who might we lose?" | `attrition-watch` |
| "What has a bus factor of 1?" | `knowledge-map` |
| "Draft the board pack" | `exec-brief --audience board` |
| "Are we SOC 2 ready?" | `security-posture` |
| "What should we fix from support?" | `support-triage` |
| "Run a retro on the last sprint" | `retro sprint 2026-S18` |
| "What could go wrong with Unified Checkout?" | `risk-scan unified-checkout` |
| "Is this the right team structure?" | `org-design` |

Full list with triggers, inputs, and outputs: **`docs/FEATURES.md`**.
Reports are written to `.untracked/`.

## Layout

```
CLAUDE.md              Helm persona + pillars + data pointers (always on)
docs/FEATURES.md       the feature inventory — all 22 skills
docs/ARCHITECTURE.md   how it's built; how to add a skill; the connector plan
mock-data/             the fictional department — see mock-data/README.md
templates/             report skeletons the skills fill in
scripts/               check-fixtures.py — re-derives the fixtures' summary totals
.claude/skills/        22 skills
.untracked/            generated reports (git-ignored)
ROADMAP.md             what's next (mostly: live connectors)
CHANGELOG.md           what's been done
```

## Status

v2.1 — 22 skills across the four pillars, running against mock data. Live connectors
(Trello/Jira, cloud billing, Google Calendar, vuln scanner, support tool, HRIS)
are the remaining work — they need the real systems. See `ROADMAP.md`.
