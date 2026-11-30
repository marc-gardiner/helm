# Backlog health — {team | all} — {date}

> Open with the block from `templates/_header.md` (Config, As of, Tier, Sources, Summary).
> Every count below comes from `scripts/backlog-health.py`. No person ids or names.
> Delete this note.

## Counts per rule

| Rule | Count |
|---|---|
| Open tickets | {n} |
| Backlog (to-do) | {n} |
| stale | {n} |
| duplicate pairs | {n} |
| no-owner | {n} |
| owner-off-team | {n} |
| missing-ac | {n} |
| planned-no-activity | {n} |
| auto-close | {n} |
| revalidate | {n} |
| keep | {n} |

## Rule table

| Rule | Definition | Count | Sample keys |
|---|---|---|---|
| {rule} | {definition, as fixed in the skill} | {n} | {up to 8 keys} |

## Proposed actions by key

| Key | Action | Why | Who decides |
|---|---|---|---|
| {KEY} | close / revalidate / merge into {KEY} / split | {the rule, plus one line of context} | {team lead / Product} |

Nothing here has been done. Each line is a proposal.

## Ranked backlog for Product

`score = (priority value + risk boost) / size` — value Highest 8, High 5, Medium 3, Low 1;
boost +3 for escalation, security or review-action work; size = story points (`?` = guessed).

| Rank | Key | Team | Type | Priority | Value | Boost | Size | Score | Ready |
|---|---|---|---|---|---|---|---|---|---|
| {1} | {KEY} | {team} | {type} | {priority} | {v} | {b} | {s} | {score} | yes / not ready (no AC) |

{One or two sentences: what the formula over- or under-weights in this backlog.}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| backlog.{team}.stale | open tickets idle 90+ days | {n} | `work.tickets` | `python scripts/backlog-health.py --team {team} --fact backlog.stale` |

> One row per number, as above. In an all-teams report drop `{team}.` from the Fact id and `--team {team}` from the Check
> (`backlog.stale`, `python scripts/backlog-health.py --fact backlog.stale`): a team's count is a different fact from the
> department's, so it needs its own id. Delete this note.
