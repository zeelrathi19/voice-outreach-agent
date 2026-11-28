# Compliance

Not legal advice. This is why the system is consent-first.

| Where | Rule that matters | What the system does |
|---|---|---|
| United States | TCPA: AI-generated voices count as "artificial" (FCC, 2024), so calls to mobiles need prior express consent | Phone only after consent; otherwise email invite |
| UK and EU | PECR and GDPR: unsolicited automated calls need prior consent; personal data needs a lawful basis | Phone only after consent; business emails only, opt-out in every message |
| India | TRAI TCCCPR: commercial calls are regulated; DND preferences must be respected | Phone only to warm leads already in conversation, recruiters who shared their number for hiring (tier `recruiter`), office lines the company publishes on its own site (`published_line: true`), or with consent |

Everywhere:

- The agent discloses it is an AI at the start of every call.
- Any opt-out is final and recorded in the suppression list.
- Only a name, a work email and a time window are collected.
- Voicemail is never left.
- Calls go out only on the recipient's local weekdays and inside the calling windows in `config/settings.yaml`.
- Call logs stay local and out of git.
