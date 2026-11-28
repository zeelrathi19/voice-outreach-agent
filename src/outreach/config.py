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


class Candidate(BaseModel):
    name: str
    short_name: str = ""
    headline: str
    location: str
    work_modes: str
    notice: str
    last_role_end: str
    facts: str
    pitch: str

    def model_post_init(self, _context) -> None:
        if not self.short_name:
            self.short_name = self.name.split()[0]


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
