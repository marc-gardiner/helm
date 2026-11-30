---
name: leads-note
argument-hint: "[--since YYYY-MM-DD] [--days 14]"
description: >
  Draft the weekly note from Marc to his team leads — the downward companion to exec-brief, the
  "comms cascade": a one-line headline, decisions made, what Marc needs from each lead (who, by when),
  what's coming up in the next 14 days, and a short FYI. One page, teams and roles only, built only
  from sources that may be shared with the leads, and checked with the share step before it is
  final. A draft only: Helm never sends it. Activate on "leads note", "/leads-note", "weekly note to
  the leads", "weekly update to leads", "comms cascade", "draft my update to the team leads".
  Produces a draft in the configured output_dir.
---

# leads-note

The weekly note Marc sends his leads, drafted. One file to
`<output_dir>/leads-note-<date>.md`, using `templates/leads-note.md`.

## Does / does not

**Does:** gather the week's decisions, the asks of each lead, and the next 14 days
from shareable and internal sources; write a one-page draft; run the share step on
it.

**Does not:** send, post or schedule the note. It does not read private sources
(the TODO list, 1:1 files, transcripts, people dates, leave, the names map), so
nothing private can reach it, and it never names a person.

## Definition of done

- [ ] Opens with `templates/_header.md`. **Tier is internal or shareable, never private**; `Sources:` lists only keys whose tier is not private.
- [ ] Headline: one line.
- [ ] Decisions made since the last note, each with its record id.
- [ ] What I need from you: who (a squad lead, or all leads), what, by when — from `scripts/leads-note-inputs.py`.
- [ ] Coming up: the next 14 days from `scripts/ops-dates.py --max-tier internal --horizon 14` (the items that touch the leads).
- [ ] FYI: at most three lines.
- [ ] **One page**: at most 450 words before the Figures table.
- [ ] Teams and roles only. No person's name or id anywhere.
- [ ] Ends with the Figures table; `claims-check.py` and `drift-check.py` pass.
- [ ] **`python scripts/share-check.py <draft> --share leads` passes.** If it fails, fix the draft (remove the name or the private source) and run it again; never hand over a draft that fails.

## Data it reads

- `org` — squad names and leads, so people become roles ("Ledger lead")
- `decisions` — decisions made since the last note
- `release.checklists` — upcoming releases with no go/no-go owner or no rollback step
- `credentials.expiry` — credentials the squads must rotate soon
- `quality.adr-log` — ADR decisions due in the next 14 days
- `initiatives` — blocked milestones and launch dates
- `incidents.oncall-rota` — on-call weeks with no squad
- `calendar.business-events` + `calendar.events` + `vendors.vendors` + `finops.commitments` — the dated items for Coming up (through `ops-dates.py --max-tier internal`)
- `checks.leak` — the leak check the share step runs on the draft

## Phases

### 0 — Window
`--since` (default: today minus 14 days) for decisions; `--days` (default 14) for
asks and Coming up. Today is the config's `today`, or the real date.

### 1 — Gather
Run `python scripts/leads-note-inputs.py --json` (with `--since` / `--days` and
`--config` if set). It reads only the keys above, turns owner ids into roles, and
returns the decisions made, the asks by team, and the Coming-up items. Every
count in the draft comes from its facts. Do not open a private source to add
colour; if something the leads need lives only in a private source (a 1:1, the
TODO list, a transcript), leave it out and tell Marc in your reply, not in the note.

### 2 — Write the draft
Fill `templates/leads-note.md`:
- **Headline** — the one thing the leads must not miss this week.
- **Decisions made** — each decision and what changes for the leads.
- **What I need from you** — one row per ask; merge the same ask to two leads into one row.
- **Coming up** — the dated items in the next 14 days that need a lead or change their week; say how many there are in all.
- **FYI** — at most three lines.
Write teams and roles, never names or person ids. Keep it to one page.

### 3 — Check and save
Save to `<output_dir>/leads-note-<date>.md`. Run, in order:
`python scripts/claims-check.py <draft>`, `python scripts/drift-check.py <draft>`,
`python scripts/share-check.py <draft> --share leads`. Fix and re-run until all
three pass. Tell Marc the draft's path; he edits and sends it himself.

## House rules

- Draft only. Helm never sends, posts or schedules the note.
- No private source, ever: the share step must pass on the draft as written.
- Teams and roles, not people. "Ledger lead", not a name or an id.
- One page. If it doesn't fit, cut FYI first, then Coming up, never the asks.
- Every ask has a who and a by-when, or it isn't an ask.
