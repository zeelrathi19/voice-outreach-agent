"""Command line: `outreach plan | agent | call | sync | review | invites | report | export`.

Nothing is dialled without `call --confirm`. Plans and dry runs are the default.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import pipeline, review
from .agent_config import build_payload
from .config import env, load_candidate, load_settings
from .elevenlabs import ElevenLabs
from .export import rows, write_csv
from .leads import load_leads, score
from .personalize import invite_email
from .report import digest
from .store import Store


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="outreach", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="show who is callable now and why others are not")
    a = sub.add_parser("agent", help="render the agent config, or deploy it with --deploy")
    a.add_argument("--voice-id", default="", help="ElevenLabs voice id")
    a.add_argument("--deploy", action="store_true")
    c = sub.add_parser("call", help="dial the callable leads (dry run unless --confirm)")
    c.add_argument("--limit", type=int, default=5)
    c.add_argument("--confirm", action="store_true", help="actually place the calls")
    sub.add_parser("sync", help="pull finished call outcomes from ElevenLabs")
    r = sub.add_parser("review", help="read saved calls, rank gaps, track them across reviews")
    r.add_argument("--fixed", metavar="GAP_ID", help="mark a gap fixed after changing the system")
    i = sub.add_parser(
        "invites", help="print web-call invite emails for leads we must not cold-call"
    )
    i.add_argument("--link", required=True, help="the agent's shareable talk-to link")
    sub.add_parser("report", help="funnel, agent quality and follow-ups")
    x = sub.add_parser("export", help="write the contacts sheet (emails, numbers, feedback) as CSV")
    x.add_argument("--out", default="data/contacts.csv")
    args = p.parse_args(argv)

    settings, candidate = load_settings(), load_candidate()
    store = Store(settings.paths.db)
    leads, errors = ([], []) if args.cmd == "agent" else load_leads(settings.paths.leads)
    for e in errors:
        print(f"skipped {e}", file=sys.stderr)
    now = pipeline.utc_now()

    if args.cmd == "plan":
        for d in pipeline.plan(leads, store, settings, now):
            status = "CALL" if d.allowed else "skip"
            print(f"{status:4} {score(d.lead):>2}  {d.lead.company:<28} {'; '.join(d.reasons)}")

    elif args.cmd == "agent":
        payload = build_payload(settings, candidate, args.voice_id)
        if not args.deploy:
            print(json.dumps(payload, indent=2))
            return 0
        api = ElevenLabs(env("ELEVENLABS_API_KEY"))
        agent_id = api.upsert_agent(payload, agent_id=os.environ.get("ELEVENLABS_AGENT_ID", ""))
        print(f"agent deployed: {agent_id}")

    elif args.cmd == "call":
        decisions = [d for d in pipeline.plan(leads, store, settings, now) if d.allowed][
            : args.limit
        ]
        for d in decisions:
            print(f"would call {d.lead.company} ({d.lead.country})")
        if not args.confirm:
            print("dry run: add --confirm to place these calls")
            return 0
        api = ElevenLabs(env("ELEVENLABS_API_KEY"))
        batch = pipeline.dial(
            decisions,
            store,
            api,
            env("ELEVENLABS_AGENT_ID"),
            env("ELEVENLABS_PHONE_NUMBER_ID"),
            candidate,
            now,
        )
        print(f"submitted batch {batch}" if batch else "nothing to call")

    elif args.cmd == "sync":
        api = ElevenLabs(env("ELEVENLABS_API_KEY"))
        resolved = pipeline.sync(store, api, leads, settings.paths.transcripts)
        print(f"resolved {resolved} attempts")

    elif args.cmd == "review":
        ledger_path = settings.paths.reviews / "ledger.json"
        if args.fixed:
            review.mark_fixed(ledger_path, args.fixed)
            print(f"marked {args.fixed} fixed; the next review shows it as regressed if it recurs")
            return 0
        files = sorted(settings.paths.transcripts.glob("*.json"))
        calls = [review.signals(json.loads(f.read_text())) for f in files]
        gaps = review.find_gaps(calls)
        ledger = review.update_ledger(ledger_path, gaps, now.date())
        text = review.render(calls, gaps, ledger, now.date())
        out = settings.paths.reviews / f"review-{now.date().isoformat()}.md"
        out.write_text(text)
        print(text)

    elif args.cmd == "invites":
        callable_keys = {
            d.lead.key for d in pipeline.plan(leads, store, settings, now) if d.allowed
        }
        for lead in leads:
            if lead.key not in callable_keys and lead.email and not store.history(lead.key):
                subject, body = invite_email(lead, candidate, args.link)
                print(f"To: {lead.email}\nSubject: {subject}\n\n{body}\n{'-' * 60}")

    elif args.cmd == "report":
        print(digest(store.all()))

    elif args.cmd == "export":
        data = rows(store.all(), leads)
        write_csv(Path(args.out), data)
        print(f"wrote {len(data)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
