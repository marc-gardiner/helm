---
name: incident-review
argument-hint: "[INC-id|ESC-key|escalations|all]"
description: >
  Audit incident handling across the department: score each post-mortem against a rubric and cite
  the gaps by line, flag on-call coverage holes and single points of failure, check runbook
  coverage, and produce a chase list of what Marc follows up, with whom, by when. Treats
  top-priority escalation tickets as incidents too: policy compliance (pickup, update gaps,
  channel), PIR/RCA action follow-through (done / open / stale / never tracked), alert routing
  (unrouted and noisy alerts, who owns each), the escalation path against the policy's severity
  triggers, on-call cover against booked leave, and cuts by issue type. Reads the incident,
  escalation, review, alert, rota and leave sources directly; every figure comes from
  `scripts/escalation-stats.py`. Activate on "incident review", "/incident-review",
  "audit our post-mortems", "on-call coverage check", "runbook health", "are our post-mortems any
  good", "escalation review", "are we following the escalation policy", "did the PIR actions get
  done", "which alerts go nowhere", "who covers on-call over the holidays". Produces a report in
  the configured output_dir.
---

# incident-review

A check on whether the department is actually learning from incidents, or just
closing them. Saved to `<output_dir>/incident-review-<date>.md` (or
`<output_dir>/incident-review-escalations-<date>.md` for the `escalations` scope).

## Does / does not

**Does:** read the incident docs, escalations, reviews, alerts, rota and leave;
score post-mortems; check escalations against the policy; follow each review action
to its ticket; find routing and coverage gaps; list follow-ups.

**Does not:** write the missing post-mortems, change the rota, re-route an alert,
open or move a ticket, or contact anyone. It tells Marc what to chase; any ticket or
alert change is a **draft** for him to apply.

## Definition of done

- [ ] Report opens with `templates/_header.md` (Config, As of, Tier, Sources) and the Summary block.
- [ ] Every incident in scope scored against the rubric, with each gap cited by the section or line it is missing from.
- [ ] Post-mortems ranked: reference-quality / adequate / deficient / absent.
- [ ] On-call table: pool size per squad, SPOFs, unassigned weeks, lead-escalation collapse.
- [ ] Runbook coverage: which in-scope incidents have a linked, current runbook and which do not.
- [ ] **Escalation compliance**: every escalation against `policies.incident` — pickup breaches, update gaps over the interval, missing channels — each named by key.
- [ ] **Action follow-through**: every PIR/RCA action counted done / open / stale / never tracked, with the ticket (or "no ticket") for each.
- [ ] **Alert routing**: unrouted and noisy alerts named; each alert's owner checked against the ownership claims (and the world-model snapshot, or "no snapshot").
- [ ] **Escalation path**: the policy's severity triggers vs the rota's escalation path, and every escalation picked up later than its trigger.
- [ ] **On-call cover vs leave**: every rota week where the person on call is on leave, and the pools that drop below 4 in the window.
- [ ] **Cuts by issue type** (and team): count, median pickup, median time to resolve, breaches.
- [ ] Chase list: action, who owns it, who Marc asks, by when.
- [ ] Every number is in the Figures table with a `python scripts/escalation-stats.py --fact ...` Check; `claims-check.py` and `drift-check.py` pass.
- [ ] Report written to `<output_dir>/incident-review-<date>.md`.

## Data it reads

- `incidents.postmortems` — the post-mortems (or Slack-thread stand-ins)
- `incidents.oncall-rota` — rota + pools + recent load
- `runbooks` — existing runbooks
- `metrics.dora` — MTTR / CFR context
- `incidents.escalations` — top-priority escalation tickets, treated as incidents
- `policies.incident` — pickup SLA, update interval, channel rule, severity triggers
- `incidents.reviews` — PIR / RCA / retro pages and their actions
- `work.tickets` — the ticket behind each review action
- `alerts.rules` — alert owner, route, fires and actions
- `org.ownership-claims` — who each source says owns each alerted service
- `people.leave` — booked leave, against the rota
- `people.names` — only to match the rota's display names to person ids; names never appear in the report
- `calendar.business-events` — the release freeze window, read against the rota

`org.ownership-claims`, `people.leave` and `people.names` are private-tier keys, so
a report that runs the routing-ownership or leave-cover sections is **private**.
For a version leads can see, run `escalations` without those two sections and
say so in the Summary.

## The rubric

Score each post-mortem 0–2 on each dimension (0 absent, 1 partial, 2 solid):

| Dimension | 2 = solid |
|---|---|
| Root cause depth | A real 5-whys reaching a systemic cause, not a restated symptom |
| Blameless language | Describes systems and gaps, never "X didn't check" |
| Action items | Every item has a named owner and a due date |
| Follow-up | A review date is set (and, if past, notes appended) |
| Runbook | A runbook is linked and was reviewed/updated after the incident |
| Customer impact | Stated explicitly, including "no data loss / no financial impact" when true |

Bands: 10–12 reference · 7–9 adequate · 0–6 deficient · **absent** = no
post-mortem document exists. A pasted chat thread is not a post-mortem: band it
absent whatever it would score (in the mock data, INC-252's thread scores ~4
because the cause is in the chat). A real document that scores 0–3 is still deficient, not absent —
otherwise a weak write-up ranks below no write-up at all.

## The escalation rules (computed by `scripts/escalation-stats.py`)

| Check | Rule |
|---|---|
| Pickup breach | first response − created > `pickup_sla_hours[priority]` (no first response: resolved, or today for an open one) |
| Update gap | longest gap between first response, each update, and resolved (or today for an open one) > `update_interval_hours[priority]`; an update posted after resolution doesn't count |
| Created after the as-of time | an escalation created after today 00:00Z is listed but not measured (no pickup, gap or breach); the script's note names it |
| No channel | priority is in `channel_required` and the escalation has no channel |
| Trigger miss | pickup later than the severity trigger's `within_minutes` |
| Action status | ticket done → **done**; not done and not updated for 30+ days → **stale**; other not-done → **open**; no ticket → **never tracked** |
| Unrouted alert | no owner team and no route |
| Noisy alert | 50+ fires in 30 days and 2 or fewer actioned |
| Leave clash | the week's primary or secondary has leave on any day of that week |

Never compute these by hand. Run the script and copy its values; each figure in the
report gets a Figures row whose Check is `python scripts/escalation-stats.py --fact <id>`
(`--facts` lists every id).

## Phases

### 0 — Scope
Parse `$ARGUMENTS`. An `INC-id` → that one incident. An `ESC-key` → that escalation
(phases 5–10 for it only). `escalations` → phases 5–10 only (the escalation review).
`all` / no argument → every incident in `incidents.postmortems` plus phases 5–10.
Follow the resolution rule in `CLAUDE.md`; a key that is `none` gets "no data for
<key>" and its phase is skipped.

### 1 — Score the post-mortems
Apply the rubric. For every point lost, cite where (in the mock data: "INC-247 — Action items (0):
four actions listed, none has an owner or a date (see the Action items section).")
Rank the set into the four bands.

### 2 — On-call coverage
From `incidents.oncall-rota`: pool size per squad (flag < 4), any week with no squad assigned,
any pool where the lead is one of only two responders (escalation collapse).
Cross-reference `recent_load` — a small pool carrying high incident load is worse.

### 3 — Runbook health
For each in-scope incident, is there a linked runbook, and was it reviewed after
the incident? List incidents with no runbook as gaps.

### 4 — Run the script
`python scripts/escalation-stats.py` (human tables) and `--facts` (every fact id).
Phases 5–10 read from this output only. If the script reports "no data for <key>",
carry that line into the report.

### 5 — Escalation compliance
A table of the escalations that break the policy: key, team, priority, what was
broken, the figure vs the limit (pickup hours vs SLA, longest gap vs interval,
channel missing). Then one line per policy rule with its count. An escalation
linked to an incident (`linked` holds an `INC-` id) is the same event as that
post-mortem: say so, don't count it twice.

### 6 — Action follow-through
Every PIR/RCA action: review, action, ticket (or "no ticket"), status. Counts per
status. **Never tracked** and **stale** are the findings; an action with no ticket is
the worst case because nothing will ever remind anyone. Flag an action whose
absence shows up in a later incident (in the mock data: REV-04's crash-rate alert
was never tracked, and INC-252 was found from store reviews).

### 7 — Alert routing
Unrouted alerts and noisy alerts by id, with fires and actions. For each alert, the
owner the ownership claims give for its service: **agreed**, **conflict** (sources
disagree: name them and who to ask), **no owner**. If a world-model snapshot
(`world-model-<date>.json`, the newest one in `<output_dir>` itself that
`check-snapshot.py` passes, as the script picks it) is there, use its `owner_team` for the service;
otherwise write "no snapshot" — never build ownership from memory. Propose a route
for each unrouted alert as a draft only. A source that is `none` for an alerting
system (only one alert source may be connected) is listed as "no data for <key>".

### 8 — Escalation path
For each severity in `policies.incident`: who it pulls in and how fast, the
escalations at that severity, and any picked up later than the trigger. Compare
the policy's path with the rota's `escalation_policy` and name any step the rota
reaches later than the policy demands (e.g. a SEV-1 must reach the director in 30
minutes, but the rota only gets there after the squad lead at 30 minutes).

### 9 — On-call cover vs leave
Every rota week where the primary or secondary is on leave, with the leave dates;
each unassigned week; and per week, how many of each pool's responders are
available (flag under 4). Name the release freeze from `calendar.business-events`
and the rota weeks inside it (the script's `oncall.freeze-window` and
`oncall.freeze-weeks`), so holiday and freeze cover is read together. With no data
for that key, or no freeze scheduled, say the window is unknown; never take it from
memory.

### 10 — Cuts by issue type
Escalations by type and by team: count, median pickup, median time to resolve,
breaches. One sentence on what the cut shows (the type or team that carries the
breaches or the long resolves).

### 11 — Chase list
Everything that needs to happen, as a table: action, the owner who should do it,
the person Marc asks to make it happen, and a by-when. Order by risk. Where a
post-mortem is absent or deficient, the chase item is to write (or rewrite) it
using `templates/post-mortem.md`. Each never-tracked action becomes "raise a
ticket" (a draft), each unrouted alert "agree an owner and route".

### 12 — Write the report
Open with `templates/_header.md`: Config, As of, the Tier (strictest of the keys
read: private when `org.ownership-claims`, `people.leave` or `people.names` was read),
Sources, then the Summary. End with the Figures table, then run
`python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>`
and fix anything they flag. Save to `<output_dir>/incident-review-<date>.md`. End
with the single most important follow-up and why.

## House rules

- Cite the gap, don't just assert it — name the section or line, or the escalation key.
- "Absent" is a valid and important score. A missing post-mortem is a finding, not a blank.
- A two-person on-call pool is always a finding, even if it has not failed yet.
- Every figure comes from `scripts/escalation-stats.py`; none is computed in the text.
- People appear as ids, never display names; never repeat a `customer` or
  `customer_impact` field (private-only) in this report.
