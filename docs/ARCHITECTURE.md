# Helm — architecture

Helm is a Claude Code project, not an application. It has no runtime, no build, no
dependencies. It is four things:

```
CLAUDE.md          the persona — always loaded, sets who Helm is and the house style
.claude/skills/    22 skills — each a workflow Claude runs on request
mock-data/         the fictional department the skills operate on
templates/         report skeletons the skills fill in
scripts/           check-fixtures.py — keeps the fixtures' totals honest
.untracked/        generated reports (git-ignored)
docs/              this file + FEATURES.md (the inventory)
```

## The layers

### 1. Persona (`CLAUDE.md`)

Always in context for any session opened in `helm/`. Defines the four pillars, the
tone (pragmatic, executive-ready, scaffolded output, name the decision), and points
at `mock-data/` as the data source. Kept deliberately short — detail lives in
`docs/FEATURES.md`, not here.

### 2. Skills (`.claude/skills/<name>/SKILL.md`)

Each skill is one Markdown file with:

- **Frontmatter** — `name`, `argument-hint`, and a `description` that includes the
  trigger phrases. The description is what Claude matches against to auto-activate.
- **Does / does not** — the scope boundary. Every skill is read-and-report; none
  change a real system.
- **Definition of done** — a checklist the output must satisfy.
- **Data it reads** — the exact fixture paths.
- **Phases** — numbered steps, ending in "write the report to `.untracked/`".
- **House rules** — the judgement calls that keep the output honest.

Skills do not call each other as code. Composition is by instruction: a skill's
phases may say "run the reasoning of `okr-review`" and Claude does that inline.

### 3. Fixtures (`mock-data/`)

JSON for anything numeric or structured, Markdown for narrative (lead profiles,
post-mortems, retros, ladders). One coherent fictional department with an
interconnected root-cause story (see `mock-data/README.md` and the through-line in
`FEATURES.md`). Conventions: ISO dates, "today" is 2026-09-01, USD plain numbers,
`direction: lower-is-better` on metrics where that matters.

### 4. Templates (`templates/`)

Skeletons with `{placeholders}`. A skill fills one in rather than inventing a
structure each time. Templates exist for the artifacts Marc reuses — briefs,
agendas, ADRs, plans, rubrics. Pure audit skills define their format inline.

## Adding a skill

1. Create `mock-data/<area>/<file>.json` (or `.md`) with the data the skill needs.
   Wire at least one hook into the existing through-line so it doesn't stand alone.
2. Create `.claude/skills/<name>/SKILL.md` on the pattern above.
3. Add a template to `templates/` only if the output is a reusable artifact.
4. Update: `docs/FEATURES.md` (the inventory row), `CLAUDE.md` (the pillar list),
   `mock-data/README.md` (the fixture + through-line note), `CHANGELOG.md`.
5. Run `python scripts/check-fixtures.py`. It validates the JSON and re-derives
   every summary total from its detail rows (counts, sums, mirrored edges, dates
   computed from other dates), and exits non-zero on a mismatch. If the new
   fixture states a total, add a check for it there. Then do one end-to-end run
   and save the sample report.

## Going from mock to real (the connector plan)

Every skill names its fixtures in one "Data it reads" section. To connect a real
system:

1. Build an adapter that produces the **same shape** as the fixture, from the real
   source (Trello board → `metrics/flow.json` shape; cloud billing export →
   `finops/cloud-spend.json` shape).
2. Point the skill's "Data it reads" at the adapter instead of the fixture.
3. Keep the fixture as the test input for that skill.

The fixture shapes are the interface. This is why the fixtures are designed as
clean, minimal schemas rather than dumps of real tool output.

Connector targets, in rough priority order: Trello/Jira (`flow-audit`), cloud
billing (`finops-review`), Google Calendar (`ops-calendar`), an HRIS or
spreadsheet (`career/*`), a vuln scanner (`security-posture`), the support tool
(`support-triage`). These are on `ROADMAP.md` and are the one part of Helm that
isn't cheap — they need the real systems and real credentials.

## What Helm is not

- Not a dashboard. Output is decision-ready reports, not live metrics.
- Not an automation. It does not change boards, tickets, calendars, or configs.
- Not a system of record. `mock-data/` is fixtures; the real records stay in the
  real tools.
