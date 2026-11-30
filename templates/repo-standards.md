# Repo standards — {YYYY-MM-DD}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: internal
Sources: `repos.settings`, `quality.sonar`, `ci.usage`

## Summary
- **Main finding:** {one or two sentences: how many gaps, which matters most, what got worse}
- **Headline numbers:** {failing checks — n (`repos.settings`, `quality.sonar`, `ci.usage`); per team}
- **Decisions asked for:** {which fixes need approval, from which team lead, by when}
- **Open questions:** {question, who can answer — or "none"}

## Scorecard

| Repo | Gate on protected | Release scanned | Gate can fail | Scanner | Dependabot | CODEOWNERS | PR template | Branches | Cancel in progress | Shallow checkout | Linux runners | No duplicate checks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| {repo} | {pass / fail / n.a.} | … | … | … | … | … | … | … | … | … | … | … |

## Changes since last run

{Previous scorecard: `{output_dir}/repo-standards-{date}.json`, or "first run — next run diffs against today's file".}

| Repo | Check | Was | Now |
|---|---|---|---|
| {repo} | {check} | {pass} | {fail} |

## Gaps by owning team

| Team | Repo | Check | Detail | Why it matters |
|---|---|---|---|---|
| {team} | {repo} | {check} | {from the script} | {one line} |

## Proposed fixes for approval

| # | Repo | Change | Owning team | Approved? |
|---|---|---|---|---|
| {n} | {repo} | {the script's proposal} | {team} | {blank until the team says yes} |

No data: {what the sources can't say, e.g. merged / stale branch counts}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| repo-standards.fails | Failing repo x check cells | {n} | `repos.settings` | `python scripts/repo-standards.py --fact repo-standards.fails` |
