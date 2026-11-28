"""Feedback loop: funnel, evaluation pass rates and objections as a short markdown digest."""

from __future__ import annotations

from collections import Counter

from .models import Attempt, Outcome

# Measured on the pilot test call: 166 s cost 1338 credits (about 8 per second).
CREDITS_PER_SECOND = 8


def digest(attempts: list[Attempt], credits_per_second: float = CREDITS_PER_SECOND) -> str:
    done = [a for a in attempts if a.outcome is not Outcome.PENDING]
    talked = [a for a in done if a.duration_s >= 30 and a.outcome is not Outcome.VOICEMAIL]
    positive = [a for a in done if a.outcome.positive]

    lines = ["# Outreach report", "", "## Funnel"]
    lines += [
        f"- Dialled: {len(attempts)} (pending {len(attempts) - len(done)})",
        f"- Real conversations (30s+): {len(talked)}",
        f"- Positive (meeting, resume or referral): {len(positive)}"
        + (f" ({len(positive) / len(talked):.0%} of conversations)" if talked else ""),
    ]

    seconds = sum(a.duration_s for a in attempts)
    credits = seconds * credits_per_second
    meetings = sum(a.outcome is Outcome.MEETING_BOOKED for a in done)
    lines += ["", "## Cost (estimated)"]
    lines += [
        f"- Talk time: {seconds} s, about {credits:,.0f} credits",
        f"- Per positive outcome: {credits / len(positive):,.0f} credits"
        if positive
        else "- Per positive outcome: none yet",
        f"- Per meeting booked: {credits / meetings:,.0f} credits"
        if meetings
        else "- Per meeting booked: none yet",
    ]

    lines += ["", "## Outcomes"]
    lines += [f"- {o}: {n}" for o, n in Counter(a.outcome.value for a in done).most_common()]

    lines += ["", "## Agent quality (evaluation pass rate)"]
    per_criterion: dict[str, list[bool]] = {}
    for a in done:
        for cid, result in a.evaluation.items():
            if result in {"success", "failure"}:
                per_criterion.setdefault(cid, []).append(result == "success")
    for cid, results in sorted(per_criterion.items()):
        rate = sum(results) / len(results)
        flag = "  <- review the prompt" if rate < 0.8 else ""
        lines.append(f"- {cid}: {rate:.0%} of {len(results)}{flag}")

    objections = Counter(a.data.get("objection") for a in done if a.data.get("objection"))
    if objections:
        lines += ["", "## Top objections (feed into the prompt's answers)"]
        lines += [f"- {text} ({n})" for text, n in objections.most_common(5)]

    if positive:
        lines += ["", "## Follow up today"]
        for a in positive:
            d = a.data
            parts = [
                a.outcome.value,
                d.get("contact_name_role"),
                d.get("contact_email"),
                d.get("email_check"),
                d.get("meeting_window"),
                d.get("meeting_agenda") and f"agenda: {d['meeting_agenda']}",
                d.get("open_questions") and f"owe answer: {d['open_questions']}",
                d.get("follow_up") or d.get("referral"),
            ]
            lines.append(f"- {a.lead_key}: " + ", ".join(p for p in parts if p))

    feedback = [(a.lead_key, a.data.get("callee_feedback")) for a in done]
    feedback = [(key, text) for key, text in feedback if text]
    if feedback:
        lines += ["", "## What they said about the profile"]
        lines += [f"- {key}: {text}" for key, text in feedback]
    return "\n".join(lines) + "\n"
