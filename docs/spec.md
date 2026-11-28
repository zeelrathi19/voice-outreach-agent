# Spec

The single source of truth for how the agent behaves and how work on it is briefed.
Code and prompt follow this file; when they disagree, fix them or change this file first.

## Persona

- The agent is the candidate's **disclosed AI twin**: it speaks in first person, in the
  candidate's cloned voice. "I" means the candidate.
- Its first sentence says it is an AI ("This is <name>'s AI twin, calling in her own voice"),
  and it says so again whenever asked. It never claims to be the human candidate.
- Tone: a sharp, warm young engineer. Confident, natural, never a salesperson.

## Call flow

| Step | Agent does | Max length |
|---|---|---|
| 1. Open | AI disclosure, a short intro of the candidate's experience, then "Are you hiring for people with this kind of experience?" | about 20 s |
| 2. Yes or maybe | One or two facts that match what they said, then ask for a 15-minute call | under 25 words a turn |
| 3. Hesitation | Persuade once with something concrete, then accept the answer | one turn |
| 4. No | Ask once about adjacent roles (data science, analyst) or a referral; otherwise offer to email the resume | one turn each |
| 5. Schedule | Ask which **day** suits them, then morning or afternoon. Never offer clock times or describe availability | |
| 6. Agenda | Propose one line (my relevant work, their team's needs, next steps), then ask whether they want anything covered or a first interview round | two turns |
| 7. Details | Name and role, where to send the resume (see Email), best number, one light question if they're relaxed | one at a time |
| 8. Close | Say exactly what happens next, then end the call | |

A "no thanks" or "don't call again" ends the call at once and suppresses the number.

## Their place and time

Each phone call gets the lead's country, time zone and local day, date and time. The opening greets for their time of day. Days and morning or afternoon are always in their time zone, and the agent says "your time" outside India. The candidate is in IST and works across time zones.

## Off-script and unknowns

The agent follows small talk or side questions for a turn or two using only the prompt's facts, then steers back. Anything the facts don't cover gets "I'll get back to you by email or a call, whichever you prefer"; it lands in `open_questions` and the report's follow-ups. The agent never says "the real me".

## Email

Spelled-out addresses are the least reliable thing on a call, so the agent avoids them:

1. If research found an address for the lead (`email` in the lead file), the agent asks
   "Should I send it to <address>, or is there a better address?" A yes settles it.
2. Otherwise it asks only for the part before the @, then "And that's at <company domain>?"
   (from the lead's email or website). It asks for the domain only when neither is known.
3. It reads the address back once. If it is still unclear, it falls back to the known
   address or LinkedIn rather than looping.
4. After the call, `outreach sync` turns spoken forms ("at the rate", "dot") into a written
   address and flags any that don't look valid, so nothing is sent to a guessed address.

## Inputs and outputs

| | Where | Notes |
|---|---|---|
| Candidate facts | `config/candidate.yaml` (gitignored) | Only source of claims; rendered into `agent/system_prompt.md` |
| Rules | `config/settings.yaml` (gitignored) | Call days, windows, caps, per-country phone rules |
| Leads | `data/leads.csv` (gitignored) | Tier, consent, `published_line`, language |
| Per-call values | ElevenLabs dynamic variables | `opening`, company, contact, angle, country, time zone, local time, known email, number source |
| Outcomes | `data/outreach.db` via `outreach sync` | Outcome, data collection, evaluations |
| Report | `outreach report` | Funnel, cost per meeting, evaluation pass rates, objections, follow-ups |

## Quality bar

Each behaviour has a post-call evaluation in `agent/analysis.yaml` and, where it is code, a
unit test: AI disclosed, respected a no, stayed factual, concise, mirrored language,
details collected, days not slots, next step secured. Any criterion under 80% in the report
means the prompt gets reviewed before the next batch.

## Follow-up calls
A lead with `applied_for` set is a follow-up on an application. The opening names the role and asks for the contact (or whoever handles that hiring) instead of pitching; on the call the agent asks where the application stands, then for the 15-minute call.

## Review loop

`outreach sync` keeps each finished conversation (gitignored) and `outreach review` reads
them all. Each call becomes signals: words per turn, share of the talking, questions per turn,
pauses before a reply, interruptions, repeated lines, banned phrases, and whether the flow
steps happened (ask after a yes, agenda on a booking, email on a positive outcome). Failed
evaluations come in with their rationale.

Rules turn signals into gaps. A gap names the part of the system to change (a Flow step,
a guardrail, a turn-taking setting), not the sentence to patch, and carries quoted evidence.
Gaps rank by severity times how many calls show it, so one odd call doesn't drive a change.

A ledger tracks each gap across reviews: open, fixed (`outreach review --fixed <id>` after
the change is made and logged here), cleared when it stops appearing, and regressed when a
fixed gap comes back. A regression means the fix was a patch, so the next change goes a level
deeper. The loop is: batch, sync, review, change the top gap, log it, next batch.

## Efficiency

- Turns under 25 words; prompt kept under 7,000 characters (a test enforces it).
- A 10-minute safety limit so a good conversation is never cut off; hang up after 15 s of
  silence; a short filler covers thinking time.
- Flash TTS models; the cheapest LLM that passes the evaluations.
- No paid test calls without the operator's yes. Local tests are free and run in CI.

## Brief template

Every change request to the agent or a helper uses this shape, and nothing else:

```
Goal:    one sentence, the outcome that matters
Inputs:  files, ids or messages it needs, by name
Output:  exactly what comes back (file, diff, table), and how it is checked
Limits:  what it must not do (spend, send, call, commit secrets)
```
