# Decision log

Newest first. Each entry: what was decided, why, and what it costs.

| Date | Decision | Why | Trade-off |
|---|---|---|---|
| 2026-11-28 | First review fixes: intro capped at 25 words (validated), one fact per pitch turn, varied reactions, ask for a personal address after a shared inbox | The first real call opened with 66 words, ran at 94% agent talk, said perfect or awesome four times and settled on info@ | Less said up front; the rest comes up when they ask |
| 2026-11-28 | Review loop with a gap ledger (`outreach review`) | Fixes should target the part of the system that caused a gap, with evidence across calls, and a fix that doesn't hold should show up as a regression | Transcripts are kept locally (gitignored); rules are heuristics, so a human reads the top gap before changing anything |
| 2026-11-28 | Agenda step after the day is set: one-line proposal, then "anything to cover, or a first interview round?" | A meeting with a stated purpose is easier to accept and prepares the candidate | One more turn per booked call |
| 2026-11-28 | Country, time zone and local date per call; greeting and days in their time | Calls go abroad; "Tuesday morning" must mean their morning | Prompt budget raised from 7,000 to 7,500 characters |
| 2026-11-28 | Defer unknowns to an email or call, logged as `open_questions` | Guessing breaks trust; a promised answer is a second touchpoint | Needs a human follow-up |
| 2026-11-28 | Never say "the real me"; the profile-feedback question became an optional light question | Both sounded odd on a live call | Less profile feedback collected |
| 2026-11-28 | Opening says "<name>'s AI twin" instead of "an AI version of me" | The old line sounded awkward; disclosure itself stays | |
| 2026-11-28 | Call limit raised from 200 s to 600 s | A conversation that is going well should never be cut off | A stuck call costs more; the 15 s silence hang-up still ends dead calls |
| 2026-11-28 | Confirm a researched email instead of asking callers to spell one | Spelled addresses mis-transcribe; a yes to a known address is reliable | Needs an address or domain per lead; sync flags unclear ones |
| 2026-11-28 | Report shows estimated credits per positive outcome and per meeting | Return on spend is the number that decides whether to scale | Uses a measured rate (about 8 credits per second), not the bill |
| 2026-11-28 | Agent speaks as the candidate's disclosed AI twin, in first person | More personal and authentic than a third-party assistant | Must disclose in the first sentence and whenever asked; never passes as the human |
| 2026-11-28 | Pitch first, then "are you hiring for this?", not discovery questions | Fitting a profile to their needs on the fly sounded generic and slow | Less tailored opening; one or two matching facts follow their answer |
| 2026-11-28 | Scheduling asks for a day and morning or afternoon only | Offering exact slots sounded scripted and over-committed the candidate | The candidate confirms the exact time by email |
| 2026-11-28 | Experience stated as about two years in AI and ML, including an internship | Accurate to the resume; avoids overstating | |
| 2026-11-28 | Faster turns: speculative turn, 6 s turn timeout, 1.5 s filler | Long pauses broke the conversational feel and cost credits | Slightly higher chance of talking over a slow speaker |
| 2026-11-28 | Office numbers a company publishes on its own site are callable in India (`published_line`) | The company invites contact on that line | Gatekeepers answer; the agent asks once for the hiring team |
| 2026-11-27 | Calls Mon to Fri, 10:30 to 13:00 and 14:30 to 18:00 local, max 10 a day | Business hours, away from lunch; small daily batches keep feedback tight | Fewer calls per week |
| 2026-11-27 | English, Hindi and Hinglish with per-turn mirroring | Indian hiring teams switch languages mid-call | Hindi uses the multilingual flash model |
| 2026-11-27 | Consent-first gate; cold or abroad leads get an email invite instead of a call | Respect and local rules on unsolicited calls | Smaller callable list |
| 2026-11-28 | Leads with an open application (`applied_for`) get a follow-up call, not a pitch | Calling about an application already in their inbox is warmer and more credible than a cold intro | Opening asks for the named contact or whoever hires; no intro on the first turn |
