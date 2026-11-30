---
name: release-readiness
argument-hint: "[<version>|all] [--freeze <start> <end>] [--rollout <version>]"
description: >
  Release and hotfix readiness: for each release, the team's checklist stage by stage with the
  evidence for each step, the steps skipped on purpose and why, who owns the go/no-go call (a GAP
  when nobody does, flagged hardest on a release that spans teams), the rollback step and
  post-release monitoring. Adds freeze readiness (what is expected to land inside a freeze window
  and which items are risky) and rollout tracking for one named change (target date vs test
  completion). Reads the release checklists, tickets and the freeze on the business calendar; numbers come from
  scripts/release-readiness.py. Activate on "release readiness", "/release-readiness", "are we
  ready to ship <version>", "go/no-go check", "who owns the go/no-go", "freeze readiness", "what
  lands in the freeze", "track the rollout of <change>". Produces a report in the configured
  output_dir.
---

# release-readiness

Is this release ready, who says go, and can we roll it back? Saved to
`<output_dir>/release-readiness-<version|all>-<date>.md`.

## Does / does not

**Does:** check each release against its team's checklist, flag missing owners,
rollback steps, monitoring and evidence, list what lands inside a freeze window and
which of it is risky, and track one change's rollout against its target date.

**Does not:** make the go/no-go call, change a ticket, a fix version or a checklist,
or post anything. It names the gaps and the decision; the release owner decides.

## Definition of done

- [ ] Header from `templates/_header.md` (Tier: internal) and the Summary block.
- [ ] Per release: version, teams, date, the checklist used, and the go/no-go owner, or **GAP** — flagged "cross-team" when the release spans more than one team (in the mock data, auth-v2-cutover: Ledger and Platform, no owner).
- [ ] Per release: rollback step present, or **GAP** (in the mock data, the Platform release checklist has none, so auth-v2-cutover has no rollback step); post-release monitoring present, or **GAP**.
- [ ] Checklist by stage with evidence for each step; every skipped step with its reason; every required step on a shipped release with neither evidence nor a reason marked **no evidence**.
- [ ] Post-release monitoring section: per shipped release, whether monitoring was a step and whether it was evidenced.
- [ ] Freeze readiness for the release freeze in `calendar.business-events` (or the `--freeze` window): the window and where it came from, then a table — every ticket whose fix version is a release dated inside the window, its status, its risk, and a hold / watch proposal. With no window, say why ("no data for calendar.business-events", or no freeze scheduled) and skip the table.
- [ ] With `--rollout`: target date, days to target, tickets done, test steps done, and a one-line read.
- [ ] "Decision needed": the one call, who makes it, by when.
- [ ] Every number from `python scripts/release-readiness.py`; Figures table; `python scripts/claims-check.py` and `python scripts/drift-check.py` pass.
- [ ] Report → `<output_dir>/release-readiness-<version|all>-<date>.md`, from `templates/release-readiness.md`.

## Data it reads

- `release.checklists` — each team's release and hotfix checklist (stages, items, go/no-go owner, rollback, monitoring) and the releases with the steps done, their evidence and skip reasons
- `work.tickets` — fix versions, status, time in status and acceptance criteria, for freeze readiness and rollout tracking
- `calendar.business-events` — the release freeze window (the event marked as the freeze, with its first and last day)

## Phases

### 0 — Scope
Parse `$ARGUMENTS`: a release version, or `all` (default). Freeze readiness uses
the release freeze in `calendar.business-events` (the one in force today, else the
next; in the mock data 2026-09-14 → 2026-09-27). `--freeze <start> <end>` (inclusive
ISO dates) overrides it, and then the calendar is not read. With no `--freeze` and
no data for `calendar.business-events`, the window is unknown: write "no data for
calendar.business-events: freeze window unknown" and skip the freeze section. With
calendar data but no freeze scheduled, say so and skip it. Never guess a window.
`--rollout <version>` adds rollout tracking for that change.

### 1 — Compute
Run `python scripts/release-readiness.py [--release <version>] [--freeze <start> <end>] [--rollout <version>]`,
and `--json` for the detail. Every count, GAP, date and "done/total" in the report
comes from it. Do not recount by hand.

### 2 — Read the gaps
For each release, put the gaps in order of harm: no go/no-go owner on a cross-team
release first (nobody can stop it), then no rollback step, then required steps with
no evidence, then no monitoring. Read the skip reasons: a reason that names a
missing role (no tester) is a staffing gap, not a one-off. Connect a gap to what it
already cost where the tickets show it (e.g., a rollback ticket after a release that
had no rollback evidence).

### 3 — Freeze and rollout
Freeze: name the window and its source (the script's `freeze.window`; "from
`calendar.business-events`" or "from `--freeze`"), list every item, then the risky
ones with the script's reason. Propose
**hold** for an item not started, **watch** for one that is stuck or has no
acceptance criteria. Rollout: compare the days to target with tickets done and test
steps done; "at risk" when test steps are not done and tickets are still open with
under two weeks to go.

### 4 — Write the report
Fill `templates/release-readiness.md`. Name owners by role ("Platform lead"), not by
person. End with "Decision needed". Add the Figures table with a
`python scripts/release-readiness.py ... --fact <id>` Check per number, then run
`python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>`.
Save to `<output_dir>/release-readiness-<version|all>-<date>.md`.

## House rules

- A release that spans teams with no go/no-go owner is the headline. Two teams each assume the other will call it.
- No rollback step means the only way back is a hotfix under pressure. Say it plainly.
- A skipped step with a reason is a decision; a missing step with no reason is a gap. Keep them apart.
- Freeze readiness proposes holds; it doesn't move fix versions. The release owner decides.
- Evidence is a reference someone can open (a run, a page, a ticket). "Done" with no reference is not evidence.
