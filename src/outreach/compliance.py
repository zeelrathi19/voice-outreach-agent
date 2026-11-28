"""Policy gate. Every call passes through `check`; a lead is dialled only if it returns no reasons.

The rules encode a conservative reading of calling law, not legal advice:
- US (TCPA/FCC 2024): AI-generated voices count as "artificial", so calls need prior consent.
- UK/EU (PECR, GDPR): automated calls need consent; we treat our agent as automated.
- India (TRAI TCCCPR): bulk commercial calling needs registered headers; we only call
  companies already in conversation with the candidate, recruiters who shared their number
  for hiring, numbers a company publishes for contact, or people who agreed to a call.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from .config import PolicySettings
from .models import Attempt, Lead, Tier

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@dataclass
class Decision:
    lead: Lead
    reasons: list[str] = field(default_factory=list)

    @property
    def allowed(self) -> bool:
        return not self.reasons


def _windows(spec: list[str]) -> list[tuple[time, time]]:
    out = []
    for item in spec:
        start, end = (time.fromisoformat(part) for part in item.split("-"))
        out.append((start, end))
    return out


def in_calling_window(now_utc: datetime, tz: str, policy: PolicySettings) -> bool:
    local = now_utc.astimezone(ZoneInfo(tz))
    if DAY_NAMES[local.weekday()] not in policy.call_days:
        return False
    return any(start <= local.time() <= end for start, end in _windows(policy.call_windows))


def check(
    lead: Lead,
    history: list[Attempt],
    now_utc: datetime,
    policy: PolicySettings,
    suppressed: set[str],
) -> Decision:
    d = Decision(lead)
    rule = policy.phone_rules.get(lead.country, policy.phone_rules.get("default", "consent"))

    if lead.key in suppressed or any(a.outcome.final for a in history):
        d.reasons.append("closed or opted out")
    if not lead.phone:
        d.reasons.append("no phone number")
    if rule == "consent" and not lead.consent:
        d.reasons.append(f"{lead.country}: phone needs consent; send the web-call invite instead")
    if rule == "warm_or_consent" and not (
        lead.consent or lead.published_line or lead.tier in {Tier.WARM, Tier.RECRUITER}
    ):
        d.reasons.append(f"{lead.country}: cold lead; send the web-call invite instead")
    if len(history) >= policy.max_attempts:
        d.reasons.append("attempt limit reached")
    if history:
        last = max(a.started_at for a in history)
        if now_utc - last < timedelta(days=policy.min_days_between_attempts):
            d.reasons.append("called too recently")
    if not in_calling_window(now_utc, lead.timezone, policy):
        d.reasons.append("outside their local calling window")
    return d
