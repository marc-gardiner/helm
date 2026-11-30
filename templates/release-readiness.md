# Release readiness — {version | all} — {YYYY-MM-DD}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: internal
Sources: `release.checklists`, `work.tickets`

## Summary
- **Main finding:** {the release least ready to ship, and the gap that makes it so}
- **Headline numbers:** {figure — value (`source.key`); each one in the Figures table}
- **Decisions asked for:** {go/no-go owner to name, rollback step to add, freeze items to hold — who decides, by when}
- **Open questions:** {question, who can answer — or "none"}

## Release

| Version | Teams | Date | Checklist | Go/no-go owner | Rollback step | Post-release monitoring |
|---|---|---|---|---|---|---|
| {version} | {teams} | {date} | {team} {release / hotfix} | {role, or **GAP** (cross-team) } | {set / **GAP**} | {set / **GAP**} |

> **GAP** whenever the checklist names no go/no-go owner; say "cross-team" when the
> release spans more than one team. Name owners by role, not by person.

## Checklist by stage

| Stage | Item | Evidence needed | Status | Evidence or reason |
|---|---|---|---|---|
| {scope … post-release} | {item} | {yes / no} | {evidence / skipped / no evidence / not yet} | {reference, or the skip reason} |

> One table per release, or one row per gap for "all". "No evidence" = a required
> step on a release that has shipped, with neither evidence nor a skip reason.

## Risks

- {the gap, what it exposes, and the release it sits on}

## Post-release monitoring

- {per release: is there a monitoring step, was it evidenced, and for how long}

## Freeze readiness — {start} → {end}

| Item | Team | Release | Status | Risk | Hold? |
|---|---|---|---|---|---|
| {ticket key} | {team} | {version} | {status} | {not started / stuck N days / no acceptance criteria / -} | {hold / watch / -} |

## Rollout tracking — {change}

| Target date | Days to target | Tickets done | Test steps done | Read |
|---|---|---|---|---|
| {date} | {n} | {done/total} | {done/total} | {on track / at risk, and why} |

## Decision needed

{The one decision, who makes it, and the date after which it is too late.}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| {release.fact} | {what it counts} | {value} | `{source.key}` | `python scripts/release-readiness.py ... --fact {id}` |
