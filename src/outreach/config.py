"""Typed settings and candidate profile, loaded from YAML with safe defaults."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]


class AgentSettings(BaseModel):
    name: str = "candidate-outreach-agent"
    llm: str = "gemini-2.5-flash"
    temperature: float = 0.4
    max_call_seconds: int = 240
    timezone: str = "Asia/Kolkata"  # the candidate's clock, for scheduling


class PolicySettings(BaseModel):
    call_days: list[str] = Field(default_factory=lambda: ["Tue", "Wed", "Thu"])
    call_windows: list[str] = Field(default_factory=lambda: ["10:00-12:00", "14:30-17:00"])
    max_attempts: int = 2
    min_days_between_attempts: int = 3
    daily_cap: int = 10
    phone_rules: dict[str, str] = Field(
        default_factory=lambda: {"IN": "warm_or_consent", "default": "consent"}
    )


class PathSettings(BaseModel):
    leads: Path = Path("data/leads.csv")
    db: Path = Path("data/outreach.db")
    suppression: Path = Path("data/suppression.txt")

    def resolve(self, root: Path) -> PathSettings:
        return PathSettings(**{k: root / v for k, v in self.model_dump().items()})


class Settings(BaseModel):
    agent: AgentSettings = AgentSettings()
    policy: PolicySettings = PolicySettings()
    paths: PathSettings = PathSettings()


# subject -> (object, possessive)
PRONOUNS = {"she": ("her", "her"), "he": ("him", "his"), "they": ("them", "their")}


class Candidate(BaseModel):
    name: str
    short_name: str = ""
    pronoun: str = "they"
    headline: str
    location: str
    work_modes: str
    notice: str
    last_role_end: str
    facts: str
    pitch: str
    # One spoken sentence for the opening, e.g. "She's shipped live video AI."
    hook: str = ""
    # The headline and hook in Hindi (Devanagari, tech words in English), for Hindi openings.
    hindi_intro: str = ""
    # Two or three project stories the agent can tell in a sentence or two each.
    stories: str = ""
    availability: str = "on weekdays between 10 AM and 7 PM India time"
    # Contact details are shared on calls only when the candidate has said yes.
    share_contact: bool = False
    email: str = ""
    phone: str = ""

    def model_post_init(self, _context) -> None:
        if not self.short_name:
            self.short_name = self.name.split()[0]
        if self.pronoun not in PRONOUNS:
            raise ValueError(f"pronoun must be one of {sorted(PRONOUNS)}")

    def prompt_vars(self) -> dict[str, str]:
        """Everything the ${...} placeholders in agent/system_prompt.md can use."""
        them, their = PRONOUNS[self.pronoun]
        return {
            **self.model_dump(),
            "them": them,
            "their": their,
            "contact_policy": self.contact_policy(),
        }

    def contact_policy(self) -> str:
        n = self.short_name
        if self.share_contact and self.email:
            phone = f" or call {self.phone}" if self.phone else ""
            return (
                f"- If they want to reach {n} directly, they can email {self.email}{phone}. "
                "Spell the email slowly, and read the number in small groups of digits.\n"
                f"- Still ask for their work email, so {n} can send the resume first."
            )
        _, their = PRONOUNS[self.pronoun]
        return (
            f"- If they ask for {n}'s number or email, don't give either. Say {n} will email "
            f"them today from {their} own address, then ask for their work email and spell it back."
        )


def _read_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}


def load_settings(root: Path = ROOT) -> Settings:
    settings = Settings.model_validate(_read_yaml(root / "config/settings.yaml"))
    settings.paths = settings.paths.resolve(root)
    return settings


def load_candidate(root: Path = ROOT) -> Candidate:
    path = root / "config/candidate.yaml"
    if not path.exists():
        path = root / "config/candidate.example.yaml"
    return Candidate.model_validate(_read_yaml(path))


def env(key: str) -> str:
    """Read a required secret from the environment (never from files in the repo)."""
    value = os.environ.get(key, "").strip()
    if not value:
        raise RuntimeError(f"Set {key} in your environment (see .env.example).")
    return value
