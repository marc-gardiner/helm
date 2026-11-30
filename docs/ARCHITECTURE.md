# Helm — architecture

Helm is a Claude Code project, not an application. It has no runtime, no build, no
dependencies. It is five things:

```
CLAUDE.md          the persona — always loaded, sets who Helm is and the house style
.claude/skills/    30 skills — each a workflow Claude runs on request
helm.config.example.toml   the config: every source key -> mock-data/ (the default)
helm.config.local.toml     a user's real sources (git-ignored; optional)
mock-data/         the fictional department — test data for the skills
templates/         report skeletons the skills fill in; _header.md opens every report
scripts/           check-config.py (config + skills), check-fixtures.py (fixture totals),
                   load-source.py (read a key with renames and drops), the trust layer
                   (claims-check, drift-check, share-check, leak-check), check-snapshot.py
                   and per-skill fact scripts (escalation-stats, flow-stats, capacity-hours,
                   world-model, repo-standards, ...): each prints a table, --json, or one
                   --fact value, so a report's Figures table can be re-checked
tests/             baseline reports, test configs, the equivalence test, bughunt/, features/,
                   ui/ (the UI's API tests), e2e/ (browser journeys)
ui/                the local UI (python ui/server.py): a page over the reports, figures,
                   sources and skills, which can also run a skill through Claude Code
.untracked/        generated reports (git-ignored; the example config's output_dir)
docs/              this file, FEATURES.md (the inventory), SOURCES.md (the source keys),
                   manager-readme-example.md (a fictional filled-in manager README)
```

## The layers

### 1. Persona (`CLAUDE.md`)

Always in context for any session opened in `helm/`. Defines the four pillars, the
tone (pragmatic, executive-ready, scaffolded output, name the decision), and the
resolution rule: how a skill turns its source keys into data through the config. Kept deliberately short — detail lives in
`docs/FEATURES.md`, not here.

### 2. Skills (`.claude/skills/<name>/SKILL.md`)

Each skill is one Markdown file with:

- **Frontmatter** — `name`, `argument-hint`, and a `description` that includes the
  trigger phrases. The description is what Claude matches against to auto-activate.
- **Does / does not** — the scope boundary. Every skill is read-and-report; none
  change a real system.
- **Definition of done** — a checklist the output must satisfy.
- **Data it reads** — one bullet per input: the source key(s) in backticks, then
  ` — ` and what the skill uses it for. Never a path.
- **Phases** — numbered steps, ending in "write the report to `<output_dir>`".
- **House rules** — the judgement calls that keep the output honest.

Skills do not call each other as code. Composition is by instruction: a skill's
phases may say "run the reasoning of `okr-review`" and Claude does that inline.

### 3. Sources and config (`docs/SOURCES.md`, `helm.config.*.toml`)

A skill never names a path. It names a **source key** (`knowledge.ownership`), and
the config says where that key lives. `docs/SOURCES.md` is the interface: every key,
what it represents, and the fields skills rely on. A source can be a fixture file
(`file`, `glob`), documents in another layout (`docs`, with `notes` on where to
look), a read-only CLI (`command`), a connected MCP service (`mcp`), or `none`.
The resolution rule is in `CLAUDE.md`.

`helm.config.example.toml` points every key at `mock-data/` and is the default.
`helm.config.local.toml` (git-ignored) points keys at a real workspace. Neither the
local config nor anything it points at — data or reports — ever enters this repo.
`scripts/check-config.py` validates a config and the skills against it; a config
that reads real data must write its reports outside the repo (E9), and may sit
inside the repo only as the git-ignored local config (E7). Its `context` files count
as data it reads, and a link inside `mock-data/` counts as where it points.

Each key in `docs/SOURCES.md` also has a `Tier:` (private / internal / shareable)
and a `Drop fields:` list. A config entry may add a `fields` map that renames a real
source's fields to Helm's names. `scripts/load-source.py <key>` applies both, so a
skill reading such a key never sees a dropped field.

### 3a. The trust layer (`templates/_header.md`, `scripts/`)

Every report opens with the same header (config, as-of date, tier, sources) and a
summary, and a report that states computed numbers ends with a Figures table. Each
row has a stable fact id and, where a script can compute it, a `python scripts/...`
Check. Four scripts check a report before anyone relies on it:

| Script | Fails when |
|---|---|
| `claims-check.py <report>` | a Check prints a different value than the report states |
| `drift-check.py <report>` | the report contradicts an earlier report on the same fact id and as-of date |
| `share-check.py <report> --share leads\|manager` | the report or any source it read is private, its `Config:` line names another config than the one in force, or the leak check finds a name |
| `leak-check.py <report>` | a person's or customer's name from `people.names` appears (run as the `checks.leak` source) |

High-stakes reports also get a challenge step (a fresh pass that re-checks each
claim against its source). `scripts/check-snapshot.py` validates the `world-model`
ownership snapshot other skills read.

### 3b. The local UI (`ui/`)

`python ui/server.py` serves a web page over the other layers; it adds no data and no
numbers of its own. A standard-library `ThreadingHTTPServer` on `127.0.0.1` serves
static screens (`ui/static/views/*.js`, one file per screen) and a JSON API
(`ui/helm_ui/*.py`, one module per area, each endpoint registered with `@route`). It
reuses the scripts directly: `check-config.py` for keys, tiers and config health,
`report_parts.py` to parse reports, `claims-check.run_checks()` and
`drift-check.compare()` for trust status, and `share-check.py` as a subprocess.
Figure scripts run as subprocesses with an argument list, the config in force in
`HELM_CONFIG`, and the same write-flag refusal `claims-check.py` applies to a Check.

| Area | Module | Screen |
|---|---|---|
| Home: decisions asked for, coming up, risks, failing checks, stale reports, config health, pinned figures (`ui/home.toml`) | `home.py` | `home.js` |
| Reports browser and report view, Markdown rendered on the server (all HTML escaped), Mermaid from the vendored file | `reports.py`, `markdown.py` | `reports.js`, `report.js` |
| Claims, drift and share status (a background worker; cached by report hash and config) | `checks.py` | in `report.js` |
| Sources and skills inventory; `check-config.py --json` | `inventory.py` | `sources.js`, `skills.js` |
| Figure explorer and fact history | `figures.py` | `figures.js`, `fact.js` |
| Run a skill (Phase 2): plan and refusals, the `claude -p` command, progress over SSE, time limit, cancel (process tree), checks on what it wrote | `runs.py` | `run.js`, `runs.js` |
| The config in force, the request guard | `core.py`, `security.py`, `meta.py` | top bar in `app.js` |

Its rules: loopback only, a per-session token the page sends as an `X-Helm-Token`
header (no cookie: cookies reach every port on 127.0.0.1), `Host`, `Origin` and
`Sec-Fetch-Site` checked, a strict CSP and no outbound call; writes only
under `<output_dir>/.helm-ui/` (never a `.md`, since `drift-check.py` reads every one);
with real data nothing runs on page load. Its tests are in `tests/ui/` (the API and the
checks) and `tests/e2e/` (the real server and a headless Chrome or Edge clicking through
the journeys, failing on any JavaScript error or failed request).

### 4. Test data (`mock-data/`)

The fictional department the example config points at. JSON for anything numeric or structured, Markdown for narrative (lead profiles,
post-mortems, retros, ladders). One coherent fictional department with an
interconnected root-cause story (see `mock-data/README.md` and the through-line in
`FEATURES.md`). Conventions: ISO dates, "today" is 2026-09-01, USD plain numbers,
`direction: lower-is-better` on metrics where that matters.

### 5. Templates (`templates/`)

Skeletons with `{placeholders}`. A skill fills one in rather than inventing a
structure each time. Templates exist for the artifacts Marc reuses — briefs,
agendas, ADRs, plans, rubrics. Pure audit skills define their format inline.

## Adding a skill

1. If the skill needs data no key covers yet, add a key: a section in
   `docs/SOURCES.md` (what it represents, its `Tier:` and `Drop fields:` lines, the
   fields skills rely on), a line in
   `helm.config.example.toml`, and the fixture in `mock-data/<area>/<file>.json`
   (or `.md`). Wire at least one hook into the existing through-line so it
   doesn't stand alone.
2. Create `.claude/skills/<name>/SKILL.md` on the pattern above. "Data it reads"
   names source keys only; mock names in phases are marked as examples.
3. Add a template to `templates/` only if the output is a reusable artifact.
4. Update: `docs/FEATURES.md` (the inventory row), `CLAUDE.md` (the pillar list),
   `mock-data/README.md` (the fixture + through-line note), `CHANGELOG.md`.
5. Run `python tests/run-tests.py` (24 steps: check-config, check-fixtures, the test
   configs, the bad-skills check, the equivalence test, `tests/bughunt/`, `tests/features/`,
   `tests/ui/` and `tests/e2e/`). `python scripts/check-fixtures.py` on its own: It validates the JSON and re-derives
   every summary total from its detail rows (counts, sums, mirrored edges, dates
   computed from other dates), and exits non-zero on a mismatch. If the new
   fixture states a total, add a check for it there. Then do one end-to-end run
   and save the sample report.

## Going from mock to real

No skill changes are needed to point Helm at a real department. Copy
`helm.config.example.toml` to `helm.config.local.toml`, drop `today`, set `output_dir`
to a folder outside this repo (E9), and change one `[sources]` entry at a time:

| Real data today | Config entry |
|---|---|
| A file in the fixture shape | `{ kind = "file", path = "..." }` |
| Docs in some other layout (wiki export, spreadsheet notes) | `{ kind = "docs", path = "...", notes = "where each field is" }` |
| A read-only CLI (`gh`, a billing export, an ATS report) | `{ kind = "command", run = "...", notes = "..." }` |
| A connected MCP service (Trello, Calendar) | `{ kind = "mcp", server = "...", notes = "..." }` |
| Nothing yet | `{ kind = "none" }` — the skill says so and skips what needs it |

Each source must be able to supply the fields `docs/SOURCES.md` lists for its key.
That list — not the fixture's exact JSON shape — is the interface. Run
`python scripts/check-config.py` after each change; it catches missing paths,
unknown kinds, keys left out, write words in commands and MCP sources, and an `output_dir` git
would pick up. `mock-data/` stays as the test data for every skill.

## What Helm is not

- Not a dashboard. Output is decision-ready reports. The local UI is a way to find,
  check and share them: its live figures are the scripts' own facts, each linked to
  where it came from, and it ranks or scores nothing.
- Not an automation. It does not change boards, tickets, calendars, or configs.
- Not a system of record. `mock-data/` is test data; the real records stay in the
  real tools, and the config only points at them, read-only.
