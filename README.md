# voice-outreach-agent

A consent-first job search system that uses an AI voice agent to open conversations with
hiring teams, then hands every real conversation to the candidate.

It is built as a small, auditable pipeline: leads are ranked, every call passes a policy gate
(local calling hours, attempt limits, consent rules, opt-outs), the agent is defined as code,
and every finished conversation flows back into a report that tells you what to fix next.

## How it works

```mermaid
flowchart LR
    L[leads.csv] --> R[rank]
    R --> G{policy gate}
    G -- allowed phone --> D[dial via ElevenLabs batch]
    G -- cold or abroad --> I[email invite with talk-to link]
    D --> A((voice agent))
    I --> A
    A --> S[sync outcomes + evaluations]
    S --> DB[(SQLite log)]
    DB --> P[report: funnel, quality, follow-ups]
    S --> RV[review: gaps, evidence, ledger]
    RV -. structural fix .-> A
    P -. prompt and list changes .-> L
    P -. prompt changes .-> A
```

| Who | Does |
|---|---|
| Voice agent | The candidate's disclosed AI twin: introduces them, asks if they're hiring, earns an intro call |
| Candidate | Takes every real conversation, sends resumes, attends meetings |
| Code | Ranks leads, enforces the policy gate, dials, syncs, reports |
| Operator | Approves each batch, reviews the weekly report, edits prompt and list |

## Quickstart

```bash
pip install -e ".[dev]"
cp config/candidate.example.yaml config/candidate.yaml   # your facts (gitignored)
cp .env.example .env                                     # your keys (gitignored)
cp data/leads.example.csv data/leads.csv                 # your leads (gitignored)

outreach agent --voice-id <id>            # render the agent config
outreach agent --voice-id <id> --deploy   # create or update it on ElevenLabs
outreach plan                             # who is callable now, and why others are not
outreach call --limit 5                   # dry run; add --confirm to dial
outreach sync                             # pull outcomes after calls finish
outreach review                           # rank gaps across calls, track fixes and regressions
outreach invites --link <talk-to-link>    # invite emails for leads we must not cold-call
outreach report                           # funnel, credits per meeting, quality, follow-ups
outreach export                           # contacts sheet: email, number, slot, feedback (CSV)
```

`pytest` and `ruff check .` run in CI.

## Layout

```
agent/        system prompt, first message, analysis schema (the agent as code)
config/       candidate facts and settings (examples committed, real files ignored)
src/outreach/ config, models, leads, compliance, personalize, store, pipeline, report, export, cli
docs/         spec, decisions, architecture, playbook, compliance, setup
tests/        policy gate, leads, personalization, agent payload, reporting
```

## Docs

- [Spec](docs/spec.md): persona, call flow, inputs and outputs, quality bar, brief template
- [Decisions](docs/decisions.md): what was decided, why, and the trade-off
- [Architecture](docs/architecture.md): modules, data flow, the agent as code
- [Playbook](docs/playbook.md): rules, roles, pilot phases and success gates
- [Compliance](docs/compliance.md): why calls are consent-first, by country
- [Setup](docs/setup.md): phone line, voice clone, languages and credit use

## License

MIT
