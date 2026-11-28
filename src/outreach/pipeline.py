"""Orchestration: plan -> gate -> dial -> sync outcomes. Pure functions where possible."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .compliance import Decision, check
from .config import Candidate, Settings
from .elevenlabs import ElevenLabs
from .emails import is_valid_email, normalize_email
from .leads import rank
from .models import Attempt, Lead, Outcome
from .personalize import dynamic_variables
from .store import Store


def load_suppression(settings: Settings) -> set[str]:
    path = settings.paths.suppression
    if not path.exists():
        return set()
    return {
        "".join(ch for ch in line.lower() if ch.isalnum())
        for line in path.read_text().splitlines()
        if line.strip()
    }


def plan(leads: list[Lead], store: Store, settings: Settings, now: datetime) -> list[Decision]:
    """Every lead with its gate decision, best first. Callable leads are capped per day."""
    suppressed = load_suppression(settings)
    decisions = [
        check(lead, store.history(lead.key), now, settings.policy, suppressed)
        for lead in rank(leads)
    ]
    budget = settings.policy.daily_cap - store.count_since(now - timedelta(hours=24))
    for d in decisions:
        if d.allowed:
            if budget <= 0:
                d.reasons.append("daily cap reached")
            budget -= 1
    return decisions


def dial(
    decisions: list[Decision],
    store: Store,
    api: ElevenLabs,
    agent_id: str,
    phone_number_id: str,
    candidate: Candidate,
    now: datetime,
) -> str:
    """Submit one batch for the allowed leads and log a pending attempt for each."""
    approved = [d.lead for d in decisions if d.allowed]
    if not approved:
        return ""
    recipients = [
        {
            "phone_number": lead.phone,
            "language": lead.language,
            "variables": dynamic_variables(lead, candidate, now),
        }
        for lead in approved
    ]
    batch_id = api.submit_batch(
        f"outreach-{now:%Y%m%d-%H%M}", agent_id, phone_number_id, recipients
    )
    for lead in approved:
        store.add(Attempt(lead_key=lead.key, started_at=now, batch_id=batch_id))
    return batch_id


def sync(
    store: Store, api: ElevenLabs, leads: list[Lead], transcripts: Path | None = None
) -> int:
    """Pull finished conversations into the log. Returns how many attempts were resolved.

    With `transcripts`, each finished conversation is kept as JSON for `outreach review`.
    """
    phone_to_key = {lead.phone: lead.key for lead in leads if lead.phone}
    batches: dict[str, dict] = {}
    resolved = 0
    for row_id, attempt in store.pending():
        if not attempt.conversation_id and attempt.batch_id:
            batch = batches.setdefault(attempt.batch_id, api.get_batch(attempt.batch_id))
            for r in batch.get("recipients", []):
                if phone_to_key.get(r.get("phone_number")) == attempt.lead_key:
                    attempt.conversation_id = r.get("conversation_id") or ""
                    if r.get("status") in {"failed", "cancelled"}:
                        attempt.outcome = Outcome.NO_CONVERSATION
        if attempt.conversation_id and attempt.outcome is Outcome.PENDING:
            convo = api.get_conversation(attempt.conversation_id)
            if convo.get("status") not in {"done", "failed"}:
                continue
            if transcripts:
                transcripts.mkdir(parents=True, exist_ok=True)
                (transcripts / f"{attempt.conversation_id}.json").write_text(json.dumps(convo))
            attempt = apply_analysis(attempt, convo)
        if attempt.outcome is not Outcome.PENDING:
            store.update(row_id, attempt)
            resolved += 1
    return resolved


def apply_analysis(attempt: Attempt, convo: dict) -> Attempt:
    """Map an ElevenLabs conversation's analysis onto our attempt record."""
    analysis = convo.get("analysis") or {}
    data = {k: v.get("value") for k, v in (analysis.get("data_collection_results") or {}).items()}
    called = ((convo.get("metadata") or {}).get("phone_call") or {}).get("external_number")
    if called:
        data["called_number"] = called
    if data.get("contact_email"):
        data["contact_email"] = normalize_email(str(data["contact_email"]))
        if not is_valid_email(data["contact_email"]):
            data["email_check"] = "unclear on the call: confirm before sending"
    evaluation = {
        k: v.get("result") for k, v in (analysis.get("evaluation_criteria_results") or {}).items()
    }
    try:
        outcome = Outcome(data.get("outcome") or "no_conversation")
    except ValueError:
        outcome = Outcome.NO_CONVERSATION
    return attempt.model_copy(
        update={
            "outcome": outcome,
            "interest_level": int(data.get("interest_level") or 0),
            "duration_s": int((convo.get("metadata") or {}).get("call_duration_secs") or 0),
            "data": data,
            "evaluation": evaluation,
        }
    )


def utc_now() -> datetime:
    return datetime.now(UTC)
