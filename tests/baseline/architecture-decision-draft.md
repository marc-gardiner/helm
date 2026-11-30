# DEC-004 — Defer the Ledger QA backfill to FY27

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `decisions`, `principles`, `okrs`

## Summary
- **Main finding:** The recorded decision (defer the backfill; developers self-test) breaks P3. It can stand only with a logged exception that has an owner and an end date, and a replacement for the QA test plan step.
- **Headline numbers:** none computed; the record's measure is "Ledger escaped defects back under 3 per sprint" (`decisions`).
- **Decisions asked for:** confirm the P3 exception's end date (Ledger lead, with the director, before the next Ledger release).
- **Open questions:** what replaces the QA test plan step (from the record's `open[]`).

- **Status:** accepted (decided 2026-08-20)
- **Decision record:** DEC-004
- **Teams affected:** Ledger

## Context

Ledger's QA engineer role is open. The question on the record: backfill the role this quarter, or defer to FY27 and have developers self-test. The record's measure is Ledger escaped defects back under 3 per sprint. Department change failure rate is 18% against a 15% target (O2-KR2), and the key result's note puts Ledger's rise from 8% to 22% down to falling coverage.

## Options

### Option A — Backfill now
- **Pros:** restores the tester entry and exit steps; upholds P3.
- **Cons:** a hire this quarter; ramp time before it helps.
- **Cost / effort:** one QA engineer's cost from this quarter.

### Option B — Defer to FY27; developers self-test (decided)
- **Pros:** no spend this quarter.
- **Cons:** the QA test plan step has no owner; breaks P3 unless an exception is logged.
- **Cost / effort:** developer time on self-testing, not yet sized.

## Decision

Option B stands, on one condition: a P3 exception is logged with an owner (Ledger lead) and an end date (the FY27 backfill, or 2026-12-31 if that comes first).

## Consequences

- Easier: no new spend this quarter.
- Harder: every Ledger release runs without a tester; CFR on the payment path stays exposed.
- Has to change: the release checklist's tester-entry step gets a named self-test owner.

## Shift-left gate

A Ledger change is not done until its developer-written test plan is reviewed by a second Ledger engineer before merge.

## Principles check

| Principle | Stance | Why |
|---|---|---|
| P3 | breaks | developers self-test in place of the QA test plan step, which bypasses a quality gate |
| P5 | n/a | not about who can lead changes to a system |

- **Decision record:** DEC-004
- **Breaks:** P3 — needs a logged exception: owner Ledger lead, end date the FY27 backfill or 2026-12-31, whichever comes first.
- **T1 — key result moved:** O2-KR2 (change failure rate at or below 15%). This decision risks moving it the wrong way; we'll know within one quarter from Ledger's escaped defects per sprint (target under 3).
- **T2 — stop or defer:** defers the QA backfill to FY27; Ledger developers stop shipping without a second-engineer test-plan review.
