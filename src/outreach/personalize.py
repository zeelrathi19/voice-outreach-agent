"""Per-lead context for the voice agent (dynamic variables) and the web-call invite text."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from .config import Candidate
from .models import Lead

# Defaults the agent uses when nothing is passed in, i.e. someone opened the web link.
WEB_DEFAULTS = {
    "channel": "web",
    "company": "their company",
    "contact_name": "there",
    "contact_role": "unknown",
    "role_hint": "ML engineer",
    "why_fit": "They chose to hear the pitch; ask which company they are with.",
    "local_time": "unknown",
    "number_source": "They opened the web link themselves, so no number was used.",
}

UNKNOWN_SOURCE = "Say you're not sure and that the candidate will confirm by email."


def web_opening(c: Candidate) -> str:
    return (
        f"Hi! I'm {c.name}'s AI assistant. {c.short_name} is {c.headline}. "
        f"{_hook(c)} Thanks for trying me out. Which company are you with?"
    )


def phone_opening(lead: Lead, c: Candidate) -> str:
    """Warm, specific and honest: who is calling, for whom, one concrete hook, then permission."""
    first = lead.contact_name.split()[0] if lead.contact_name else ""
    if lead.language == "hi" and c.hindi_intro:
        hello = f"नमस्ते {first} जी!" if first else "नमस्ते!"
        return (
            f"{hello} मैं {c.name} की AI assistant हूँ, उनकी तरफ़ से call कर रही हूँ। "
            f"{c.hindi_intro.strip()} क्या आपके पास एक minute है?"
        )
    hello = f"Hi {first}!" if first else "Hi there!"
    return (
        f"{hello} I'm {c.name}'s AI assistant, calling on {c.prompt_vars()['their']} behalf. "
        f"{c.short_name} is {c.headline}. {_hook(c)} "
        "Do you have a minute for a quick intro?"
    )


def _hook(c: Candidate) -> str:
    return c.hook.strip() or f"{c.short_name} {c.pitch.strip()}"


def dynamic_variables(lead: Lead, c: Candidate, now_utc: datetime) -> dict[str, str]:
    local = now_utc.astimezone(ZoneInfo(lead.timezone))
    return {
        "channel": "phone",
        "company": lead.company or "their company (ask which one)",
        "contact_name": lead.contact_name or "the hiring team",
        "contact_role": lead.contact_role or "unknown",
        "role_hint": lead.role_hint,
        "why_fit": lead.why_fit
        or f"{lead.company} builds in an area close to {c.short_name}'s work.",
        "local_time": local.strftime("%A %H:%M"),
        "number_source": lead.source or UNKNOWN_SOURCE,
        "opening": phone_opening(lead, c),
    }


def invite_email(lead: Lead, c: Candidate, agent_link: str) -> tuple[str, str]:
    """Subject and body of the consent-first invite for leads we may not cold-call."""
    who = lead.contact_name.split()[0] if lead.contact_name else "there"
    subject = f"{lead.role_hint} at {lead.company}: a 2-minute pitch from my AI agent"
    body = (
        f"Hi {who},\n\n"
        f"I'm {c.name}, {c.headline}. {lead.why_fit}\n\n"
        "Instead of another cold email, I set up a voice agent that pitches me "
        "in about two minutes "
        f"and books a call if it's a fit. Try it here: {agent_link}\n\n"
        "If you'd rather it called you, reply with a number and a good time. "
        "And if now isn't right, a one-word reply is enough and I won't follow up.\n\n"
        f"{c.short_name}"
    )
    return subject, body
