---
name: backlog-health
argument-hint: "[team|all]"
description: >
  Read-only backlog review: stale tickets, duplicate pairs, no owner (or an owner from another
  team), missing acceptance criteria, "planned" with no activity; bug-bankruptcy buckets
  (auto-close candidates, revalidate, keep) with counts per rule; and a scored, ranked backlog for
  Product with every score input shown. Proposes close / revalidate / merge / split; closes nothing.
  Every count comes from scripts/backlog-health.py. Activate on "backlog health", "/backlog-health",
  "backlog review", "bug bankruptcy", "stale tickets", "duplicate tickets", "groom the backlog",
  "rank the backlog for Product". Produces a report in the configured output_dir.
---

# backlog-health

A backlog Product can trust: what to close, what to re-check, what to merge or split,
and the rest ranked with its score inputs on the table. Saved to
`<output_dir>/backlog-health-<team>-<date>.md`.

## Does / does not

**Does:** apply fixed hygiene and bankruptcy rules to every open ticket, count each
rule by script, propose an action per ticket, and score the backlog that remains.

**Does not:** close, merge, edit, transition or comment on any ticket, and does not set
Product's priorities. The ranking is an input to Product's call, with the formula shown
so anyone can argue with it. Does not name people: owners show as "no owner" or "owner
from another team", so the report can go to Product.

## Definition of done

- [ ] Header and summary from `templates/_header.md`; then the sections of `templates/backlog-health.md`.
- [ ] Counts per rule table, every count from `scripts/backlog-health.py`, each in the Figures table with its `--fact` Check.
- [ ] Rule table: rule, definition, count, sample keys — six hygiene rules and the three bankruptcy buckets.
- [ ] Every duplicate pair found, with the merge direction. Alike tickets form one cluster (pairs that share a ticket join up); each cluster keeps one ticket (the one with acceptance criteria, else the oldest) and every other ticket in it merges into that one, once.
- [ ] Proposed actions by key: close (auto-close bucket), revalidate, merge, split — and nothing is closed.
- [ ] Ranked backlog for Product: rank, key, team, priority, value, boost, size, score, ready — the inputs visible.
- [ ] `python scripts/claims-check.py <report>` passes; no person id or name in the report (`python scripts/leak-check.py <report>` passes).
- [ ] Report written to `<output_dir>/backlog-health-<team>-<date>.md`.

## Data it reads

- `work.tickets` — every ticket: status, category, priority, dates, assignee, team, labels, components, story points, acceptance criteria
- `decisions` — tickets a decision or notice of intent links (never auto-closed: the decision still needs them)

## The rules (fixed before the data is read)

"Open" = not done. "Backlog" = to-do. Idle = today minus `updated`.

| Rule | Definition |
|---|---|
| stale | open, idle 90+ days |
| duplicate | two open tickets share a component and their summaries are more than 0.70 alike |
| no-owner | open, no assignee |
| owner-off-team | the assignee's home team (the team on most of their tickets in the export) is not the ticket's team |
| missing-ac | open, `has_acceptance_criteria` false |
| planned-no-activity | status Planned and `updated` equals `created` |

Bug bankruptcy — every backlog ticket lands in exactly one bucket:

| Bucket | Definition |
|---|---|
| auto-close | idle 90+ days, priority Medium or lower, no protected label (escalation, security, pir-action), not linked from `decisions` |
| revalidate | idle 90+ days but protected, or idle 30–89 days |
| keep | updated in the last 30 days |

Score for Product (backlog minus auto-close and merged-away duplicates):
`score = (priority value + risk boost) / size` — value Highest 8, High 5, Medium 3,
Low 1; boost +3 for a protected label; size = story points (3 when missing, marked
as guessed). Highest score first; ties go to the higher priority, then the older ticket.

## Phases

### 0 — Scope
Parse `$ARGUMENTS`: a team id, or `all` (default). Resolve the keys through the config
(CLAUDE.md resolution rule). If `work.tickets` is none, write "no data for
`work.tickets`" and stop. If `decisions` has no data (none, or a source the script
can't read, such as Markdown records; the script's output then says "no data for
decisions"), say so: no ticket is protected by a decision link, and the auto-close list
may hold tickets a decision still needs.

### 1 — Compute
Run `python scripts/backlog-health.py --json` (add `--team <id>` for one team). Every
count, key list and score in the report comes from its output; do not recount by hand.

### 2 — Read the hits
For each rule with hits, read the tickets it names and add one line of judgment
where it matters: a stale ticket that is still the only record of a known problem,
a duplicate pair that is the same customer complaint logged twice, a "planned" item
that is really an idea. Judgment adds context; it never changes a count or a bucket.

### 3 — Propose
Fill "Proposed actions by key": close (auto-close bucket), revalidate (ask the team
whether it still matters, by a date), merge (pair, direction, why), split (backlog
tickets of 13+ points). Each proposal is for a team lead or Product to accept.

### 4 — Rank for Product
Fill the ranked table from the script's `ranked` list. Mark tickets without
acceptance criteria "not ready". Under the table, one or two sentences on what the
formula over- or under-weights for this backlog (for example, tiny tasks outranking
a critical fix), so Product reads the ranking as an input.

### 5 — Write the report
Fill `templates/backlog-health.md` under the `templates/_header.md` block. Every
number in the summary goes in the Figures table with its Check
(`python scripts/backlog-health.py --fact <id>`). A report for one team scopes both: Fact id
`backlog.<team>.<fact>` (e.g. `backlog.ledger.stale`) and Check
`python scripts/backlog-health.py --team <team> --fact backlog.<fact>`; only the all-teams report uses
the bare `backlog.<fact>`, so two reports of one day never give one id two numbers. Save to
`<output_dir>/backlog-health-<team>-<date>.md`, then run
`python scripts/claims-check.py <report>` and `python scripts/leak-check.py <report>`
and fix any failure before handing it over.

## House rules

- Propose, never act. "Close" in this report means "propose closing".
- A rule's count comes from the script, or it is not in the report.
- Protected work (escalation, security, review actions, decision links) is never an auto-close candidate, however old.
- Keep the person out: say "no owner" or "owner from another team", never who.
- The ranking shows its inputs. A score nobody can recompute is an opinion.
