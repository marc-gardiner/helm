# Plan: a local Helm UI

Status: Phase 1 and Phase 2 built 2026-11-30 (see "As built"), low findings settled the same day · Phase 2 command verified against Claude Code 2.1.332 (task 2.0) · Written 2026-11-30

## Intent

Helm's output today is Markdown reports in `output_dir`, a Figures table at the end
of each, and around 40 scripts that print figures as a table, `--json` or `--fact`.
Finding "what needs me this week", checking a number, or getting a version ready to
share means opening files and running commands by hand.

The UI is a **local web page over what already exists**: the reports, their
headers and Figures, the config and `docs/SOURCES.md`, the skills and the scripts.
It runs only on Marc's machine and is never hosted, because much of the data is
private tier (`docs/SOURCES.md`, "Tiers, dropped fields and renames").

- **Phase 1, read-only:** browse reports, their figures, sources and tiers; see live
  figures from the scripts' `--json`; run the existing checks. No new numbers: every
  figure the UI shows comes from a report's Figures row or a script's `facts`, so it
  traces to a fact id.
- **Phase 2, run skills:** a button runs a skill through headless Claude Code
  (`claude -p "/<skill> <args>"`) and shows the report it writes. Sources stay
  read-only, and a `--share` version still has to pass `share-check.py`.

The UI keeps the rule in `docs/ARCHITECTURE.md` ("What Helm is not": not a
dashboard, output is decision-ready reports). The reports stay the product; the UI
is a way to find, check and produce them. That line in `ARCHITECTURE.md` is
reworded when the UI ships, not before.

## Goals and non-goals

| Goals | Non-goals |
|---|---|
| One place to see what needs attention, from existing reports and scripts | Computing, ranking or scoring anything the scripts don't already compute |
| Every number shown with its fact id, source key and live check status | Editing a source, the config, a report or `docs/SOURCES.md` |
| Driven by the config, `docs/SOURCES.md` and the skill/script inventory, so new keys, scripts and modes show up with no UI change | Hand-written views per script or per key |
| A shareable version only through `share-check.py` | Sending, posting or uploading anything |
| Runs on Windows (Marc's machine) and POSIX, Python 3.11+ standard library | Hosting, multi-user, remote access, login |
| Phase 2: start a skill run, watch it, see the report and its checks | Running skills on a schedule; editing skills from the UI |

## Users and main jobs

One user: Marc, on his own machine.

| Job | When | Where in the UI | What answers it |
|---|---|---|---|
| What needs me this week? | daily | Home | "Decisions asked for" lines from report Summaries, dated items from the calendar script, stale reports, failing checks |
| Which decisions are due, and by when? | daily / weekly | Home → report | Summary blocks (`templates/_header.md`) and the dated items list |
| Is this number still right? | when quoting a figure | Report → Figures, Figure explorer | `claims-check.py` re-run, the script's `--fact` |
| Has this number moved since last time? | weekly | Fact history | `drift-check.py` logic across reports |
| What does Helm read, and is the config healthy? | after a config change | Sources | `check-config.py`, `docs/SOURCES.md` |
| Run a skill | weekly, ad hoc | Skills → Run (Phase 2) | `claude -p` |
| Get a version ready for the leads or my manager | weekly (leads note), monthly | Report → Share | `share-check.py --share leads\|manager` |

## Screens

```mermaid
flowchart LR
  Home["Home<br/>what needs attention"] --> Report["Report view<br/>header · body · Figures + live status · share"]
  Reports["Reports browser<br/>by skill, date, tier"] --> Report
  Report --> Fact["Fact history<br/>one fact id across reports"]
  Report --> Sources["Sources<br/>keys → kind, tier, check-config"]
  Skills["Skills catalogue<br/>modes, keys, tiers"] --> Run["Run (Phase 2)<br/>args · approve · progress"]
  Run --> Report
  Figures["Figure explorer<br/>script --json / --fact"] --> Fact
  Runs["Run history (Phase 2)"] --> Report
```

A top bar on every page shows the config in force (`example`, `local`, or the
`HELM_CONFIG` path), its `today`, and a red **real data** badge when
`check-config.py`'s `real_data_reasons()` is non-empty (`scripts/check-config.py`).

### Home: what needs attention

Lists, not scores. Each line links to the report or script it came from.

| Panel | Built from | Notes |
|---|---|---|
| Decisions asked for | The `Decisions asked for` bullet of each skill's latest report (`templates/_header.md` Summary) | Text as written; "none" lines hidden |
| Coming up (next 14 days) | `items` from `ops-dates.py --json` (fields `date`, `title`, `type`, `source`), when that script exists in the inventory | Sorted by date only. The horizon is a UI setting |
| Risks | Summary of the latest `risk-scan` report, plus pinned `risk-signals.py` facts | No re-ranking |
| Stale reports | Per skill: latest report's `As of` older than the config's `today` minus N days, or a `file`/`glob`/`docs` source it lists changed after the report was written | `command`/`mcp` sources: "can't tell" |
| Checks failing | Reports whose claims or drift status is not clean | From the cache; see "Checks and caching" |
| Config health | `check-config.py` error and warning counts | Links to Sources |
| Pinned figures | `ui/home.toml`: a list of `{script, args, facts}` | Ships with flow (`flow-stats.py`), OKR (`okr-scorecard.py`), risk (`risk-signals.py`). Unknown script or fact shows "unknown", never breaks the page |

Spend: `scripts/finops-spend.py` (task 0.2) is pinned on Home like the other figures.

### Reports browser and report view

- **Browser:** every `.md` under `output_dir` (any depth, as `drift-check.py` reads
  them), except the UI's own folder. A file counts as a **report** when its header
  has a `Config:` or `Tier:` line (`report_parts.parse_report`); other Markdown
  (notes, loop files) is listed under "Other files", collapsed. Columns: title, skill,
  as of, tier, config, claims, drift, modified. Filter by skill, tier, pillar.
- **Skill mapping:** longest skill-name prefix of the file name; else a template
  name (`templates/org-change.md` → the skill whose SKILL.md names it, e.g.
  `org-design`); else "unmatched". Driven by the skill and template folders, not a
  list in the code.
- **Report view:** header strip (title, config badge, as of, tier badge, source
  chips linking to Sources), then the body, then the Figures table with two extra
  columns: **live** (what the Check prints now) and **status** (`ok`, `wrong`,
  `refused`, `error`, `duplicate`, `unchecked`, the words `claims-check.py` uses).
  A drift line lists `CONTRADICTION` and `CHANGED` facts from `drift-check.py`'s
  `compare()`.
- **Private tier:** a red band across the top of the report and on its row in the
  browser. No share action is offered for it (share-check would refuse it anyway).
- **Built with another config:** when the header's `Config:` doesn't match the
  config in force (`report_parts.config_matches`), the report shows a grey badge and
  its Checks are not re-run, because they would resolve keys through the wrong config.
- **Share:** buttons "Check for leads" / "Check for manager" run
  `share-check.py <report> --share <audience>` and show every reason it prints.
  On a pass, "Copy Markdown" is enabled while the file's hash matches the version
  that passed. The UI never edits a report to make it pass.

### Sources

One row per key in `docs/SOURCES.md` (`check_config.load_source_keys()`), from the
config and `load_source_meta()`:

| Column | From |
|---|---|
| Key, group (`finops.*` …) | `docs/SOURCES.md` headings and Groups table |
| Kind, path / run / server | config `[sources]` |
| Tier, dropped fields, `fields` map | `load_source_meta()`, config |
| Files matched, newest file time | `check_config.resolve_files()` (file/glob/docs only) |
| Last read | newest report that lists the key in `Sources:` |
| Skills that read it | `skill_refs()` + `expand_ref()` over each SKILL.md |
| check-config findings | errors and warnings that name the key |

The `context` and `private` lists are shown too. Phase 1 shows metadata only, never a
source's content. Config keys that `docs/SOURCES.md` doesn't define appear as an E3
row, as `check-config.py` reports them.

### Skills catalogue

One card per `.claude/skills/*/SKILL.md`: `name`, `argument-hint` and `description`
from the front matter; pillar from the `## Pillar N` tables in `docs/FEATURES.md`;
keys from "Data it reads"; the **strictest tier it may read** (some modes read less,
e.g. `risk-scan --share leads`, so the card says "may read private"); its latest
reports; the scripts its SKILL.md names (`python scripts/<name>.py`). Modes come
from the top-level `|` alternatives in `argument-hint` (for example
`review | reconcile | draft <slug|DEC-id|NOI-id> | gate <initiative>`); the run form
is a free-text box pre-filled from a chosen mode, so any new mode or flag works.

### Figure explorer

- Lists scripts in `scripts/` that offer `--json` (found by reading each script's
  `--help`, cached by file time) with their description and flags.
- Runs one with `--json` and shows `facts` as a table (fact id, value) plus the rest
  of the JSON as a collapsible tree. `--fact <id>` for one value.
- Flags are passed as an argument list, never through a shell. Any flag that
  writes (`--write-baseline`, `--save`, a `>` redirect …) is refused with the same
  test `claims-check.py` uses (`check_config.command_file_write`).
- Each fact links to "reports that cite this fact" and to its history.
- Tier: shown when the script's JSON carries a sharing `tier` (today `ops-dates.py`,
  `security-findings.py` and `leads-note-inputs.py` do); otherwise
  "tier unknown, treated as private". Task 0.1 adds both before the build (decision 3).

### Fact history

One fact id across every report in `output_dir`: as of, value, report, and whether
`drift-check.py` would call the change a `CONTRADICTION` (same as-of, different
value) or `CHANGED`. Built by reading Figures tables, nothing computed.

Expect a burst of contradictions after `ROADMAP.md` item 1: fixed fixtures keep
`today = 2026-09-01`, so old and new example-config reports share an as-of date. The
fix is to archive the old reports, not to change the UI.

### Run history (Phase 2)

Every UI-started run: skill, arguments, config, start and end time, status, cost
when Claude Code reports one, reports written, their claims/drift/share results,
and the full event log.

## Architecture

```mermaid
flowchart TB
  subgraph Browser["Browser (127.0.0.1 only)"]
    UI["static HTML + JS modules + CSS<br/>no CDN, no build step"]
  end
  subgraph Server["python ui/server.py (stdlib ThreadingHTTPServer)"]
    API["JSON API + SSE"]
    INV["inventory<br/>config · SOURCES.md · skills · scripts"]
    REP["reports<br/>report_parts.parse_report + Markdown renderer"]
    CHK["checks worker<br/>claims · drift · share · check-config"]
    FIG["figures<br/>allowed script runner"]
    RUN["runs (Phase 2)<br/>claude -p supervisor"]
  end
  CFG[("helm.config.*.toml<br/>docs/SOURCES.md<br/>.claude/skills/")]
  SCR["scripts/*.py<br/>(subprocesses)"]
  OUT[("output_dir<br/>reports + .helm-ui/ state")]
  CC["claude -p<br/>(subprocess)"]
  UI <--> API
  API --> INV & REP & CHK & FIG & RUN
  INV --> CFG
  REP --> OUT
  CHK --> SCR
  FIG --> SCR
  RUN --> CC
  CC -- "writes reports" --> OUT
  RUN -- "run records (.json/.jsonl)" --> OUT
```

### Stack: standard library server, static front end

| Option | Verdict | Why |
|---|---|---|
| **stdlib `http.server.ThreadingHTTPServer` + static HTML/JS/CSS (ES modules, no framework, no CDN)** | **Recommended** | Matches the repo rule that every script is standard library only (`scripts/fact_tool.py`, `scripts/check-config.py` docstrings). No install step, no build chain, nothing to update. Can import the existing parsers directly. A handful of screens doesn't need a framework |
| Flask / FastAPI | No | A pip dependency for routing the stdlib already does |
| Streamlit / Dash | No | A large dependency and its own runtime; harder to lock to loopback and a token |
| React/Vite or Electron | No | A Node toolchain for a single-user local tool |

- **Server-rendered Markdown.** Reports use headings, tables, bullet and numbered
  lists, `- [ ]` checkboxes, bold, inline code, blockquotes, a few links, `<br/>` in
  table cells and one Mermaid block (surveyed across `tests/baseline/*.md`). A small
  stdlib renderer for that subset escapes all HTML except `<br/>`, because report
  text comes from source data (ticket titles, transcript lines). Mermaid blocks are
  rendered in Phase 1 by a pinned `mermaid.min.js` kept in `ui/static/` (no CDN, no
  network); a block that fails to render shows as code (decision 1).
- **Live updates:** Server-Sent Events from the same server (Phase 2 progress, check
  results). No WebSocket.
- **Layout:**

  ```
  ui/server.py            entry: python ui/server.py [--config PATH] [--port N] [--no-browser] [--smoke]
  ui/helm_ui/             inventory.py, reports.py, markdown.py, checks.py, figures.py, security.py, runs.py
  ui/static/              index.html, app.js, lib.js, style.css, views/<screen>.js, vendor/mermaid.min.js
  ui/home.toml            default pinned figures (committed; no data in it)
  <output_dir>/.helm-ui/  cache, run records, share passes (never .md: drift-check reads every .md)
  ```

  Not in `scripts/`: that folder is for figure and check scripts, and
  `claims-check.py` treats anything there as a possible Check.

### Reuse, not rewrite

| Need | Reuse |
|---|---|
| Pick the config | `check_config.choose_config()`; `load_source.load_config()` |
| Keys, tiers, dropped fields | `check_config.load_source_keys()`, `load_source_meta()`, `strictest_tier()` |
| Skill keys | `check_config.data_section()`, `skill_refs()`, `expand_ref()`, `skill_files()` |
| Source files, real-data test | `check_config.resolve_files()`, `real_data_reasons()`, `resolve_path()` |
| Config health | `check_config.Checker` — add a `--json` flag that prints `{code, key, message}` per finding (today findings are only strings like `ERROR [E2] source '…'`) |
| Report header and Figures | `report_parts.read_report()` / `parse_report()`, `config_matches()`, `figure_keys()` |
| Re-check figures | `claims-check.run_checks()` (returns per-row status) |
| Drift | `drift-check.compare()` |
| Share | run `share-check.py` as a subprocess and show its output (it runs the `checks.leak` command source, so keep it out of process) |
| Allowed commands | `claims-check.check_command()`, `check_config.command_file_write()`, `load_source.command_argv()` (uses `sys.executable`, handles Windows quoting) |
| Script output | the `fact_tool.run()` contract: `--json` gives `{…, "facts": {…}}`, `--fact` one bare value |

Hyphenated script names are imported the way the scripts import each other
(`importlib.util.spec_from_file_location`, as in `scripts/script_kit.load_script`).

### Discovery: nothing is hard-coded to today's keys

| What changes (roadmap items 1–8) | How it reaches the UI | UI code change |
|---|---|---|
| A new key (pull requests, flaky tests) | New section in `docs/SOURCES.md` + config line → Sources row, tier, skills that read it | None |
| Freeze window moves into `calendar.business-events` | Appears as an `ops-dates.py --json` item; `release-readiness --freeze` stays a free-text argument | None |
| New mode (`support-triage` customer impact, `growth-plan` evidence pack, `vendor-renewals portfolio`, `leads-note` all-hands) | New `argument-hint` alternative → mode chip | None |
| New figure script | Its `--help` shows `--json` → Figure explorer | None |
| Fixture values change | New reports carry new values; Fact history shows the drift | None |
| A new report file name | Prefix/template mapping; else "unmatched" | None |

Tests check this by comparing the UI's lists with `load_source_keys()` and
`skill_files()`, never with fixed counts.

### Checks and caching

| Thing | Cache key | Refreshed |
|---|---|---|
| Report index and parse | path + mtime + size | Poll `output_dir` every few seconds (works the same on Windows; no file-watch library) |
| Inventory (keys, skills, scripts' `--help`) | file mtimes of config, `SOURCES.md`, each SKILL.md and script | On change |
| Claims status per report | report hash + config path + config mtime | See below |
| Drift status | all reports' mtimes | On any report change (cheap: no subprocess) |
| Script `--json` | script + args + config mtime | TTL (default 5 min) or the Refresh button |
| `check-config` | config + `SOURCES.md` + skills mtimes | On change |

Claims re-checks run one subprocess per Figures row (a large report has ~70; each
script run takes about 0.2–0.5 s on the mock data), so they run in one background
worker, a few at a time, and the page shows "checking…" until done.

**Real-data rule:** a Check or a script can read a `command` source, which may call
a real system (read-only). So when `real_data_reasons()` is non-empty, nothing runs on
page load: claims re-checks, live figures and Home panels show the last cached value
with its time and a "Re-check now" button. With test data everything runs
automatically. (Decision 2.)

### Windows

- `ThreadingHTTPServer(("127.0.0.1", port))`; port 0 picks a free one. Ctrl+C stops it.
- Paths compared with `Path.resolve()` + `os.path.normcase`, as `report_parts.config_matches` does.
- Every subprocess: argument list, `sys.executable` for Python, `cwd` = repo root,
  `HELM_CONFIG` = the config in force, `PYTHONIOENCODING=utf-8` (as `claims-check.py` does).
- `webbrowser.open()` opens the URL; `--no-browser` prints it instead.
- Cancel kills the process tree: `taskkill /T /F /PID <pid>` on Windows, a process group on POSIX.
- `shutil.which("claude")` gives `C:\Users\marca\.local\bin\claude.EXE`, a real
  executable: it runs directly, no `cmd /c` (checked 2026-11-30, task 2.0).

## Security and privacy

| Rule | How |
|---|---|
| Loopback only | Bind `127.0.0.1`, never `0.0.0.0`; no option to change it |
| Per-session token | `secrets.token_urlsafe(32)` at start. The opened URL carries it; the page (static, no data) keeps it in `localStorage`, which is scoped to this origin and so to this port, removes it from the address bar, and sends it as an `X-Helm-Token` header on every `/api` request, live run events included (a fetch stream, not `EventSource`). No cookie: cookies on `127.0.0.1` are sent to every port, so any other local server would receive it. Every `/api` request without the right header gets 403; static files need no token. A missing or wrong token shows "Open the link `python ui/server.py` printed" |
| No DNS rebinding or cross-site requests | Reject any `Host` other than `127.0.0.1:<port>` / `localhost:<port>`; reject any request whose `Sec-Fetch-Site` is present and not `same-origin`/`none`, and any foreign `Origin`; every POST needs a matching `Origin`; OPTIONS gets 403. No CORS headers. `http.server`'s own error pages carry the same headers. A refused request's body is read and dropped before the answer (Windows resets a connection closed with unread data) |
| No external calls | Static files only from `ui/static/`; CSP `default-src 'self'; frame-ancestors 'none'`. A test fails if a static file contains `http://` or `https://`. The server opens no outbound connection itself |
| Only allowed commands | Scripts in `scripts/` with an argument list, no shell, write flags refused (`check_command`, `command_file_write`). Phase 2: `claude` only, with a fixed argument shape |
| Only allowed files | Report paths must resolve inside `output_dir`; no endpoint serves arbitrary files; no source content in Phase 1 |
| Read-only | The UI writes only `<output_dir>/.helm-ui/`. Never sources, the config, reports, `docs/`, skills, or git |
| Private tier marked | Red band on private reports, sources and skill cards; unknown script tier treated as private |
| Sharing | Only through `share-check.py` for the chosen audience; the pass is tied to the file hash and the config's path and mtime |
| `private` paths | Never put in a prompt, a URL, or a log line. A Phase 2 prompt is only `/<skill> <args>` |
| Config resolution | The same rule as `CLAUDE.md` ("Resolution rule", steps 1–7): `--config`, else `HELM_CONFIG`, else `helm.config.local.toml`, else the example. The file is fixed for the server's life (restart to switch); passed to every subprocess as `HELM_CONFIG`. Its contents are re-read when it changes (mtime + size): real data, `today` and the checks follow the edit from the next request, and a check queued on page load is dropped if the config has turned to real data. A changed `output_dir` is followed too: the next plan watches and allows the new folder |
| Run records hold private data | Stored under `output_dir` (git-ignored, or outside the repo for a real config: E6/E9 in `check-config.py`) |

Phase 2 note: a skill run sends what it reads to the model through Claude Code,
exactly as when Marc runs the skill in a terminal session. The UI adds no other path
out.

## Phase 2: running a skill

```mermaid
sequenceDiagram
  actor Marc
  participant UI as Browser
  participant S as ui/server.py
  participant C as claude -p
  participant O as output_dir
  Marc->>UI: Run flow-audit all
  UI->>S: POST /api/runs/plan {skill, args}
  S->>S: check-config (errors or W1 → refuse)<br/>tiers of the skill's keys, budget, model
  S-->>UI: approval card
  Marc->>UI: Approve
  UI->>S: POST /api/runs {plan id}
  S->>O: snapshot (path → mtime, size)
  S->>C: spawn, HELM_CONFIG set, cwd = repo
  loop stream-json events
    C-->>S: event
    S->>O: append .helm-ui/runs/<id>.jsonl
    S-->>UI: SSE progress (tool calls, text)
  end
  C->>O: writes report(s)
  C-->>S: exit + result
  S->>O: diff snapshot → new or changed .md
  S->>S: claims-check + drift-check on each; share-check if --share
  S-->>UI: done: reports + check results
```

### The command

Built by the server from the skill, the arguments and the config. Every flag below was
checked against the installed Claude Code (2.1.332, Windows 11) on 2026-11-30 by real
`claude -p` runs in a scratch project (task 2.0; ~$0.03 on Haiku). `shutil.which("claude")`
gives `claude.EXE`, a real executable, so it runs directly (no `cmd /c`).

```
claude -p "/<skill> <args>"
  --output-format stream-json --verbose        # stream-json in print mode refuses to start without --verbose
  --permission-mode dontAsk                    # deny anything not allowed below (see "Verified")
  --permission-prompts none                    # nothing can wait on a prompt
  --setting-sources project                    # the user's own allow rules don't widen a run
  --strict-mcp-config                          # no MCP servers (decision 5)
  --allowedTools <list below>
  --disallowedTools WebFetch WebSearch PowerShell "Edit(<output_dir rule>/.helm-ui/**)"   # the UI's own state (added after testing)
  --append-system-prompt <fixed run rules>     # which tools work; no data, no paths (added after the first real run)
  --max-budget-usd <cap>
  --session-id <uuid>                          # so a run can be resumed by hand: claude --resume <uuid>
  [--add-dir <output_dir>]                     # when output_dir is outside the repo (a real config must be: E9)
  --model opus                                 # pinned (decision 7); the approval card names it and allows a per-run override
```

stdin is closed (`DEVNULL`): with no stdin, print mode waits 3 s and warns.

Not used: `--bare` (it skips `CLAUDE.md` auto-discovery, and Helm needs `CLAUDE.md`),
`--disable-slash-commands`.

**Allowed tools**, built from the config, not hard-coded:

| Tool | Why |
|---|---|
| `Read`, `Glob`, `Grep` | Skills read sources and templates. In `dontAsk` mode each must be listed (an unlisted `Glob` was denied) |
| `Bash(python scripts/<name>.py *)`, one per script in `scripts/` | Figure scripts and the checks. Built from the folder, sorted; a file name with any character outside `A-Za-z0-9_-` gets no rule. Not the wildcard `Bash(python scripts/*)`: a real run showed it lets `python scripts/../x.py` through (see "Verified"). The per-script rule matches `python scripts/x.py` with or without arguments and denied every escape tried |
| `Bash(<run>)` for each `command` source the skill reads | Only when `check-config.py` shows no W1 for it; the loader refuses write words anyway (`load_source.run_command`) |
| `Edit(/<output_dir>/**)` when `output_dir` is inside the repo; `Edit(//c/<path>/**)` when outside | The report. An `Edit(...)` rule covers the `Write` tool. Verified: `Write(out/**)` and `Write(./out/**)` match nothing; `Edit(/out/**)` allows `out/` and denies the project root; for an absolute folder `Edit(//c/Users/…/**)` and `Edit(C:/Users/…/**)` work, `Edit(//C:/Users/…/**)` does not |
| `Skill` | Not listed: the skill launched without it |
| MCP read tools for `mcp` sources | Not in v1 (decision 5): such a skill is refused |

**Verified at build time (task 2.0, Claude Code 2.1.332):**

| Question | Answer |
|---|---|
| Does `claude -p "/flow-audit all"` invoke the project skill? | Yes. The first tool call is `Skill {"skill": …, "args": …}`; the init event's `slash_commands` lists project skills |
| stream-json event shapes | One JSON object per line: `system`/`init` (session_id, model, permissionMode, tools); `assistant` (content: `thinking`, `text`, `tool_use {name, input}`); `user` (content: `tool_result {content, is_error}`); `rate_limit_event`; last, `result` |
| Does the result carry a cost? | Yes: `result.total_cost_usd` (and per model in `modelUsage`) |
| Limiting `Write`/`Edit` to one folder | `Edit(<path rule>/**)`, as in the table above |
| Which `--permission-mode` | `dontAsk`. Without it the user's default mode (`auto` on Marc's machine) approved a write outside the folder and an unlisted Bash command. User-level allow rules still apply in `dontAsk`, hence `--setting-sources project` |
| Exit codes | Success: 0, `subtype: success`. Denied tool: 0, `subtype: success`, `permission_denials` lists each (`tool_name`, `tool_input`), the tool_result says "denied because Claude Code is running in don't ask mode". Budget reached: 1, `subtype: error_max_budget_usd`, `terminal_reason: budget_exhausted`; the cap is checked between turns, so a run can overshoot it (cap $0.0001, spent $0.0019). Not signed in: 1, `is_error: true`, `terminal_reason: api_error`, `result: "Not logged in · Please run /login"` |
| Signed in? (before a run) | `claude auth status` prints JSON with `loggedIn`; exit 1 when signed out. No model call |
| Can `Bash(python scripts/*)` reach a script outside `scripts/`? (2026-11-30, `ROADMAP.md` item 2) | **Yes, through one form.** Three Haiku runs in a scratch project outside the repo with `build_command`'s flags (only `--model haiku --max-budget-usd 0.10` changed), $0.011 in all. Outcomes were read from marker files the scripts wrote, not from what the model said. With `Bash(python scripts/*)`, `python scripts/../x.py` **ran**; denied were `scripts\..\x.py`, `./scripts/../x.py`, an absolute path (both slash styles), `;`, `&&`, a pipe, `$(…)` and `python -c`. With `Bash(python scripts/ok.py *)`, the rule `script_rules()` now builds, all of those were denied, including `scripts/../x.py` and `scripts/ok.py/../../x.py`; `python scripts/ok.py`, with or without arguments, ran |

### Run lifecycle

| Step | Rule |
|---|---|
| Before | Refuse when `check-config.py` has errors, or a W1 warning on any source the skill reads. Show an approval card: skill, args, config, the strictest tier it may read, budget cap, model, "this calls the model through Claude Code" |
| One at a time | One run at a time in v1; the Run button is disabled while one is going |
| Progress | stream-json events appended to `<output_dir>/.helm-ui/runs/<id>.jsonl` and pushed over SSE: tool calls (script runs, files read), denials, text |
| Timeout | Default 20 minutes (a UI setting), then kill the process tree, status `timed out` |
| Cancel | Button → kill the process tree, status `cancelled`. Partial files stay; they are listed, not deleted |
| Where output lands | Wherever the skill writes it: `output_dir`. The server finds it by diffing an `output_dir` snapshot taken before the run (path → mtime, size), so it doesn't depend on the event format |
| After | Run `claims-check.py` and `drift-check.py` on each new or changed report (the skill should have, but the UI checks independently); `share-check.py --share <audience>` when the args had `--share` |
| Record | `<output_dir>/.helm-ui/runs/<id>.json`: skill, args, config path, session id, pid, start/end, status, exit code, cost if reported, files written, check results. Written atomically (`os.replace`) |
| Server restart | A record with status `running` whose pid is gone becomes `interrupted` |

### Failure modes

| Failure | What the UI shows |
|---|---|
| `claude` not on PATH, or not signed in | Run button disabled with the reason; Phase 1 works |
| check-config errors, or W1 on a source the skill reads | Refused before starting, with the findings |
| A tool was denied | The denial in the progress log; status `finished with denials` |
| Budget cap hit | Status `budget reached`; partial files listed |
| Timeout / cancelled | As above; partial files listed, never deleted |
| No new report written | Status `no report`; the last text from the run shown |
| Report fails claims-check or drift-check | Status `report has check failures`, rows highlighted |
| `--share` version fails share-check | Status `not shareable`, every reason listed; no Copy button |
| Two reports written | Both listed (e.g. `ops-calendar` also writes `shout-outs-<date>.md`) |
| `output_dir` not writable | Refused before starting |

## Testing

No network, no model. Tests live in `tests/ui/` and `tests/run-tests.py` runs them,
like `tests/features/`.

| Test | What it proves |
|---|---|
| Inventory | Every key from `load_source_keys()`, every skill from `skill_files()` and every `--json` script appears, with tiers equal to `load_source_meta()`; a temp `SOURCES.md` copy with an extra key (via the same `--sources`-style override) shows the key with no code change |
| Reports | Every `tests/baseline/*.md` parses the same as `report_parts.parse_report` and renders; a header-less baseline (`flow-audit.md`) shows "no header"; a `<script>` in a cell comes out escaped |
| Checks | For each baseline report, the UI's claims status matches `claims-check.py`'s exit code under the example config; drift matches `drift-check.py`; share result matches `share-check.py` for both audiences |
| Figures | An allowed script runs; `--write-baseline`, `--save`, a `>` redirect, a path outside `scripts/` are refused |
| Security | No `X-Helm-Token` header → 403 (a cookie is ignored); `Sec-Fetch-Site` cross-site → 403; wrong `Host` → 403; POST with a foreign `Origin` → 403; `../` in a report id → 404; server binds 127.0.0.1 only; static files contain no `http(s)://` |
| No network | Tests replace `socket.create_connection` with one that raises, and still pass |
| Phase 2 runner | A fake `claude` (a Python script set by `HELM_UI_CLAUDE`) prints canned stream-json and writes a report to a temp `output_dir`: success, denial, timeout, cancel, no report, check failure, server restart → `interrupted` |
| Browser journeys (`tests/e2e/`) | The real server process and a headless Chrome or Edge, driven over the DevTools protocol (stdlib): token link → Home, every nav screen, a report's figures re-checked, a share-check enabling Copy, a figure run → fact history, a Mermaid diagram, no token → 403 and a page on another local port can't use Helm, no screen wider than the window at 390/1024/1400 px, Home's checks panel queues and redraws, stale rows greyed, real data runs nothing on load, a fake-claude run from the Skills screen to its result, signed out → no run. Any JavaScript error or failed request fails the journey; skipped, and named so, with no browser |
| Smoke | `python ui/server.py --smoke` starts on port 0 with the example config and a temp `output_dir` of baseline copies, calls every GET endpoint, exits 0 |

Manual check per phase: open each screen on Windows, run one cheap skill (Phase 2).

## Delivery plan

Each task fits one session and ends green on `python tests/run-tests.py`.

### Before Phase 1

| # | Task | Done when |
|---|---|---|
| 0.1 | Every figure script's `--json` states `tier` and `sources_read` (decision 3) | A test fails any figure script whose `--json` lacks either field |
| 0.2 | A finops spend script: monthly actual vs budget, variance, by squad and service, run-rate, waste and commitments, with `--json` and fact ids; `finops-review` uses it and its sample gets a Figures table (decision 4) | The sample passes claims-check and drift-check; the script has a feature test |

### Phase 1: read-only

| # | Task | Done when |
|---|---|---|
| 1.1 | Server skeleton: `ui/server.py`, loopback bind, token cookie, Host/Origin checks, CSP, static files, config badge | Security tests pass; `python ui/server.py` opens a page showing the config in force |
| 1.2 | Inventory: config, keys, tiers, skills (front matter, keys, pillar from `docs/FEATURES.md`), scripts (`--help` scan); add `--json` to `check-config.py` | Inventory tests pass; Sources and Skills screens list everything |
| 1.3 | Reports: index, report/other split, skill mapping, Markdown renderer with pinned Mermaid rendering, report view | Every baseline renders, diagrams included; escaping test passes |
| 1.4 | Trust status: claims worker and cache, drift, share buttons, the real-data rule | Check tests match the three CLIs on every baseline |
| 1.5 | Figure explorer and fact history | Figures tests pass; a fact links to the reports that cite it |
| 1.6 | Home: panels and `ui/home.toml` | Smoke test passes; every Home line links to its report or script |
| 1.7 | Docs: README "Use it", `docs/ARCHITECTURE.md` (a UI layer; reword "Not a dashboard"), `docs/FEATURES.md`, CHANGELOG/ROADMAP | Docs name the command and the safety rules |

### Phase 2: run skills

| # | Task | Done when |
|---|---|---|
| 2.0 | Verify the "to verify" list against the installed Claude Code; update this spec | Each item answered, with the version |
| 2.1 | Runner: command builder from config, snapshot/diff, record, fake-claude tests | Runner tests pass |
| 2.2 | Progress over SSE, timeout, cancel (process tree on Windows), budget, interrupted runs | Fake-claude timeout/cancel tests pass on Windows |
| 2.3 | Run form and approval card in the Skills catalogue; `--share` runs followed by share-check | A fake run shows end to end |
| 2.4 | Run history screen | Every record shows with its reports and checks |
| 2.5 | One real run with the example config (a cheap skill, e.g. `ops-calendar`), cost recorded | Report appears, checks green, cost shown; docs updated |

## As built: Phase 1 (2026-11-30)

What came out differently from the spec above once it was built:

| # | Spec said | Built |
|---|---|---|
| 1 | `mermaid.min.js` in `ui/static/` | `ui/static/vendor/mermaid.min.js`, mermaid 11.12.0 from cdnjs, sha256 in `vendor/README.md` and checked by a test. The file holds URL strings (XML namespaces), so the "no `http(s)://` in static files" test skips `vendor/` |
| 2 | CSP `default-src 'self'; frame-ancestors 'none'` | Also `style-src 'self' 'unsafe-inline'`: Mermaid writes `<style>` into each SVG. Scripts stay `'self'` only (the build has no `eval`) |
| 3 | Figure explorer refuses write flags | Also refuses `--config` and any file argument outside the repo and `output_dir` (a script such as `goal-check` prints from the file it reads) |
| 4 | Refused or failed script runs | Come back as HTTP 200 with `refused` / `error` set, so the importable `run()` and the endpoint have one shape and Home can show "unknown" |
| 5 | Script cache: script + args + config mtime, TTL a setting | Also the script's mtime and the kind of run (`--json` / `--fact`); TTL fixed at 5 minutes |
| 6 | Fact history uses `drift-check.compare()` | Applies the same rules in one pass over all reports (calling `compare()` per report re-reads the folder each time); a test checks every entry against `compare()` and the CLI |
| 7 | One checks worker, a few at a time | One worker with 3 threads; a report you open jumps the queue. With real data, a report whose rows have no runnable Check is resolved on GET (nothing runs) |
| 8 | `--smoke` re-checks baselines | The smoke and test servers run a temp copy of the example config, so baselines saying `Config: example` count as another config and are never re-checked (correct per the spec); the check tests rewrite the header to get real runs |
| 9 | Inventory test points at another `SOURCES.md` via a flag | `HELM_UI_SOURCES` / `HELM_UI_SKILLS` (or `ctx.sources_doc`), no server flag. Findings also carry the skill they name |
| 10 | Modes from top-level `\|` in `argument-hint` | When there is no `\|`, the whole hint is one mode |
| 11 | Suite stays at 22 steps | `tests/run-tests.py` has 24 steps: `tests/ui/` (it includes `--smoke`) and `tests/e2e/` (browser journeys) |
| 12 | Manual check per phase: open each screen | Browser journeys in `tests/e2e/`, run by the suite. The first pass found three bugs the API tests missed: Home's failing-checks panel always looked empty, a slow screen could draw over a newer one, and a favicon 404 on every load |

## As built: Phase 2 (2026-11-30)

| # | Spec said | Built |
|---|---|---|
| 1 | The command as verified in task 2.0 | Plus `--disallowedTools PowerShell` and `--append-system-prompt` with fixed rules (which tools work, one `python scripts/...` command per Bash call, write with the Write tool). The first real run (`ops-calendar`, $0.21) reached for PowerShell and for `cd …; python … \| head`, was denied both, and wrote nothing. With the rules the second run wrote both reports |
| 2 | Refuse on check-config errors or a W1 on a key the skill reads | Reads `check-config.py --json` (task 1.2) and matches W1 findings by `key`, not by searching the text |
| 3 | Run button in the Skills catalogue | A "Run…" link on every skill card and a "Run this skill…" button on the one-skill view, which says up front when the skill reads an MCP source (it will be refused) |
| 4 | Not signed in: Run button disabled with the reason | As specified: the form shows the reason and the plan button is disabled, so no plan is made. The plan endpoint still refuses on its own if called |
| 5 | Task 2.5: one real run | `ops-calendar` with the example config on Opus: 2 minutes, **$0.79** against the $3 cap, status `done`, wrote `ops-calendar-2026-09-01.md` and `shout-outs-2026-09-01.md`, both green on claims-check and drift-check, no denials |
| 6 | Manual check per phase | Browser journeys in `tests/e2e/` instead, run by `tests/run-tests.py`; the run journey caught a slow screen drawing over the run form (fixed in Phase 1; see its row 12) |

## After testing (2026-11-30)

Four testing agents (security, numbers, runs, usability) found 71 problems; the 6 high and 24 medium ones were fixed before merge. What changed in the design:

| Area | Before | Now |
|---|---|---|
| Sign-in | Token swapped for a cookie | Token in `localStorage` and an `X-Helm-Token` header; `Sec-Fetch-Site` and `Origin` checked on GET too (see "Security and privacy") |
| Config edits | Read once at start | Re-read when the file changes; real data, `today`, checks and runs follow it |
| Run processes | `taskkill /T` on the pid | A Windows Job Object with kill-on-close (a process group elsewhere), `taskkill /T` as fallback; a run stops when the server stops, so a restart shows `interrupted`. A pid is trusted only with its creation time |
| Run command | As in "The command" | Adds `--disallowedTools "Edit(<output_dir rule>/.helm-ui/**)"` (checked with one haiku run, $0.0029: the deny wins). After a run, `.helm-ui/` is diffed against the UI's own writes; changed `share/` and `cache/` files are deleted and the run is flagged |
| Run record | — | Adds `pid_created`, `config_sha256`, `config_changed`, `warnings`, `state_changed`. The plan hashes the config; start refuses if it changed. Arguments with `<…>` / `[…]` placeholder syntax are refused |
| Report Checks | `claims_check.run_checks` as is | Each Check first passes the explorer's `outside_file` test and a text refusal of network and drive-relative paths; a refused Check never runs |
| Drift | `compare()` per report (quadratic) | One pass over every `.md`, keyed on every file's path, mtime and size, shared by Home and Reports: 322 reports in about 5 s cold, 0.1 s cached |
| Report rows | Matched by line number | Matched by fact id and value; results from an older version greyed as stale |
| Home "Checks failing" | Cached results as current | Queues missing checks (test data), says "Checking N reports…", lists stale and unchecked reports, polls `/api/checks-summary` until idle |
| Figure explorer | Ran every script on open | Scripts whose usage needs an argument don't run bare; `--fact` in the args box is refused (use the fact filter) |
| Layout | Desktop only | Fits 390 px: tables scroll in their own box, the config badge truncates, the top bar isn't sticky on narrow screens; dark mode uses dark text on light fills (every text-on-fill pair at least 4.5:1, tested) |

The 41 low findings were settled the same day (32 fixed, 8 already fixed, 1 left; see "After the low findings"). The open question, whether `Bash(python scripts/*)` lets a run reach `python scripts/../x.py`, was settled the same day by three real Haiku runs: it did, so the command now lists one rule per script ("The command", "Verified at build time").

## After the low findings (2026-11-30)

Each of the 41 low rows was reproduced on `main` first (triage in `.untracked/ui-test/lows-triage.md`, not committed). What changed in the design:

| Area | Before | Now |
|---|---|---|
| Report folder | Every `.md` under `output_dir`, links followed | A file whose real path is outside `output_dir` (through a junction or symlink) is skipped by the list, drift and `drift-check.py` |
| Markdown | Backtracking emphasis, recursive quotes | Emphasis in linear time; quote depth capped at 32; `/\` and `\/` hosts refused |
| API input | Python types trusted | Text fields must be strings, budgets finite numbers in $0.01–$50, `from` a whole number; otherwise 400 |
| Run result | Changed reports only; claims checked whatever the config | Lists deleted reports; a report naming another config is "not re-checked"; an unclear `--share` request is a warning |
| Router | Unknown route → Home; 404 → bare error | "No such screen"; a view may export `navUnder` (the nav item it sits under) and `notFound` (`{noun, where, back}`) for a named not-found screen |
| Report checks | Polled only while a check ran | Also every 4 s while a share pass allows Copy, redrawn only when the answer changes |
| Mermaid | HTML labels | SVG text labels (`htmlLabels: false`): no HTML from a label reaches the page |
| Fact page | Report history only | Adds the value cached by the Figure explorer for each script that gives the fact (cache only; nothing runs) |

Not changed: an unwritable `output_dir` isn't refused at plan time (proving it means writing outside `.helm-ui/`), and spend figures carry no currency (the facts have no unit).

## Decisions (Marc, 2026-11-30)

| # | Question | Decision |
|---|---|---|
| 1 | Mermaid in reports | Render them in Phase 1 with a pinned `mermaid.min.js` in `ui/static/`; fall back to code if a block fails |
| 2 | Re-checks with real data | Automatic on page load for test data; click-only when the config reads real data. Each figure shows when it was last checked |
| 3 | Tier for live script output | Add `tier` and `sources_read` to every figure script's `--json` before the UI build (task 0.1); until a script has them, treat its output as private |
| 4 | Spend panel | Add a finops spend script before the UI build (task 0.2); `finops-review` uses it |
| 5 | MCP sources in Phase 2 runs | v1 refuses a skill whose keys resolve to `mcp` ("run it in a terminal session"); a per-server read-only tool list comes later |
| 6 | Budget cap per run | $3 (`--max-budget-usd`), shown on the approval card; record each run's cost and set per-skill caps after about ten runs |
| 7 | Model for runs | Pin Opus, named on the approval card, with a per-run override |
| 8 | Keep run sessions | Yes (`--session-id`); a failed run offers "resume in terminal" (`claude --resume <id>`) |
| 9 | Where UI settings live | Committed defaults in `ui/home.toml`; Marc's own in `<output_dir>/.helm-ui/settings.json`. The config format is unchanged |
