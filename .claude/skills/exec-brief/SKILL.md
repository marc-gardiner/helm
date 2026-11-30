---
name: exec-brief
argument-hint: "[--audience vp|cto|board] [--period <sprint|month|quarter>]"
description: >
  Produce an upward status brief for the VP, the CTO, or the board. VP/CTO mode is a recurring
  operational update; board mode is a quarterly strategic pack that leads with the OKR scorecard and
  the cost-vs-growth story and composes okr-review and finops-review. Translates technical progress,
  incidents, and tradeoffs into business language — no engineering jargon above the appendix. Reads
  every source. Activate on "exec brief", "/exec-brief", "status report for the VP", "board pack",
  "stakeholder update", "translate this for leadership". Produces a report in the configured output_dir.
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

Plus any free-text "what changed this period" Marc provides.

## Phases

### 0 — Audience & period
Parse `$ARGUMENTS`. `--audience` → vp (default) | cto | board. `--period` default:
sprint for vp, month for cto, quarter for board. Load
`templates/exec-brief.md` and keep only the matching mode.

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

### 4 — Jargon pass
Re-read everything above the appendix / above section 4. Replace every engineering
term with its business effect. (In the mock data: "auth-service-v2 is 70% done"
→ "the shared sign-in component the new checkout depends on is behind".) If you cannot say it
without the jargon, it belongs in the appendix.

### 5 — Write the report
Put the `Config:` line under the title. Save to `<output_dir>/exec-brief-<audience>-<date>.md`. If Marc asked for HTML, also
write `<output_dir>/exec-brief-<audience>-<date>.html`.

## House rules

- The reader has ten seconds for the headline. Earn the rest.
- Every amber/red gets an ask or an explicit "no action needed".
- Board mode is outcomes and money. Activity goes in the QBR, not the board pack.
