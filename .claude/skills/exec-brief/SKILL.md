---
name: exec-brief
argument-hint: "[--audience vp|cto|board|manager] [--period <sprint|month|quarter>] [--private-prep]"
description: >
  Produce an upward status brief for the VP, the CTO, or the board. VP/CTO mode is a recurring
  operational update; board mode is a quarterly strategic pack that leads with the OKR scorecard and
  the cost-vs-growth story and composes okr-review and finops-review. Translates technical progress,
  incidents, and tradeoffs into business language — no engineering jargon above the appendix. Reads
  every source. Manager mode is the director's 30-day insights for their own manager (themes, quick
  wins, risks, capacity, stressors): every figure from scripts/manager-insights.py, the brief built
  only from non-private sources so it passes the share check for the manager. Activate on "exec
  brief", "/exec-brief", "status report for the VP", "board pack", "stakeholder update", "translate
  this for leadership", "brief for my manager", "30-day insights", "monthly update for my boss".
  Produces a report in the configured output_dir.
---

# exec-brief

An upward brief that a reader who was not in the room understands in two minutes,
and that always names the decision being asked for. Saved to
`<output_dir>/exec-brief-<audience>-<date>.md`.

## Does / does not

**Does:** read the department state, pick what matters at the reader's altitude,
translate it into business terms, and state the asks.

**Does not:** use engineering vocabulary above the appendix ("deploy", "PR",
service names, "auth-service"), pad with activity, or bury the ask.

## Definition of done

- [ ] Audience resolved (default VP) and the right template section used.
- [ ] **VP/CTO:** headline (delivery + risk + ask + next governance date) · initiative table with business consequence · reliability in customer terms · decisions needed (incl. any vendor renewal closing this period) · metrics appendix.
- [ ] **Board:** OKR scorecard first · cost-vs-growth paragraph · 3 strategic risks each with a board ask · delivery compressed to two lines.
- [ ] Nothing above the appendix (VP/CTO) or above section 4 (board) contains engineering jargon.
- [ ] **Manager:** header and summary from `templates/_header.md` · 30-day insights in five parts — top themes, quick wins, risks, capacity, stressors — each with an ask or "no action needed" · every figure in the Figures table with a `python scripts/manager-insights.py --fact` (or other script) Check · `python scripts/claims-check.py` passes · `python scripts/share-check.py <report> --share manager` passes (no private source, no person or customer name).
- [ ] Every risk or amber/red item carries either an ask or an explicit "no action needed".
- [ ] Report written to `<output_dir>/exec-brief-<audience>-<date>.md`.

## Data it reads

Everything:

- `metrics.*` — delivery, flow and standards metrics
- `initiatives` — milestones, critical path, launch commitments
- `incidents.postmortems` + `incidents.oncall-rota` — post-mortems and the on-call rota
- `vendors.vendors` — renewals and notice dates
- `calendar.business-events` — the dates the asks are timed against
- `okrs` — the scorecard
- `finops.*` — spend, unit economics, commitments, waste
- `org` — squads, leads, headcount
- `risks.register` — the risks leadership already tracks
- `security.posture` — compliance status and deadlines

Manager mode adds (non-private, so the brief stays shareable):

- `incidents.escalations` — top-priority escalations opened in the 30-day window, by team
- `work.tickets` — escalation share of the last sprint's done work; stuck tickets
- `support.tickets` — the support backlog, rising clusters, small unaddressed fixes
- `checks.claims` + `checks.leak` — the claims check and the leak check the share step runs

Manager mode, `--private-prep` only (a separate private file, never the brief):

- `people.one-on-ones` — the manager's open topics and follow-ups, so the brief answers what they asked
- `commitments.todo` — Marc's own items due to the manager

Plus any free-text "what changed this period" Marc provides.

## Phases

### 0 — Audience & period
Parse `$ARGUMENTS`. `--audience` → vp (default) | cto | board | manager. `--period`
default: sprint for vp, month for cto, quarter for board, the last 30 days for
manager (Marc's own manager, for whom VP mode's sprint view is too narrow). Load
`templates/exec-brief.md` and keep only the matching mode. Manager mode skips phases
2–3 and runs phase 3a.

### 1 — Gather
Read the sources. For board mode, first run the reasoning of `okr-review`
(scorecard + at-risk + confidence check) and `finops-review` (variance + unit
economics + commitment decisions) — you may summarise their outputs rather than
writing their full reports.

### 2 — VP / CTO mode
- **Headline:** 3 sentences — what is on track, the top risk, the one ask. Name
  the next governance date from the calendar.
- **Initiatives:** one row each — status, the business consequence (customers,
  revenue, the plan), the need from the reader. Not the technical detail.
- **Reliability:** incidents this period as customer impact + time + what changed.
- **Decisions needed:** each with options, your recommendation, deadline. Include
  any vendor whose `notice_deadline` falls in or near this period.
- **Appendix:** the DORA table, OKR deltas, spend line. Jargon allowed here only.

### 3 — Board mode
- **OKR scorecard:** the table, then two sentences on the KR that matters most.
- **Cost vs growth:** one paragraph — total vs budget, and the unit-economics
  trend that explains it. Pre-empt "why is the bill up".
- **Strategic risks:** 3 rows — risk, business impact if unmanaged, mitigation
  already in flight, the ask of the board (decision / air cover / none). Draw
  them from `risks.register` and `security.posture`; a compliance exception that
  gates revenue is board-level by default (in the mock data, the SOC 2 exception
  gating ~$800k ARR).
- **Delivery:** two lines. Headline initiative + one predictability metric.

### 3a — Manager mode (30-day insights)
The reader is Marc's manager: they want the pattern, not the log. Five parts, each a
few bullets, each ending in an ask or "no action needed".

1. **Compute.** Run `python scripts/manager-insights.py --json` (window = the 30 days
   up to "today"). It reads only non-private sources. Every number in the brief comes
   from it — or from another script in `scripts/` (for example
   `python scripts/backlog-health.py --fact ...`) — and goes in the Figures table with
   its `--fact` Check. If a key is none, the fact reads "no data for <key>": say so in
   the brief, don't estimate.
2. **Top themes** (2–3): what the 30 days were about, from escalations by team, the
   rising support clusters and the at-risk KRs. Name the cause, not the symptom.
3. **Quick wins** (2–3): small things that would visibly help — small unaddressed
   support fixes, notice deadlines that save money if acted on now.
4. **Risks**: the open register risks and at-risk KRs that the manager would want to
   hear about before anyone else tells them; each with what is being done.
5. **Capacity**: escalation share of the last sprint's done work, department and per
   team — how much planned work the escalations displaced.
6. **Stressors**: where the load lands on people, at team level only — stuck work,
   on-call weeks with no squad, thin on-call pools. Never a person's name or a
   per-person figure.
7. **Share check.** The brief's `Sources:` line lists only the keys above (all
   internal or shareable), so its `Tier:` is internal. Teams and roles only: no
   person ids, no names, no customer names. Run
   `python scripts/claims-check.py <report>` and
   `python scripts/share-check.py <report> --share manager`; fix every failure
   before handing it over.
8. **`--private-prep`** (optional): a second file,
   `<output_dir>/exec-brief-manager-<date>-prep.md`, `Tier: private`, with the
   manager's open topics and follow-ups from `people.one-on-ones` and Marc's due items
   from `commitments.todo`, each citing its source line, mapped to the brief section
   that answers it. It is Marc's prep, never sent; nothing from it is copied into the
   brief.
9. **Deck.** A branded deck is made from the company workspace with its brand skill,
   from this Markdown; Helm does not make it. Say so at the end of the brief.

### 4 — Jargon pass
Re-read everything above the appendix / above section 4. Replace every engineering
term with its business effect. (In the mock data: "auth-service-v2 is 70% done"
→ "the shared sign-in component the new checkout depends on is behind".) If you cannot say it
without the jargon, it belongs in the appendix.

### 5 — Write the report
Put the `Config:` line under the title (manager mode: the full `templates/_header.md`
block). Save to `<output_dir>/exec-brief-<audience>-<date>.md`. If Marc asked for HTML, also
write `<output_dir>/exec-brief-<audience>-<date>.html`.

## House rules

- The reader has ten seconds for the headline. Earn the rest.
- Every amber/red gets an ask or an explicit "no action needed".
- Board mode is outcomes and money. Activity goes in the QBR, not the board pack.
- Manager mode is shareable by construction: if a point needs a private source, it goes in the prep file, not the brief.
