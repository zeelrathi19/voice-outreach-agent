from datetime import datetime

from outreach.models import Attempt, Outcome
from outreach.report import digest


def _attempt(outcome: Outcome, seconds: int) -> Attempt:
    return Attempt(
        lead_key="x", started_at=datetime(2026, 1, 1), outcome=outcome, duration_s=seconds
    )


def test_report_shows_credits_per_meeting():
    out = digest([_attempt(Outcome.MEETING_BOOKED, 100), _attempt(Outcome.NOT_HIRING, 50)])
    assert "about 1,200 credits" in out
    assert "Per meeting booked: 1,200 credits" in out


def test_report_cost_without_meetings():
    out = digest([_attempt(Outcome.VOICEMAIL, 10)])
    assert "Per meeting booked: none yet" in out
