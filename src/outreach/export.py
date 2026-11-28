"""Contacts sheet: one row per finished call with everything the candidate needs to follow up."""

from __future__ import annotations

import csv
from pathlib import Path

from .models import Attempt, Lead, Outcome

COLUMNS = [
    "date",
    "company",
    "contact",
    "outcome",
    "interest",
    "email",
    "phone",
    "preferred_channel",
    "meeting_window",
    "follow_up",
    "hiring_for",
    "feedback",
    "objection",
    "referral",
    "language",
    "conversation_id",
]


def best_phone(a: Attempt, lead: Lead | None) -> str:
    """The number they asked us to use, else the one we called."""
    given = (a.data.get("contact_phone") or "").strip()
    if given and given.lower() != "same":
        return given
    return a.data.get("called_number") or (lead.phone if lead else "")


def rows(attempts: list[Attempt], leads: list[Lead]) -> list[dict[str, str]]:
    by_key = {lead.key: lead for lead in leads}
    out = []
    for a in attempts:
        if a.outcome is Outcome.PENDING:
            continue
        lead = by_key.get(a.lead_key)
        d = a.data
        out.append(
            {
                "date": a.started_at.date().isoformat(),
                "company": (lead.company if lead else "") or d.get("company_said") or a.lead_key,
                "contact": d.get("contact_name_role") or (lead.contact_name if lead else ""),
                "outcome": a.outcome.value,
                "interest": str(a.interest_level or ""),
                "email": d.get("contact_email") or "",
                "phone": best_phone(a, lead),
                "preferred_channel": d.get("preferred_channel") or "",
                "meeting_window": d.get("meeting_window") or "",
                "follow_up": d.get("follow_up") or "",
                "hiring_for": d.get("hiring_for") or "",
                "feedback": d.get("callee_feedback") or "",
                "objection": d.get("objection") or "",
                "referral": d.get("referral") or "",
                "language": d.get("call_language") or "",
                "conversation_id": a.conversation_id,
            }
        )
    return out


def write_csv(path: Path, data: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(data)
