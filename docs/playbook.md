# Playbook

## Rules

1. The agent is the candidate's disclosed AI twin: it says it is an AI version of the
   candidate in its first sentence, every time, and whenever asked.
2. A "no" ends it: the number goes on the suppression list and is never called again.
3. Phone only where the policy gate allows: warm leads and recruiters in India, office lines a
   company publishes on its own site, and anyone who agreed to a call.
   Everyone else gets an email invite with the talk-to link and chooses whether to talk.
4. Calls only on Mon to Fri, 10:30 to 13:00 and 14:30 to 18:00 in the recipient's time,
   at most 2 attempts 3 days apart, at most 10 a day.
5. The agent states only facts from the candidate file. Unknowns go to the candidate.
6. Every batch is approved by the operator before it dials.
7. Indian companies get a warmer, more accommodating tone: lead with respect for their
   time, offer email first, never press.

## Roles

| Role | Owns |
|---|---|
| Candidate | Facts in the candidate file, every follow-up within a day, meetings |
| Operator | Lead list, batch approval, weekly report review, prompt changes |
| Voice agent | Opening, one next step, structured outcome |
| Code | Gate, dialling, sync, report |

## Targeting

Funded startups (seed to Series C) and recruiters hiring for ML engineer, AI engineer,
data scientist or data analyst roles, ranked by: voice AI and agent companies first (they find this approach
interesting and it is a live demo of their own space), then applied computer vision, then
LLM tooling. Warm leads (existing conversations) always rank above cold.

## Pilot

| Phase | What | Gate to move on |
|---|---|---|
| 0. Internal | Candidate and operator talk to the agent from the web link; regression tests pass | All eight evaluation criteria pass on 10 internal calls |
| 1. Pilot | About 10 warm calls and about 15 web invites over two weeks | At least 30% of real conversations end positive, zero complaints |
| 2. Rollout | About 25 a week, one prompt or list change per week | Positive rate holds; any complaint pauses everything |

Stop immediately on any complaint, and review before resuming. Watch credits per meeting
in the report; if it rises two weeks running, fix the prompt or the list before scaling.

See [spec](spec.md) for the call flow and [decisions](decisions.md) for why it is this way.
