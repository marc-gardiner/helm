# Decision log reconciliation — 2026-09-01

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `decisions`, `work.tickets`, `code.pull-requests`, `principles`

## Summary
- **Main finding:** One of the two notices of intent is stalled: NOI-003 (ephemeral CI runners) has had no linked activity for 112 days and still asks who owns the spike. One decided record, DEC-004, breaks principle P3 with no logged exception.
- **Headline numbers:** in-flight records — 2 (`decisions`); stale — 1, NOI-003, 112 days idle (`decisions`, `work.tickets`, `code.pull-requests`); records that break a principle — 1, DEC-004 (`decisions`); PR links — 4: 1 released, 1 merged but not released, 1 never merged, 1 not found (`code.pull-requests`)
- **Decisions asked for:** NOI-003: decide, re-own or withdraw (Platform lead, by the next architecture forum). DEC-004: log the P3 exception with an owner and an end date (Ledger lead, before the next Ledger release).
- **Open questions:** NOI-002 links `payments-api#540`, which the code host does not hold: a wrong number, or a PR that was deleted? (NOI-002 owner, Ledger lead). DEC-001's auth-service-v2 change is merged but waits for the auth-v2-cutover release on 2026-09-10, so the decision is not live yet.

## In-flight records

| Record | Kind | Linked tickets (status) | Last activity | Days idle | Flag |
|---|---|---|---|---|---|
| NOI-002 — move payment-intents-api to Platform | notice | LED-132 (To Do) | 2026-08-24 | 8 | active |
| NOI-003 — move CI to ephemeral runners | notice | PLT-208 (To Do) | 2026-05-12 | 112 | **stale** |

Last activity is the latest of the linked tickets and PRs. NOI-003's spike PR (`ci-pipeline#77`) was last touched 2026-05-06, before the ticket, so it does not move the date. Decided records are not in flight and are not scored for staleness.

## PR links

| Record | PR | State (`code.pull-requests`) | Read |
|---|---|---|---|
| DEC-001 — one auth surface | auth-service#418 | merged 2026-08-27, not released (auth-v2-cutover) | the client token exchange is merged but not live until the 2026-09-10 cutover |
| DEC-001 — one auth surface | web-checkout#233 | released 2026-08-04 | web checkout already uses v2 tokens |
| NOI-002 — move payment-intents-api to Platform | payments-api#540 | not found in code.pull-requests | a dangling link: fix the number or drop it |
| NOI-003 — move CI to ephemeral runners | ci-pipeline#77 | open since 2026-05-04, not merged | the spike PR is as idle as its ticket |

## Principle breaks

| Record | Breaks | What the principle asks | On the record? |
|---|---|---|---|
| DEC-004 — defer the Ledger QA backfill | P3 (quality gates block the merge) | a logged exception with an owner and an end date | owner yes; end date no (deferred "to FY27"); no linked ticket |

## Draft page edits (not applied)

| Record | Field | Now | Proposed | Why |
|---|---|---|---|---|
| NOI-003 | status note | proposed | proposed — "no linked activity since 2026-05-12 (PLT-208); decide, re-own or withdraw by the next architecture forum" | 112 days idle; the notice reads as live |
| NOI-003 | open question | "Who owns the spike" | assign the spike to a named Platform engineer, or withdraw the notice | an unowned spike is why PLT-208 and `ci-pipeline#77` have not moved |
| NOI-002 | links | `pr:payments-api#540` | the right PR number, or remove the link | the code host holds no such PR |
| DEC-004 | exception | none | "P3 exception: developers self-test in place of the QA test plan step; owner Ledger lead; ends at the FY27 backfill or 2026-12-31, whichever is first" | P3 needs a logged exception with an owner and an end date |
| DEC-004 | links | none | the ticket that tracks the replacement test plan step | the open question "What replaces the QA test plan step" has nowhere to live |

Most time-sensitive: DEC-004's exception. The decision has been in force since 2026-08-20 with no end date, so the P3 break has no limit.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| decisions.in-flight | in-flight records (status proposed) | 2 | `decisions` | `python scripts/decision-status.py --fact decisions.in-flight` |
| decisions.in-flight-ids | their ids | NOI-002, NOI-003 | `decisions` | `python scripts/decision-status.py --fact decisions.in-flight-ids` |
| decisions.stale | in-flight records idle 90+ days or unlinked | 1 | `decisions`, `work.tickets` | `python scripts/decision-status.py --fact decisions.stale` |
| decisions.stale-ids | their ids | NOI-003 | `decisions`, `work.tickets` | `python scripts/decision-status.py --fact decisions.stale-ids` |
| decisions.last-activity.NOI-003 | NOI-003 last linked activity | 2026-05-12 | `work.tickets` | `python scripts/decision-status.py --fact decisions.last-activity.NOI-003` |
| decisions.idle-days.NOI-003 | NOI-003 days idle | 112 | `work.tickets` | `python scripts/decision-status.py --fact decisions.idle-days.NOI-003` |
| decisions.idle-days.NOI-002 | NOI-002 days idle | 8 | `work.tickets` | `python scripts/decision-status.py --fact decisions.idle-days.NOI-002` |
| decisions.breaks-principle | records that break a principle | 1 | `decisions` | `python scripts/decision-status.py --fact decisions.breaks-principle` |
| decisions.breaks.DEC-004 | principles DEC-004 breaks | P3 | `decisions` | `python scripts/decision-status.py --fact decisions.breaks.DEC-004` |
| decisions.pr-links | PR links in the log | 4 | `decisions` | `python scripts/decision-status.py --fact decisions.pr-links` |
| decisions.pr-released | of those, released | 1 | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr-released` |
| decisions.pr-merged-unreleased | merged, not released | 1 | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr-merged-unreleased` |
| decisions.pr-not-merged | open or closed, not merged | 1 | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr-not-merged` |
| decisions.pr-not-found | not in the source | 1 | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr-not-found` |
| decisions.pr-not-found-ids | which | payments-api#540 | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr-not-found-ids` |
| decisions.pr.auth-service#418 | DEC-001's v2 PR | merged 2026-08-27, not released (auth-v2-cutover) | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr.auth-service#418` |
| decisions.pr.web-checkout#233 | DEC-001's web checkout PR | released 2026-08-04 | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr.web-checkout#233` |
| decisions.pr.ci-pipeline#77 | NOI-003's spike PR | open since 2026-05-04, not merged | `code.pull-requests` | `python scripts/decision-status.py --fact decisions.pr.ci-pipeline#77` |
