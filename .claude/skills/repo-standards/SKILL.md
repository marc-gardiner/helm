---
name: repo-standards
argument-hint: "[all | <team> | <repo>]"
description: >
  A per-repo standards scorecard, meant to be re-run monthly: quality gate required on every
  protected branch, release lines scanned, gate conditions that can't fail, scanner version
  drift, Dependabot on and open alerts, CODEOWNERS and PR template present, branch count, and CI
  patterns (no cancel-in-progress, full-history checkout, Windows runners, duplicate checks).
  Shows what changed since the last run, the gaps by owning team, and proposed fixes. Proposes;
  changes nothing. Activate on "repo standards", "/repo-standards", "repo scorecard", "branch
  protection audit", "is the quality gate enforced", "which repos are missing CODEOWNERS",
  "monthly repo check". Produces a report in the configured output_dir.
---

# repo-standards

Which repos meet the department's code-host standards, which don't, and what
changed since last month. Report to `<output_dir>/repo-standards-<date>.md`, the
scorecard to `<output_dir>/repo-standards-<date>.json` (the next run diffs against it).

## Does / does not

**Does:** score every repo on the checks below as pass / fail / n.a., compare with
the previous scorecard, group the gaps by owning team, and propose a fix for each.

**Does not:** change branch protection, workflows, Sonar gates or any repo setting.
Fixes go to the owning team for approval; Marc or the team applies them.

## Definition of done

- [ ] Scorecard from `python scripts/repo-standards.py --save` (repos x checks: pass / fail / n.a.); every status comes from the script.
- [ ] Every check covered: quality gate on each protected branch, release branches scanned, gate conditions that can fail, scanner version, Dependabot (with open alert count), CODEOWNERS, PR template, branch count, cancel-in-progress, shallow checkout, Linux runners, duplicate checks.
- [ ] Changes since last run: each repo x check whose status moved since the previous scorecard in `<output_dir>`, or "first run" when there is none.
- [ ] Gaps by owning team, each with the proposed fix ("for approval"; nothing applied).
- [ ] What the sources can't say, stated: e.g. merged / stale branch counts when the source has only a total.
- [ ] Report opens with `templates/_header.md` and follows `templates/repo-standards.md`; Figures table with `python scripts/repo-standards.py --fact <id>` Checks; `claims-check.py` and `drift-check.py` pass.

## Data it reads

- `repos.settings` — branch protection and required checks, Dependabot, CODEOWNERS, PR template, branch count, workflow settings
- `quality.sonar` — gate conditions, scanner version per project
- `ci.usage` — runs that duplicate another workflow's checks (the CI patterns shared with `finops-review`)

## Phases

### 0 — Scope
Parse `$ARGUMENTS`: `all` (default), a team, or a repo. The script always scores
every repo; a scope narrows the report's tables, not the saved scorecard.

### 1 — Score
Run `python scripts/repo-standards.py --save`. It reads the previous scorecard
(latest `repo-standards-*.json` in `<output_dir>`) before saving today's. Take the
scorecard, changes, gaps and proposals from its output (`--json` for everything).

### 2 — Read the gaps
For each failing check, one line on why it matters, tied to the through-line where
it fits (e.g., in the mock data, auth-service merges without the quality gate while
it is the slipping checkout critical-path node; growth-web's gate can't fail, which is
the same team whose quality is sliding). Group by owning team. If the owner of a repo
is in dispute in the world-model snapshot, say so instead of picking one.

### 3 — Changes since last run
List what moved, better or worse. A check that went pass -> fail is the first thing
in the summary. With no previous scorecard, say "first run" and that next month's run
will diff against today's file.

### 4 — Proposed fixes
The script's proposal for each gap, as a table for approval: repo, check, the
change, owning team. Never phrase a proposal as done.

### 5 — Write
Fill `templates/repo-standards.md` under the header. Figures: total fails, fails per
check and per team, each with a `--fact` Check. Save to
`<output_dir>/repo-standards-<date>.md`. End with the one gap to fix first and why.

## House rules

- **The script scores; the skill explains.** No status is changed by judgment. If a check is wrong for a repo (e.g., a release workflow that needs full history for tags), say so next to the fail and leave it failing until the standard is changed.
- **n.a. is not pass.** A repo with no release branch is n.a. for release scanning; a project that doesn't report its scanner version is n.a. and the report says so. A key with no data is neither: its checks read "no data for <key>" (with `repos.settings` missing there is no scorecard at all, and `--save` saves nothing).
- **macOS for iOS builds is expected.** Only Windows runners are flagged.
- **Propose, don't apply.** Every fix goes to the owning team for approval.
