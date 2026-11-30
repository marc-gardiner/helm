# Plan: the Helm features Marc's work TODO list needs

Status: built on mock data 2026-11-29 (see `CHANGELOG.md` [Unreleased]; what's left is in `ROADMAP.md`) · Written 2026-11-29 · Builds on: `plans/config-sources.md`

## Intent

Marc's company workspace (local only, not in this repo) runs his department job by hand:
a TODO list (`TODO.md`, 86 open items) and a backlog (`BACKLOG.md`, 48 open items),
plus a stack of hand-run analyses. Helm has 22 skills that do much of this work, but only
on mock data.

This plan lists **every feature Helm needs so that the work on those 134 items is
covered**: which existing skills need extending, which new skills are needed, and
which items are not Helm's job. Each feature has a "done when" check and a phase.
"Formats" defines the data each new source holds and the layout of each new report,
based on formats the company workspace already uses.

Snapshot: both files as of 2026-11-29. Items were listed with a script (every open
top-level `- [ ] **Do:` line) and each was mapped to exactly one feature.

| Result | Items |
|---|---|
| Needs a Helm feature | **82** |
| ↳ foundation (config, privacy, report trust) | 5 |
| ↳ extension to an existing skill | 48 |
| ↳ new skill | 29 |
| Not Helm's job (see "Out of scope") | **52** |
| **Total** | **134** |

### Privacy rule for this document

This repo is moving to the employer's GitHub org, where anyone in the org can read it.
So this plan names **no people, no customers, and no security-finding detail**. It
describes each need in general terms. The real file paths and data stay in the local
company workspace and its own connection plan (see "Relationship to other plans").

## What every feature must respect

These come from Helm's `docs/ARCHITECTURE.md`, Marc's workspace rules and the
config-sources plan. Every feature below has to pass all five.

1. **Read-only on real systems.** Helm reads files, read-only CLIs and MCP read
   operations. It **drafts** messages, tickets and page edits; it never sends, posts,
   creates or transitions anything. Writes go through the existing `jira-*` and
   `github-cli` skills after Marc approves.
2. **Real data never enters this repo.** Real sources come only through the
   git-ignored local config. Reports from real data are written **outside this
   repo** (see change A below).
3. **Private stays private.** 1:1 records, staff performance files and the staffing
   board are read for local reasoning only. They are never sent to an external tool,
   and they never appear in a report marked shareable.
4. **Mock data comes first.** Each new source key gets a fictional fixture in
   `mock-data/` and an entry in `docs/SOURCES.md`, so the feature can be built and
   tested in this repo. (This is today's "Adding a skill" rule.)
5. **Numbers come from scripts.** Any figure a script can compute or check comes
   from that script, not from the model.

## Changes to the config-sources plan

Three changes, needed before any company data is connected:

- **A. Real reports go outside the repo.** Add an error to `check-config.py`: a local
  config whose `output_dir` is inside the Helm repo fails, even if the folder is
  git-ignored. Why: once the repo is in the employer's org, one mistaken
  `git add -f` would publish 1:1 content to the whole org. A folder in the local-only
  company workspace is the natural target.
- **B. `share_tier` on every source key.** Each key in `docs/SOURCES.md` gets
  `share_tier = private | internal | shareable`. A report takes the strictest tier of
  the sources it read, and prints it in its header. This is what makes F2 checkable.
- **C. `fields` and `drop_fields`.** A source entry may rename fields
  (`fields = { helm_name = "source_name" }`), and each key in `docs/SOURCES.md` lists the
  fields the loader removes before any skill sees them. See "Formats".

## Foundation features (build first)

| ID | Feature | What it does | Items | Done when |
|---|---|---|---|---|
| F0 | Config-driven sources | `plans/config-sources.md`, as written plus changes A and B | (prereq) | That plan's definition of done |
| F1 | Company source map | A local config that maps each source key to a company file, a read-only CLI (`work-jira`, `work-github`, `work-sq`, `gh`) or an MCP read (Outlook calendar, Teams read, CloudWatch, Confluence). Adds the **new source keys** listed below | 3 | `check-config.py` passes on the local config; its table shows every key as resolved or `none`, none missing |
| F2 | Sharing tiers | Uses `share_tier` (change B). `--share leads\|manager` makes a version safe for that audience: it drops private sources, then runs the company leak check (names of people and customers) as a `command` source | 0 directly; needed by E13, E20, N2, N7 | A report built from a private source fails the share step; a test fixture with a planted name is caught |
| F3 | Report trust layer | Every report: (1) figures checked by a claims script, (2) a one-page findings summary at the top, (3) a drift check that flags when this report contradicts an earlier one on the same fact, (4) the challenge step for high-stakes reports. Reuses the company workspace's existing claims and leak checks through `command` sources rather than copying them | 2 | A test report with one wrong figure and one contradicted fact fails both checks |

### New source keys (added by F1)

Each needs a fictional fixture and a `docs/SOURCES.md` entry. The names are generic,
so Helm still works for a department that isn't Marc's.

| Key | What it represents | Company source type | Tier |
|---|---|---|---|
| `commitments.todo` | Open items with Do and Due dates; the generated agenda | Local file + the TODO checker script | private |
| `people.one-on-ones` | Per-person open topics, follow-ups, meeting log | Local folder | private |
| `meetings.transcripts` | Recordings, transcripts, per-meeting notes files | Local folder; meeting tool via MCP later | private |
| `calendar.events` | Real meetings for Marc (and team calendars, where visible) | Outlook via MCP, read only | internal |
| `incidents.escalations` | Top-priority escalation tickets (the company's highest priority level) with history | Local Jira export + its analysis data | internal |
| `incidents.reviews` | PIR / RCA pages and their action lists | Local Confluence copies | internal |
| `work.tickets` | All tickets with status history, assignee, team | Local Jira export; `work-jira` read | internal |
| `repos.settings` | Per-repo: required checks, branch protection, Dependabot, CODEOWNERS, branches, workflow files | `gh api` read | internal |
| `quality.sonar` | Gates, conditions, issues and coverage per project | `work-sq` (read-only) | shareable |
| `ci.usage` | CI minutes by repo, workflow and runner OS | Local analysis data; billing export when available | internal |
| `decisions` | Decision records and notices of intent | Local folders | internal |
| `org.ownership-claims` | Every source that says who owns what (repo page, data-flow diagram, CODEOWNERS, team-topology config, HR reporting lines) | Local files | private (names) |
| `release.checklists` | Per-team release and hotfix checklists | Local copies | internal |
| `principles` | Engineering principles and the tests every initiative must pass | Local file | shareable |
| `plan.onboarding` | Marc's manager's onboarding plan with goals and measures | Local file | private |

## Extensions to existing skills

Ordered by how many items each covers.

| ID | Skill | What changes | Items | Done when |
|---|---|---|---|---|
| E2 | `incident-review` | Treat top-priority escalation tickets as incidents. Add: (1) **action follow-through**: each PIR/RCA action matched to a ticket, then counted done / open / stale / never tracked; (2) **policy compliance**: pickup time, update gaps and channel present, against the escalation policy; (3) **alert routing**: alerts by owner and route, unrouted and noisy alerts (CloudWatch now, others `none`); (4) **escalation path** vs the incident policy's severity triggers; (5) holiday on-call cover vs leave; (6) cuts by issue type | 10 | On fixtures: the done/open/stale counts match a script; one planted unrouted alert and one planted pickup breach are reported |
| E3 | `flow-audit` | Real tickets and PRs. Add: a **metrics baseline** (PR lead time, merge-to-release, revert rate, escalation time-to-resolve, DORA) saved with a date, so later runs show change; **stuck tickets** (days in status, assignee outside the team); **commit vs done** per team per sprint; **escalation share of sprint capacity**; and what each board actually orders work by (board config, read only). Workload signals are **team-level only** | 5 | Baseline file written; a second run shows the change against it; no per-person workload figures appear in any output |
| E16 | `operating-rhythm` | Read the real calendar. Add: a **personal fragmentation** view (short gaps, scattered 1:1s, focus time left) with a proposed weekly layout; **who books which meetings** (engineering vs product); recording coverage for stand-ups and planning; a decision record for "should this meeting exist" | 5 | On a fixture calendar: focus hours before and after the proposed layout, computed by script; the layout moves no meeting that has other attendees unless marked "needs their OK" |
| E5 | `one-on-one-kit` | Add modes: **manager** (upward: decisions to ask for, open topics), **skip-level** (engineers), **peer**, and **meeting prep** for a named group meeting (agenda from open items that mention it). Reads open topics from the 1:1 files, not whole logs | 3 | Each mode produces an agenda whose every topic cites a source line; private sources keep the output private |
| E9 | `org-design` | Real ownership claims (from N3). Questions from the list: should a team become a platform team; fit teams to domains found from code co-change; team composition vs the AI roadmap; job descriptions and skill rubrics | 3 | On fixtures: a proposed move shows its autonomy and capacity effect, with numbers from a script |
| E4 | `capacity-plan` | Add an **hours view over a window** (e.g., the freeze): headcount minus leave, on-call, escalation load and dedicated project work, against committed packages. **Scenario compare**: "move person X / responsibility Y" shows headroom or shortfall per team | 2 | Per-team headroom in hours for two scenarios, recomputed by script from the fixture |
| E10 | `quality-review` | Sonar data: per-repo baseline for a quality key result; mutation-testing status per team | 2 | Sonar baseline numbers match `work-sq` output on a fixture |
| E13 | `exec-brief` | Add a **manager mode** (the VP, Marc's manager): 30-day insights (top themes, quick wins, risks, capacity, stressors). Output as a branded deck via the company brand skill when asked. Uses F2 so the shareable version can't carry private sources | 2 | A deck with every figure passing F3's claims check and the leak check |
| E15 | `ops-calendar` | Real events plus `commitments.todo` due dates, the freeze, travel and key dates. Add **credential expiry** (API tokens) and **people dates** (birthdays and work anniversaries, opt-out respected) as a weekly **draft** of shout-outs. Never posts | 2 | The 90-day view includes a planted token expiry and a planted anniversary; the shout-out is a draft file only |
| E17 | `finops-review` | Add **CI minutes** as a spend line: by repo, workflow and OS; wasteful patterns (no cancel-in-progress, full-history checkout, Windows where Linux would do, duplicate checks) with estimated minutes saved. Investigate only | 2 | Waste estimate recomputed by script from fixture run data |
| E18 | `vendor-renewals` | Add **AI tool adoption**: seats vs evidence of use per tool, and an SDLC-stage map of where AI tools are used. Admin dashboards are `none` until access exists | 2 | Report states which tools have no usage data instead of guessing |
| E1 | `retro` | Add a **timeline mode**: build a sourced timeline from a chat export or transcript, sort findings by people / process / technology and by "could we have seen it coming", blameless format, actions with owners. The existing "check the last retro's actions" step uses E2's follow-through | 1 | Pilot (see Phase 0): every timeline entry cites a line in the export |
| E6 | `growth-plan` | Use the company's career progression framework as the ladder (through the existing performance-review skill's references). Add a **goal with milestones** output in the HR system's goal shape (e.g., "lead builds a technology roadmap in 6–9 months") | 1 | A goal with dated milestones, each mapped to a framework competency |
| E7 | `knowledge-map` | Read the company bus-factor and skill-map data; teaching pairs as the transfer plan | 1 | Pilot (see Phase 0): same at-risk systems as the hand-run report, or each difference explained |
| E8 | `hiring-kit` | Add a **requisition business case** (why this role, what it fixes, cost of not hiring) from capacity and escalation-load data | 1 | Every claim in the case cites an E4 or E2 figure |
| E11 | `security-posture` | Read a local findings list (e.g., from repo maps): owner team, already tracked in Jira or not, priority. **Private tier**: the detail stays local until security has it | 1 | Output carries the private tier; the share step refuses it |
| E12 | `architecture-decision` | Read company decision records and **notices of intent** as the decision log. Add status reconciliation: each in-flight notice vs Jira and GitHub activity, with **draft** owner/status page edits. Add a **principles gate**: every draft names any principle it breaks and answers the initiative tests | 1 | A planted notice with no activity for 90 days is flagged; a draft that breaks a fixture principle says so |
| E14 | `okr-review` | Read the department's real OKRs and Product's quality key results; prep for an OKR retro | 1 | Scorecard numbers trace to a source line |
| E19 | `support-triage` | **Code health vs customer pain**: map Support / Services issue categories onto code hot spots; report whether the shapes match (a business case for paydown). Needs a support data source; `none` until then | 1 | With a fixture, the match test is defined before the data is read, and the result is stated either way |
| E20 | `risk-scan` | Read company risk data (escalation hot spots, bus factor, freeze readiness). Add a **leads version**: no names, so leads can run "what could go wrong with this plan" themselves | 1 | The leads version passes the leak check |
| E21 | `tech-debt` | Read the real paydown plan and domain map. Add the rule check "is the lead of each package the most senior person, and who covers their escalations" | 1 | Each package shows lead, reviewer, cover, or "gap" |

## New skills

| ID | Skill | What it does | Items | Done when |
|---|---|---|---|---|
| N3 | `world-model` | Builds one **ownership snapshot** (people → teams → repos → workstreams → systems) from every ownership claim, and lists **conflicts** between sources with who to ask. Also flags roster drift against the HR export. Other skills (`org-design`, `knowledge-map`, routing in E2) read the snapshot instead of re-deriving it. Optional diagram output (a visual workstream map) | 7 | On fixtures with three planted conflicts, all three are listed with their sources; the snapshot is written to `output_dir`, never the repo |
| N4 | `repo-standards` | A **per-repo scorecard**, re-run monthly: quality gate enforced on each protected branch, release lines scanned, gate conditions that can't fail, scanner version drift, Dependabot on and open alerts, CODEOWNERS present, PR template present, branch count and merged/stale branches, CI patterns from E17. Proposes; changes nothing | 7 | On fixture settings: every planted gap found; a second run shows what changed since the last one |
| N8 | `ramp-tracker` | Tracks a 30/60/90 plan against its goals and measures: first for Marc's own onboarding plan, then for new joiners (from `hiring-kit onboarding`). Each goal: the evidence that shows it's done, from the TODO list and other sources | 5 | Each goal shows done / open / no evidence, with the source of the evidence |
| N5 | `backlog-health` | Read-only backlog review: stale and duplicate tickets, no owner on the team, missing acceptance criteria, "planned" with no activity; **bug-bankruptcy rules** (auto-close candidates, revalidate, keep) with counts per rule; a **scored, ranked backlog** for Product. Proposes close / merge / split; closes nothing | 3 | Counts per rule recomputed by script; a planted duplicate pair is found |
| N6 | `release-readiness` | Per release or hotfix: the team's checklist with evidence, steps skipped on purpose and why, **who says go or no-go** (flagged when missing, especially for releases that span teams), post-release monitoring. Also **freeze readiness** (what is expected to land, which items are risky) and **rollout tracking** for one named change (target dates vs test completion) | 3 | On a fixture release: a missing go/no-go owner and a missing rollback step are both flagged |
| N1 | `meeting-digest` | From a transcript or notes: new facts with line references, decisions, actions with owners, and **proposed** edits to the TODO list, 1:1 files and decision records. Marc applies them | 2 | On a fixture transcript: every extracted fact cites a line; nothing is written outside the report |
| N7 | `project-charter` | Charter, RACI, milestones, risk register (via `risk-scan`) and status report for cross-team work, weighing people, process and technology change. First real case: a three-team platform upgrade. **Build only on Marc's go**, after the "how is project management done here" research | 1 | A fixture charter passes the principles gate (E12) and has an owner for every milestone |
| N2 | `leads-note` | The weekly note to the leads (downward companion to `exec-brief`; on `ROADMAP.md` as "Comms cascade"): what changed, decisions made, what's needed from them. Drafts only | 1 | A draft built from fixture sources passes the leak check at the leads tier |

## Formats

Every format below is taken from a format the company workspace **already uses**, so Helm
reads real files as they are, without converting them first. Field names were read from the
real files on 2026-11-29 (names and types only, no values). The "Based on" column
names the kind of company file, not its contents.

### Rules for all formats

1. **Generic names, mapped in the local config (change C).** Helm's field names are
   generic. A source entry may carry a `fields` map (`{ helm_name = "source_name" }`) so
   the loader renames fields without reshaping the file. This replaces the "build an
   adapter with the fixture's shape" idea.
2. **Fields Helm never loads.** Each key lists `drop_fields` in `docs/SOURCES.md`. The
   loader removes them before any skill sees the data. Example: the skill-map people
   file carries a `performance` field; Helm drops it. Performance notes in 1:1 files
   are read only by `growth-plan` and `attrition-watch`, and only at the private tier.
3. **Every record carries `source`**: a file path and line, a ticket key or a URL. F3's
   claims check uses it.
4. **Dates are ISO 8601. Files are read as UTF-8 with an optional byte-order mark.**
   Two real JSON files failed a plain UTF-8 load on 2026-11-29 because of the mark.
5. **People appear as ids.** Names live in a separate private `people-names` map.
   Shareable output shows team names and roles, never personal names.

### A. Field lists for the new source keys

`?` marks an optional field. Each list becomes a fixture in `mock-data/` and an entry in
`docs/SOURCES.md`; `check-fixtures.py` checks each fixture against its list.

| Key | One record | Fields | Based on |
|---|---|---|---|
| `commitments.todo` | an open item | `id`, `title`, `section`, `do`, `due?`, `added?`, `quick`, `parent?`, `related[]` | TODO conventions and the generated agenda |
| `people.one-on-ones` | one person's file | `person_id`, `relationship` (manager / lead / skip / peer), `team?`, `open_topics[{text, source}]`, `follow_ups[{text, owner, by?, source}]`, `skills_interests[{text, date, source}]`, `log[{date, title, source}]`; private-only: `performance_notes[]`, `framework_notes[]` | 1:1 file sections: open topics, follow-ups, skills and interests, performance notes, career framework, meeting log |
| `meetings.transcripts` | a meeting | `date`, `title`, `organizer?`, `attendee_ids[]`, `transcript_path`, `notes_path?`, `facts[{text, ref}]` (ref = timestamp or line) | per-meeting notes files |
| `calendar.events` | an event | `start`, `end`, `title`, `organizer_id`, `attendee_count`, `recurring`, `series_id?`, `my_response`, `focus_block` | Outlook event fields |
| `incidents.escalations` | an escalation ticket | `key`, `created`, `resolved?`, `priority`, `severity?`, `team`, `type`, `status`, `root_cause?`, `product?`, `linked[]`; derived by script: `pickup_hours`, `time_in_status{}`; private-only: `customer`, `customer_impact` | escalation ticket export |
| `incidents.reviews` | a PIR, RCA or retro page | `id`, `date`, `kind`, `escalation_keys[]`, `actions[{text, owner_id?, ticket?}]`, `source` | RCA/PIR pages and the retro-actions audit |
| `work.tickets` | a ticket | `key`, `summary`, `type`, `priority`, `status`, `status_category`, `resolution?`, `created`, `resolved?`, `updated`, `team`, `story_points?`, `labels[]`, `components[]`, `fix_versions[]`, `sprints[]`, `parent?`, `assignee_id?`, `time_in_status{}` | 24-month ticket export (same field set) |
| `repos.settings` | a repo | `repo`, `teams[]`, `default_branch`, `branch_count`, `protected[{branch, required_checks[], bypass[]}]`, `dependabot_alerts`, `open_alerts?`, `codeowners`, `pr_template`, `workflows[{file, runner_os, fetch_depth, cancel_in_progress, path_filters}]`, `as_of` | Sonar-gate repo and settings data, gate-wait runs |
| `quality.sonar` | a project | `project`, `repo`, `gate`, `gate_builtin`, `conditions[{metric, op, threshold}]`, `new_coverage?`, `coverage?`, `issues_by_severity{}`, `scanner_version?`, `as_of` | Sonar-gate settings data |
| `ci.usage` | a repo + workflow + runner | `repo`, `workflow`, `runner_sku`, `minutes`, `cost`, `period[]`; plus a `rates{}` table | Actions-minutes figures |
| `decisions` | a decision or notice of intent | `id`, `kind` (decision / notice), `date`, `title`, `question`, `options[]`, `decision?`, `principles[]`, `measure?`, `open[]`, `status` (proposed / decided / superseded), `owner_id?` | decision records: question, options, decision, principles involved, how we'll know, open |
| `org.ownership-claims` | one claim | `unit_kind` (repo / path / system / workstream), `unit_id`, `workstream?`, `owner_team`, `source`, `as_of` | team-topology units (unit, workstream, path, current owner) and the ownership-conflicts table |
| `release.checklists` | a team's checklist | `team`, `kind` (release / hotfix), `stages[{name, items[{text, evidence_required}]}]`, `go_no_go_owner?`, `has_rollback`, `has_post_release_monitoring` | the team checklist examples (7 stages: scope, handoff, tester entry, PO sign-off, tester exit, go/no-go and deploy, post-release) |
| `principles` | a principle or test | `id`, `text`, `kind` (principle / initiative test) | principles file and the two initiative tests |
| `plan.onboarding` | a goal | `goal_id`, `text`, `plan_ref` (line), `phase` (30 / 60 / 90), `deadline`, `evidence_rule`, `linked_items[]`; and `measures[{text, baseline_by, linked_items[]}]` | onboarding-plan measures table |

Two **existing** keys get real sources with different field names, handled by the
`fields` map: `knowledge.ownership` (from the bus-factor systems data: system, owning
teams, bus factor, holders) and `career.engineers` (from the skill-map people data,
with `performance` dropped).

### B. Report templates for the new skills

Every report starts with the same **header** (config used, as-of date, sharing tier,
sources read) and the **F3 summary** (main finding, headline numbers with sources,
decisions asked for, open questions). Each new skill gets `templates/<skill>.md` with
these sections:

| Skill | Sections after the header | Modelled on |
|---|---|---|
| `meeting-digest` | Facts (each with a timestamp or line ref) · Decisions · Actions (owner, by when, ref) · Proposed edits (target file, section, line to add) · Open questions | the per-meeting notes files |
| `leads-note` | Headline (one line) · Decisions made · What I need from you (who, by when) · Coming up (next 14 days, from `ops-calendar`) · FYI. One page at most | the weekly-note draft |
| `ramp-tracker` | Goals table (goal, evidence rule, evidence found with source, done / open / no evidence, deadline) · Measures table (measure, baseline by, status) · Next actions | the onboarding-plan measures table |
| `backlog-health` | Counts per rule · Rule table (rule, definition, count, sample keys) · Proposed actions by key (close / revalidate / merge / split) · Ranked backlog for Product with score inputs shown | the bug-backlog triage buckets |
| `release-readiness` | Release (version, teams, date, go/no-go owner or **GAP**) · Checklist by stage (evidence, or skipped with a reason) · Risks · Post-release monitoring · Freeze-readiness table (item, team, risk, hold?) · Decision needed | the team checklists and the freeze-readiness list |
| `repo-standards` | Scorecard (repos × checks: pass / fail / n.a.) · Changes since last run · Gaps by owning team · Proposed fixes for approval | the Sonar-gate report's per-repo tables |
| `project-charter` | Purpose and success measure · Scope in / out · Teams and RACI · Milestones (owner, date, exit test) · Dependencies · Risks by people / process / technology (from `risk-scan`) · Principles check · Status (filled in each update) | standard charter, plus the principles gate |
| `world-model` | Conflicts table (#, question, source A says, source B says, who to ask) · Unowned units · Roster drift · Answers so far. Plus the snapshot (C) | the ownership-conflicts file |

Extensions reuse existing templates: `one-on-one-kit`'s new modes add one section per
mode to `templates/one-on-one-agenda.md`; `exec-brief`'s manager mode reuses
`templates/exec-brief.md`; `retro`'s timeline mode adds a Timeline table (time,
event, source) to `templates/retro.md`.

### C. The `world-model` snapshot

Other skills read this file rather than rebuilding ownership themselves, so its
schema is fixed and checked by a script (`scripts/check-snapshot.py`, stdlib only).
It is written to `output_dir`, never to the repo.

```json
{
  "as_of": "YYYY-MM-DD",
  "sources": [{ "id": "", "path": "", "as_of": "" }],
  "teams": [{ "id": "", "name": "", "alias": "", "type": "stream-aligned|platform|enabling|complicated-subsystem", "lead_id": "" }],
  "people": [{ "id": "", "team": "", "role": "" }],
  "repos": [{ "id": "", "product": "", "owner_team": "", "archived": false }],
  "workstreams": [{ "id": "", "name": "", "owner_team": "", "sme_ids": [] }],
  "units": [{
    "id": "", "kind": "repo|path|system", "repo": "", "path": "", "workstream": "",
    "owner_team": null,
    "claims": [{ "source": "", "owner_team": "" }]
  }],
  "conflicts": [{ "unit": "", "claims": [], "ask": "" }]
}
```

Rule: `owner_team` is set only when every claim agrees, or when an answer has been
recorded. Otherwise it stays `null` and the unit is listed in `conflicts`. The
`alias` field holds the plain-language name (e.g., "Sync engine") next to the code
name. That answers the "names don't say what they own" problem without renaming anything.

## Out of scope: 52 items that are not Helm's job

**The test:** an item is in scope when Helm can produce a report, draft or check
from data that saves Marc work on it. It is out of scope when what's needed to finish it
is a conversation, a decision only Marc can make, a code or pipeline change by a team,
or a personal errand. Out of scope doesn't mean Helm ignores it: it still shows up on
the calendar (E15) and on 1:1 agendas (E5).

| Group | Items | Why not Helm | Examples |
|---|---|---|---|
| Conversations and decisions | 28 | The work is a talk or a call Marc makes. Helm helps only by putting the topic on an agenda (E5) | "Talk to X about Y", "decide whether to keep a channel", parked ideas to look at again |
| Engineering builds | 11 | Teams build these in product code or pipelines. Helm can track them as initiatives (E12) | tracing live vs dead code, a test platform, an SRE agent, detecting broken customer customizations |
| Personal admin | 10 | Benefits, trainings, travel, RSVPs. They still show on the calendar through `commitments.todo` (E15) | — |
| Company workspace tooling | 3 | Report pipelines that already live in the company workspace. F3 reuses their checks rather than moving them | rebuilding reports on new data, rerun tools |

## Phases

Dates come from the TODO list: freeze Dec 7 – Jan 6, day 30 of the role Dec 15,
day 60 Jan 14 (when the metrics baseline and escalation path map are due).

| Phase | When | Features | Why this order |
|---|---|---|---|
| 0 | Week of Nov 30 | F0 (+ changes A, B), F1, F2; pilots **E1** (`retro` on a real rollout) and **E7** (`knowledge-map` on the bus-factor data) | Nothing real can connect safely before the config and the privacy checks exist. The pilots are the ones the company kickoff prompt already chose |
| 1 | Before Dec 15 (day 30) | N1, E5, N2, E15, N8, E13 | Day-30 deliverables, the weekly note, and meeting load. The freeze is quiet, so it's good build time |
| 2 | Before Jan 14 (day 60) | E3, E2, N3, N4, E4, F3 | The metrics baseline and escalation map are due Jan 14; ownership (N3) feeds E2's routing and E9 |
| 3 | After the freeze (Jan–Feb) | N5, N6, E9, E12, E11, E16, E17, E18, E21, E20 | Mostly team-facing; needs the leads after the freeze. N6 matters most for the first release after it |
| 4 | When asked | N7 (on Marc's go), E19 (needs support data), E14, E6, E8, E10 | Blocked on a decision or a data source, or low volume |

### Cost and model per step

| Step | Model | Rough cost |
|---|---|---|
| F0 build | as in `plans/config-sources.md` | the largest single step |
| Each new source key: fixture + `SOURCES.md` entry (field list, `drop_fields`, tier) | Sonnet | small; 15 keys |
| `fields` / `drop_fields` loader support and `check-snapshot.py` | Opus | small to medium |
| Each new template in `templates/` | Sonnet | small; 8 templates |
| Each extension (E) | Sonnet; Opus for E2, E3, E4 (scripts that compute numbers) | small to medium |
| Each new skill (N) | Opus to design the skill and its check script, Sonnet to write fixtures | medium |
| Pilot runs on real data | run locally from the company workspace | one skill run each |
| Independent review before each PR | Opus, fresh agent, sees only the diff, this plan and the test output | small |

## Definition of done (for the whole plan)

- [ ] All 82 in-scope items trace to a built feature (re-run the item script; the map
      must still cover every item, or the new items get mapped)
- [ ] Every feature's "done when" check passes on mock data in this repo
- [ ] Every new source key has a fixture that `check-fixtures.py` validates against its
      field list; no fixture or loader output contains a `drop_fields` field
- [ ] Every new skill has its `templates/<skill>.md`; `check-snapshot.py` passes on
      the `world-model` fixture snapshot
- [ ] `check-config.py` passes on Marc's local config with no missing keys
- [ ] No report from real data exists inside this repo (`git status` clean; change A error tested)
- [ ] Every shareable output passed the leak check
- [ ] `docs/FEATURES.md`, `CLAUDE.md` (skill count and pillars), `mock-data/README.md`,
      `ROADMAP.md` and `CHANGELOG.md` updated as each feature lands

## Relationship to other plans

- **`plans/config-sources.md`** (this repo): the foundation. This plan adds changes A and B.
- **The company kickoff prompt** (local company workspace, runs Mon Nov 30): it writes a
  local plan mapping each skill to real files. That plan holds the real paths; this one
  holds the features. The kickoff session should read this plan first, so the two
  agree on source keys.
- **`ROADMAP.md`**: "Comms cascade" becomes N2 and "Onboarding / ramp tracking" becomes
  N8. "Live connectors" is replaced by F1 (a local config entry per source). Update the
  roadmap when this plan is approved.

## Open questions for Marc

1. **Where do real reports go?** Recommend a folder inside the local-only company
   workspace (it is already a private git repo with a push block).
2. **Reuse or port the company checks?** Recommend reuse through `command` sources (claims
   check, leak check, TODO checker). Port them only if Helm becomes a shared product.
3. **Workload signals:** confirm team-level only (no per-person after-hours or load
   figures). Recommended, because activity data measures load, not performance.
4. **N7 `project-charter`:** keep it in Phase 4 until the project-management research
   is done, or build a first version for the three-team upgrade sooner?
5. **Phase 1 scope:** six features before Dec 15 is a lot. If it has to shrink, keep
   N1 (meeting digest) and E5 (1:1 modes); they touch the most weekly work.
