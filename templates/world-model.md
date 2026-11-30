# World model — ownership snapshot — {YYYY-MM-DD}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: private
Sources: `org.ownership-claims`, `org`, `career.engineers`, `repos.settings`, `knowledge.ownership`, `architecture.service-map`, `people.names`

## Summary
- **Main finding:** {one or two sentences: how many units, how many settled, the conflict that matters most}
- **Headline numbers:** {conflicts — n (`org.ownership-claims`); unowned — n; roster drift — n}
- **Decisions asked for:** {who settles which conflict, by when — or "none"}
- **Open questions:** {question, who can answer — or "none"}

Snapshot: `{output_dir}/world-model-{YYYY-MM-DD}.json` (check-snapshot: {n} errors)

## Conflicts

| # | Question | Source A says | Source B says | Who to ask |
|---|---|---|---|---|
| {n} | {Who owns <kind> <unit>: <team> or <team>?} | {source ref (date): team} | {source ref (date): team} | {lead ids; newest claim} |
| {n} | {Who owns workstream <id>: <team> or <team>?} | {source ref (date): team} | {source ref (date): team} | {lead ids; newest claim} |

{Unit conflicts first, then every workstream conflict the script lists (`workstream_conflicts`).}

## Unowned units

| Unit | Mentioned by | Teams that consume it | Who decides |
|---|---|---|---|
| {kind:unit} | {source refs} | {teams} | {the director} |

## Roster drift

| Drift | Person id | Team | Source |
|---|---|---|---|
| {in claims, not on the roster / on the roster, in no claim / team differs} | {id} | {team} | {source ref} |

Repo claims the code host doesn't list: {repo — source — what to confirm, or "none"}

## Answers so far

| Unit | Owner | Answered by (source) | Date |
|---|---|---|---|
| {kind:unit} | {team} | {source} | {YYYY-MM-DD} |

{Or "none yet". To record one, add `"answer": {"owner_team": "...", "source": "...", "date": "YYYY-MM-DD"}`
to the unit in the latest snapshot and re-run `build`.}

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| world-model.conflicts | Units whose sources disagree | {n} | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.conflicts` |
| world-model.workstream-conflicts | Workstreams whose sources disagree | {n} | `org.ownership-claims` | `python scripts/world-model.py --fact world-model.workstream-conflicts` |
