from datetime import UTC, datetime

import pytest

from outreach.config import Candidate, PolicySettings
from outreach.models import Lead, Tier

# Wednesday 2026-12-02 05:30 UTC = 11:00 in India, 00:30 in New York.
WED_11_IST = datetime(2026, 12, 2, 5, 30, tzinfo=UTC)


@pytest.fixture
def policy() -> PolicySettings:
    return PolicySettings()


@pytest.fixture
def candidate() -> Candidate:
    return Candidate(
        name="Alex Example",
        headline="an ML engineer",
        location="Pune",
        work_modes="remote",
        notice="immediately",
        last_role_end="January 2026",
        facts="- builds things",
        pitch="ships",
        intro="Quick intro: I build ML systems.",
    )


@pytest.fixture
def warm_in() -> Lead:
    return Lead(
        company="Acme Vision",
        country="IN",
        timezone="Asia/Kolkata",
        tier=Tier.WARM,
        phone="+919800000000",
        contact_name="Priya Shah",
    )
