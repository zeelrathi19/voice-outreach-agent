"""Load, validate, de-duplicate and rank leads."""

from __future__ import annotations

import csv
from pathlib import Path

from pydantic import ValidationError

from .models import Lead, Tier

# Higher is better. Small, explicit weights beat an opaque model at pilot scale.
SEGMENT_WEIGHT = {"voice_ai": 3, "agents_llm": 2, "applied_cv": 2}
STAGE_WEIGHT = {"seed": 2, "series_a": 3, "series_b": 2, "series_c": 1}


def load_leads(path: Path) -> tuple[list[Lead], list[str]]:
    """Return valid unique leads and a list of row errors (bad rows are skipped, not fatal)."""
    leads: dict[str, Lead] = {}
    errors: list[str] = []
    with path.open(newline="", encoding="utf-8") as fh:
        for line_no, row in enumerate(csv.DictReader(fh), start=2):
            clean = {k: (v or "").strip() for k, v in row.items() if k}
            for flag in ("consent", "published_line"):
                clean[flag] = clean.get(flag, "").lower() in {"true", "yes", "1"}
            try:
                lead = Lead.model_validate({k: v for k, v in clean.items() if v != ""})
            except ValidationError as exc:
                first = exc.errors()[0]
                errors.append(f"line {line_no}: {first['loc'][0]}: {first['msg']}")
                continue
            leads.setdefault(lead.key, lead)  # first row wins on duplicates
    return list(leads.values()), errors


def score(lead: Lead) -> int:
    """Priority score: warm conversations first, then fit signals."""
    return (
        {Tier.WARM: 10, Tier.RECRUITER: 5}.get(lead.tier, 0)
        + (3 if lead.consent else 0)
        + SEGMENT_WEIGHT.get(lead.segment, 0)
        + STAGE_WEIGHT.get(lead.stage, 0)
        + (1 if lead.contact_name else 0)
    )


def rank(leads: list[Lead]) -> list[Lead]:
    return sorted(leads, key=score, reverse=True)
