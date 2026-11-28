"""Typed settings and candidate profile, loaded from YAML with safe defaults."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parents[2]


class AgentSettings(BaseModel):
    name: str = "candidate-outreach-agent"
    llm: str = "gemini-2.5-flash"
    temperature: float = 0.4
    max_call_seconds: int = 600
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
    transcripts: Path = Path("data/transcripts")
    reviews: Path = Path("data/reviews")

    def resolve(self, root: Path) -> PathSettings:
        return PathSettings(**{k: root / v for k, v in self.model_dump().items()})


class Settings(BaseModel):
    agent: AgentSettings = AgentSettings()
    policy: PolicySettings = PolicySettings()
    paths: PathSettings = PathSettings()


INTRO_WORDS_MAX = 25  # opening = hello + AI disclosure + intro + question, under ~40 words

# subject -> (object, possessive)
PRONOUNS = {"she": ("her", "her"), "he": ("him", "his"), "they": ("them", "their")}


class Candidate(BaseModel):
    name: str
    short_name: str = ""
    pronoun: str = "they"
    location: str
    work_modes: str
    notice: str
    last_role_end: str
    facts: str
    # Spoken intro for the opening, first person, one breath: they should get a turn fast.
    intro: str
    # The same intro in Hindi (Devanagari, tech words in English), for leads with language=hi.
    hindi_intro: str = ""

    @field_validator("intro")
    @classmethod
    def _intro_is_one_breath(cls, v: str) -> str:
        if len(v.split()) > INTRO_WORDS_MAX:
            raise ValueError(
                f"intro is {len(v.split())} words; keep it to {INTRO_WORDS_MAX} so the opening"
                " stays a few seconds and the rest comes up in conversation"
            )
        return v

    target_roles: str = "ML and AI engineering roles"
    # One sentence on this outreach project, first person.
    this_project: str = "I set up this voice agent for my own job search."
    headline: str = ""  # used in email invites
    pitch: str = ""  # used in email invites
    # Contact details are shared on calls only when the candidate has said yes.
    share_contact: bool = False
    email: str = ""
    phone: str = ""

    def model_post_init(self, _context) -> None:
        if not self.short_name:
            self.short_name = self.name.split()[0]
        if self.pronoun not in PRONOUNS:
            raise ValueError(f"pronoun must be one of {sorted(PRONOUNS)}")

    @property
    def their(self) -> str:
        return PRONOUNS[self.pronoun][1]

    def prompt_vars(self) -> dict[str, str]:
        """Everything the ${...} placeholders in agent/system_prompt.md can use."""
        them, their = PRONOUNS[self.pronoun]
        return {
            **self.model_dump(),
            "facts": self.facts.strip(),
            "them": them,
            "their": their,
            "contact_policy": self.contact_policy(),
        }

    def contact_policy(self) -> str:
        if self.share_contact and self.email:
            phone = f" or call me on {self.phone}" if self.phone else ""
            return (
                f"- If they want to reach me directly: email {self.email}{phone}. "
                "Spell the email slowly; read the number in small groups of digits.\n"
                "- Still settle where to send my resume first (see Email)."
            )
        return (
            "- If they ask for my number or email, say I'll email them today from my own "
            "address, then settle where to send it (see Email)."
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
