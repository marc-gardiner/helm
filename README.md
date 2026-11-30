# Helm

An operating companion for running a software engineering department. Helm is a
Claude Code project: open a session in this directory and Claude acts as **Helm**,
an operational partner to the Director of Engineering, working across delivery,
people, governance, and finance.

Skills read **named sources** (`knowledge.ownership`, `finops.cloud-spend`), and a
config file says where each one lives. Out of the box, `helm.config.example.toml`
points every source at a **mock department** (`mock-data/`): invented but
interconnected test data, with one root-cause story running through the metrics,
the initiative, the OKRs, the support backlog, and the cloud bill.

To run it on your own department, copy the example to `helm.config.local.toml`
(git-ignored) and point each source at a real file, a folder of docs, a read-only
CLI, or an MCP service — or `none` until it exists. See `docs/SOURCES.md` and
`docs/ARCHITECTURE.md`. Check a config with `python scripts/check-config.py`.

## Use it

Start a session here and ask, or invoke a skill directly. A few of the 30:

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
| "Who owns what, and where do the sources disagree?" | `world-model` |
| "Digest this meeting" | `meeting-digest` |
| "Draft this week's note to the leads" | `leads-note` |
| "Are we ready for the release?" | `release-readiness` |

Full list with triggers, inputs, and outputs: **`docs/FEATURES.md`**.
Reports are written to the config's `output_dir` (`.untracked/` by default).

### The local UI

```
python ui/server.py            # opens the browser; Ctrl+C stops it
python ui/server.py --no-browser --port 8765
python ui/server.py --smoke    # start, call every endpoint, exit
```

A web page over what already exists: what needs you this week (Home), every report
with its tier and live claims/drift status, the sources and their tiers, the skills,
the figure scripts' live output, and one fact's history across reports. It reads the
same config as the skills (`--config`, else `HELM_CONFIG`, else the local config,
else the example). Switching to another config file needs a restart; edits to the file are
picked up on the next request.

Safety rules: it binds `127.0.0.1` only and is never hosted; the browser opens a
link carrying a token made at start-up (it lasts until the server stops), the page keeps the token for that port only and sends it with every request (no cookie, so other local programs never see it); it makes no
outbound connection (Mermaid is vendored in `ui/static/vendor/`); it computes no
numbers (every figure is a script's fact or a report's Figures row); it writes only
under `<output_dir>/.helm-ui/` and never a `.md`; with a config that reads real data
nothing runs on page load (re-checks run on click); and a copy for the leads or your
manager is offered only after `share-check.py` passes. Spec: `plans/helm-ui.md`.

**Running a skill from the UI** (Skills → a card → Run): the UI checks the config and
the skill's sources, shows an approval card (the strictest tier it may read, the
model, Opus by default, and the budget cap, $3 by default), then runs `claude -p
"/<skill> <args>"` in the background with a fixed allow list: read tools, each script in
`scripts/` by name (`python scripts/<name>.py`, so nothing outside `scripts/` can run), and
writes inside `output_dir` only. Progress streams to the page; the
reports it writes are found by diffing `output_dir` and checked with claims-check,
drift-check and (for `--share`) share-check. One run at a time; skills that read an
MCP source are refused (run those in a terminal session). Every run keeps its Claude
Code session, so `claude --resume <id>` picks it up by hand. Records live in
`<output_dir>/.helm-ui/runs/`.

## Layout

```
CLAUDE.md              Helm persona + pillars + the source resolution rule (always on)
helm.config.example.toml  every source -> mock-data/ (the default and the test config)
helm.config.local.toml    your real sources (git-ignored; you create it)
docs/FEATURES.md       the feature inventory — all 30 skills
docs/SOURCES.md        every source key and the fields skills rely on
docs/ARCHITECTURE.md   how it's built; how to add a skill; going from mock to real
mock-data/             the fictional test department — see mock-data/README.md
templates/             report skeletons the skills fill in
scripts/               check-config.py, check-fixtures.py, load-source.py (the loader),
                       claims/drift/share/leak checks, and one script per skill that computes numbers
tests/                 baseline reports, test configs, run-tests.py (24 steps), bughunt/, features/,
                       ui/ (the UI's API tests), e2e/ (browser journeys)
ui/                    the local UI: server.py, helm_ui/ (the JSON API), static/ (the screens), home.toml
.claude/skills/        30 skills
.untracked/            generated reports (git-ignored)
ROADMAP.md             what's next
CHANGELOG.md           what's been done
```

## Status

30 skills across the four pillars, reading named sources through a config.
Every report carries a sharing tier, its figures are checked by script, and a share
step keeps private sources and names out of anything meant for the leads or the VP.
The example config runs everything on the mock department. Pointing a source at a
real system (Trello/Jira, cloud billing, Google Calendar, vuln scanner, support
tool, HRIS) is one local config entry per source. See `ROADMAP.md`.
