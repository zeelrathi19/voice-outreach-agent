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
    "country": "unknown",
    "timezone": "unknown",
    "number_source": "They opened the web link themselves, so no number was used.",
    "known_email": "none",
    "email_domain": "none",
}

COUNTRIES = {
    "IN": "India",
    "US": "United States",
    "GB": "United Kingdom",
    "AE": "United Arab Emirates",
    "SG": "Singapore",
    "DE": "Germany",
    "NL": "Netherlands",
    "CA": "Canada",
    "AU": "Australia",
    "FR": "France",
    "IE": "Ireland",
    "SA": "Saudi Arabia",
}

UNKNOWN_SOURCE = "Say you're not sure and that the candidate will confirm by email."


def web_opening(c: Candidate) -> str:
    return (
        f"Hi! This is {c.name}'s AI twin, in {c.their} own voice. "
        "Thanks for trying me out. Which company are you with?"
    )


def greeting(local: datetime | None) -> str:
    """'Good morning' and so on in the recipient's own time; plain 'Hi' if unknown."""
    if local is None:
        return "Hi"
    return "Good morning" if local.hour < 12 else "Good afternoon" if local.hour < 17 else "Hi"


def phone_opening(lead: Lead, c: Candidate, local: datetime | None = None) -> str:
    """Disclosed AI twin, first person: who, a one-breath intro, then the one question."""
    first = lead.contact_name.split()[0] if lead.contact_name else ""
    if lead.language == "hi" and c.hindi_intro:
        hello = f"नमस्ते {first} जी!" if first else "नमस्ते!"
        return (
            f"{hello} मैं {c.name} की AI twin बोल रही हूँ, उन्हीं की आवाज़ में। "
            f"{c.hindi_intro.strip()} क्या आप इस तरह के experience वाले लोगों को hire कर रहे हैं?"
        )
    hi = greeting(local)
    if lead.applied_for:
        who = f"{first} in HR" if first else "whoever handles that hiring"
        return (
            f"{hi}! This is {c.name}'s AI twin, calling in {c.their} own voice. "
            f"I applied for the {lead.applied_for} role at {lead.company or 'your company'}, "
            f"and I'm following up. Could I speak with {who}?"
        )
    hello = f"{hi}, {first}!" if first else f"{hi}!" if hi != "Hi" else "Hi there!"
    return (
        f"{hello} This is {c.name}'s AI twin, calling in {c.their} own voice. "
        f"{c.intro.strip()} Are you hiring for that kind of work?"
    )


def email_domain(lead: Lead) -> str:
    """The domain to suggest for a new address: the known email's, else the website's."""
    if "@" in lead.email:
        return lead.email.split("@", 1)[1].lower()
    host = lead.website.split("//")[-1].split("/")[0].lower()
    return host.removeprefix("www.")


def dynamic_variables(lead: Lead, c: Candidate, now_utc: datetime) -> dict[str, str]:
    local = now_utc.astimezone(ZoneInfo(lead.timezone))
    return {
        "channel": "phone",
        "company": lead.company or "their company (ask which one)",
        "contact_name": lead.contact_name or "the hiring team",
        "contact_role": lead.contact_role or "unknown",
        "role_hint": lead.applied_for or lead.role_hint,
        "why_fit": lead.why_fit
        or f"{lead.company} builds in an area close to {c.short_name}'s work.",
        "local_time": local.strftime("%A %d %B, %H:%M"),
        "country": COUNTRIES.get(lead.country, lead.country),
        "timezone": lead.timezone,
        "number_source": lead.source or UNKNOWN_SOURCE,
        "known_email": lead.email or "none",
        "email_domain": email_domain(lead) or "none",
        "opening": phone_opening(lead, c, local),
    }


def invite_email(lead: Lead, c: Candidate, agent_link: str) -> tuple[str, str]:
    """Subject and body of the consent-first invite for leads we may not cold-call."""
    who = lead.contact_name.split()[0] if lead.contact_name else "there"
    subject = f"{lead.role_hint} at {lead.company}: a 2-minute pitch from my AI agent"
    body = (
        f"Hi {who},\n\n"
        f"I'm {c.name}, {c.headline or c.intro}. {lead.why_fit}\n\n"
        "Instead of another cold email, I set up a voice agent that pitches me "
        "in about two minutes "
        f"and books a call if it's a fit. Try it here: {agent_link}\n\n"
        "If you'd rather it called you, reply with a number and a good time. "
        "And if now isn't right, a one-word reply is enough and I won't follow up.\n\n"
        f"{c.short_name}"
    )
    return subject, body
