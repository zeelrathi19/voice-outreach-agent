# Architecture

## Principles

- **Consent before calls.** The policy gate decides; nothing dials without `--confirm`.
- **The agent is code.** Prompt, first message and analysis schema live in `agent/` and are
  rendered from candidate facts, so a change is a reviewed diff, not a dashboard edit.
- **Every call teaches.** Outcomes and evaluation scores come back as structured data and
  drive the next prompt or list change.
- **No secrets or personal data in git.** Keys come from the environment; candidate facts,
  leads and the call log are gitignored.

## Modules (`src/outreach/`)

| Module | Responsibility |
|---|---|
| `config` | Typed settings and candidate facts from YAML; env keys |
| `models` | `Lead`, `Attempt`, `Outcome` (with `positive` and `final` sets) |
| `leads` | Load and validate CSV, dedupe by company, score and rank |
| `compliance` | The policy gate: consent by country, local windows, attempt limits, opt-outs |
| `personalize` | Phone opening, runtime variables, invite email |
| `agent_config` | Render the prompt and build the ElevenLabs agent payload |
| `elevenlabs` | Thin HTTP client: agent upsert, batch calls, conversations |
| `store` | SQLite log of attempts and outcomes |
| `pipeline` | `plan`, `dial`, `sync`, `apply_analysis` |
| `report` | Markdown digest: funnel, outcomes, agent quality, objections, follow-ups |
| `cli` | `outreach plan | agent | call | sync | invites | report` |

## The agent as code

`agent/system_prompt.md` uses two kinds of placeholders:

- `${...}` is filled at deploy time from `config/candidate.yaml` (name, facts, answers).
- `{{...}}` is an ElevenLabs runtime variable, set per call (company, contact, why this fit).

Web-link conversations have no per-lead variables, so the agent asks which company the person
is with and records it as `company_said`.

## Feedback loop

`agent/analysis.yaml` defines what is extracted from each conversation (outcome,
interest, email, meeting window, referral, objection) and five evaluation criteria
(AI disclosed, respected a no, stayed factual, concise, next step secured). `sync` stores
them; `report` flags any criterion passing under 80% and lists the top objections. The
weekly loop is: read the report, change one thing in the prompt or the list, redeploy, compare.

Regression tests on ElevenLabs cover the same behaviours and are re-run before each change
goes live.
