"""Domain models: leads, call attempts and outcomes."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class Tier(StrEnum):
    WARM = "warm"  # an existing conversation with the company
    COLD = "cold"
    # An HR or recruiter contact who handed out their number for hiring.
    RECRUITER = "recruiter"


class Outcome(StrEnum):
    MEETING_BOOKED = "meeting_booked"
    SEND_RESUME = "send_resume"
    REFERRAL = "referral"
    CALLBACK_LATER = "callback_later"
    NOT_HIRING = "not_hiring"
    NOT_INTERESTED = "not_interested"
    OPT_OUT = "opt_out"
    GATEKEEPER = "gatekeeper"
    VOICEMAIL = "voicemail"
    NO_CONVERSATION = "no_conversation"
    PENDING = "pending"

    @property
    def positive(self) -> bool:
        return self in {Outcome.MEETING_BOOKED, Outcome.SEND_RESUME, Outcome.REFERRAL}

    @property
    def final(self) -> bool:
        """No further calls after these."""
        return self.positive or self in {
            Outcome.NOT_HIRING,
            Outcome.NOT_INTERESTED,
            Outcome.OPT_OUT,
        }


class Lead(BaseModel):
    company: str = ""
    website: str = ""
    country: str = "IN"
    timezone: str = "Asia/Kolkata"
    segment: str = ""
    stage: str = ""
    tier: Tier = Tier.COLD
    contact_name: str = ""
    contact_role: str = ""
    phone: str = ""
    email: str = ""
    consent: bool = False
    published_line: bool = False  # company publishes this number for contact
    role_hint: str = "ML engineer"
    why_fit: str = ""
    applied_for: str = ""  # a role already applied for: the call is a follow-up, not a pitch
    source: str = ""  # where the phone number came from, told to the callee if asked
    language: str = "en"  # "hi" opens the call in Hindi

    @field_validator("language")
    @classmethod
    def _lang(cls, v: str) -> str:
        if v not in {"en", "hi"}:
            raise ValueError("language must be en or hi")
        return v

    @field_validator("phone")
    @classmethod
    def _e164(cls, v: str) -> str:
        v = v.replace(" ", "").replace("-", "")
        if v and not (v.startswith("+") and v[1:].isdigit() and 8 <= len(v) <= 16):
            raise ValueError(f"phone must be E.164, e.g. +14155550100 (got {v!r})")
        return v

    @property
    def key(self) -> str:
        # Recruiters are people, several per company, so their number identifies them.
        if self.tier is Tier.RECRUITER or not self.company:
            return "hr" + self.phone.lstrip("+")
        return "".join(ch for ch in self.company.lower() if ch.isalnum())


class Attempt(BaseModel):
    lead_key: str
    started_at: datetime
    batch_id: str = ""
    conversation_id: str = ""
    outcome: Outcome = Outcome.PENDING
    interest_level: int = 0
    duration_s: int = 0
    data: dict = Field(default_factory=dict)  # data_collection results
    evaluation: dict = Field(default_factory=dict)  # criterion id -> success/failure/unknown
