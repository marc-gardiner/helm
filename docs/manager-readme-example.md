# Manager README — Director of Engineering, Helm Engineering (fictional example)

> **Fictional.** This is a filled-in example of `templates/manager-readme.md`,
> written for the made-up department in `mock-data/`. The department's facts come
> from the test data: the principles (`principles`), the meeting rhythm
> (`meetings`), the incident policy (`policies.incident`), the team shape (`org`),
> the lead ladder (`career.lead-ladder`) and the quarter's key results (`okrs`).
> The personal habits (reply times, focus blocks) are invented to show the shape.
> It describes no real person or team.

Last updated: 2026-09-01 · Written for: the four squad leads (Ledger, Platform, Growth, Mobile) · Next review: after the mid-year review cycle

## How I work

- **Reaching me.** Chat for anything that needs an answer today; I reply within the working day. Email for things that can wait a week. If a date or a customer is at risk, call.
- **My week.** I'm always in the daily 15-minute leads standup, the Product / Eng weekly sync and the VP's staff meeting. My 1:1s with you are weekly (one is fortnightly). I keep two focus blocks a week and move them only for an incident.
- **Written first.** Send me the page before the meeting. I read it; the meeting is for the decision.
- **Easy to misread.** When I ask "what would you stop doing?", I'm not saying no. It's test T2, and I ask it of every new piece of work, including mine.

## What I expect from leads

You own, without being asked:

1. **Your squad's delivery**: dates you can stand behind, and the trade-off when they move.
2. **Your people**: a 1:1 rhythm, a written growth plan per report, and real ownership handed out (People development on the ladder).
3. **Quality**: the gate blocks the merge on your repos (P3), and your post-mortems have owned actions with dates.
4. **On-call**: a staffed rota with at least two people who can run your critical systems (P1, P5).
5. **Upward updates**: date risk raised the day you know it, not at the retro.

I don't need status I can read on the board, or my approval for calls that are yours.

## How decisions get made and escalated

- **Yours:** sprint scope, your squad's architecture within an accepted ADR, who works on what.
- **Mine:** cross-squad priority calls (with Product, at the weekly sync), headcount, anything that breaks a principle.
- **Ours:** ADRs at the monthly architecture forum.
- **Written down:** every decision gets a record: the options, the call, the owner, the principle it upholds or breaks, and how we'll know it worked.
- **Tie-breakers:** the principles, by id. P2 (ship small, never more than a week in a batch) and P6 (a capability other teams build on has a platform owner) settle most arguments.
- **Incidents** follow the incident policy: a SEV-1 reaches me within 30 minutes; a P1 escalation gets its first response within an hour and an update at least every four.
- **Disagree and commit:** once it's decided, we all back it in public. It gets reopened when the measure in the record says it isn't working, not when someone is unhappy.

## 1:1s and feedback

- Weekly, 30 to 45 minutes, your agenda first. Put topics in our 1:1 doc before we meet.
- A good 1:1 covers your growth, what's blocking you, and the thing you're worried about. Status goes in the leads standup.
- I give feedback within a week of the thing, specific, and in private. Tell me mine the same way; "you were wrong about X" is welcome.
- Your growth plan is set against the lead ladder, and we look at it once a month.

## What to bring me, and when

| Situation | Bring it | How |
|---|---|---|
| A cross-squad date at risk | The day you know | In the leads channel, with the new date and what it costs the other squads |
| A SEV-1 | Within 30 minutes | Page me, then the incident channel |
| A people concern (someone unhappy, a performance worry) | Before it's a surprise | In our 1:1, or ask for 15 minutes the same day |
| A "no" to Product | Early, with the trade-off | In writing, so I can back you at the weekly sync |
| A principle you want to break | Before you break it | A decision record that names the principle |

## How I measure the department

- **The quarter's key results** (three objectives this quarter: ship the checkout launch, predictable delivery, flat infrastructure cost). I read the scorecard weekly.
- **Delivery and flow:** say/do, change failure rate, lead time, WIP against limit. Squad numbers are yours; the department average is mine.
- **Quality:** escaped defects and whether new code meets the coverage bar.
- **How I use them:** trends, not one sprint. A number starts a conversation; it never ranks people.

## What I'm working on

1. **Getting the checkout launch to GA**, and the weekly cross-squad delivery check our rhythm is missing (no meeting owns it today).
2. **Predictable delivery:** getting change failure rate and lead time back under their lines, starting with P2 and P3.
3. **Cost:** a monthly cost review, which the rhythm doesn't have yet.

Not this quarter: a reorg. I'm writing the case for moving platform-shaped work to a platform owner, and it will come to you as a proposal first.

## How to disagree with me

- In our 1:1, in writing, or in the forum where the decision is being made. After it's decided, use the measure in its record.
- What changes my mind: data, a customer's experience, a principle I'm about to break, or a cost I haven't seen.
- I'll tell you what I decided and why. Pushing back never counts against you; staying quiet when you think I'm wrong does.
