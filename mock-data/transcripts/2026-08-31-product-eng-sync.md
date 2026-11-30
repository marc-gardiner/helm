---
date: 2026-08-31
title: Product / Eng weekly sync
organizer: pm-lee
attendee_ids: pm-lee, marc, priya-raman, tomas-guerrero, kai-nakamura, dana-whitfield
transcript_path: transcripts/2026-08-31-product-eng-sync.md
source: meeting-tool recording 2026-08-31 12:00, auto-transcript
fact: 7 | auth-service-v2 integration is due 2026-09-11 with about two days of buffer.
fact: 12 | The launch date stays 2026-09-22; the fallback is 2026-10-06 only if auth-service-v2 misses 2026-09-11.
fact: 18 | Finance moved the FY27 budget pre-read to 2026-09-23, so the headcount ask is needed by 2026-09-23, not 2026-09-30.
fact: 21 | The dashboard-latency support cluster grew again last week.
---

001 [00:00:04] pm-lee: Okay, let's start. Three things: launch, the budget timeline, and the support clusters.
002 [00:00:15] pm-lee: Launch first. Where are we on the critical path?
003 [00:00:22] tomas-guerrero: auth-service-v2 is in integration testing with Ledger now.
004 [00:00:31] priya-raman: Our side of payment-intents is ready. We are waiting on the token exchange from Platform.
005 [00:00:44] marc: What does the buffer look like if anything slips?
006 [00:00:50] tomas-guerrero: Thin. We had a week, we used most of it on INC-247.
007 [00:01:02] tomas-guerrero: Integration is due 2026-09-11. That leaves about two days before the go/no-go prep.
008 [00:01:15] kai-nakamura: Mobile needs the contract frozen by Friday or we can't get the app build through review.
009 [00:01:24] pm-lee: So do we hold the date or move it now?
010 [00:01:30] marc: Hold it. Moving now costs the campaign, and we still have a real path.
011 [00:01:41] pm-lee: Agreed, with a trigger.
012 [00:01:44] marc: Decision: the launch stays 2026-09-22. We fall back to 2026-10-06 only if auth-service-v2 misses 2026-09-11.
013 [00:01:58] pm-lee: Good. Tomás, can you post status every day until launch?
014 [00:02:03] tomas-guerrero: Yes. Action on me: a daily auth-service-v2 status in the checkout channel until launch.
015 [00:02:12] marc: Priya, can you confirm the payment-intents contract freeze for Kai?
016 [00:02:17] priya-raman: Action on me: confirm the contract freeze in writing by 2026-09-04.
017 [00:02:29] pm-lee: Next, the budget timeline. One change from Finance.
018 [00:02:35] pm-lee: They moved the FY27 pre-read to 2026-09-23. Morgan wants the headcount ask by then, not the 30th.
019 [00:02:47] marc: Noted. That pulls my draft forward a week.
020 [00:02:55] pm-lee: Last, support. Dana, the dashboard one.
021 [00:03:01] dana-whitfield: Dashboard latency grew again last week. It is the N+1 query; nobody has picked it up.
022 [00:03:12] pm-lee: I'll rank it against the funnel work before next week's sync.
023 [00:03:20] pm-lee: That's time. Thanks all.
