from datetime import timedelta

from conftest import WED_11_IST

from outreach.compliance import check, in_calling_window
from outreach.models import Attempt, Lead, Outcome, Tier


def test_warm_indian_lead_in_window_is_allowed(warm_in, policy):
    assert check(warm_in, [], WED_11_IST, policy, set()).allowed


def test_cold_us_lead_needs_consent(policy):
    lead = Lead(
        company="Beacon",
        country="US",
        timezone="America/New_York",
        tier=Tier.COLD,
        phone="+14155550100",
    )
    reasons = check(lead, [], WED_11_IST + timedelta(hours=10), policy, set()).reasons
    assert any("consent" in r for r in reasons)


def test_window_uses_recipient_local_time(policy):
    assert in_calling_window(WED_11_IST, "Asia/Kolkata", policy)
    assert not in_calling_window(WED_11_IST, "America/New_York", policy)  # 00:30 there


def test_opt_out_is_final(warm_in, policy):
    history = [
        Attempt(
            lead_key=warm_in.key, started_at=WED_11_IST - timedelta(days=9), outcome=Outcome.OPT_OUT
        )
    ]
    assert "closed or opted out" in check(warm_in, history, WED_11_IST, policy, set()).reasons


def test_spacing_and_attempt_limit(warm_in, policy):
    recent = Attempt(
        lead_key=warm_in.key, started_at=WED_11_IST - timedelta(days=1), outcome=Outcome.VOICEMAIL
    )
    reasons = check(warm_in, [recent, recent], WED_11_IST, policy, set()).reasons
    assert "called too recently" in reasons and "attempt limit reached" in reasons


def test_suppression_list(warm_in, policy):
    assert not check(warm_in, [], WED_11_IST, policy, {warm_in.key}).allowed


def _recruiter(phone: str = "+919800000001") -> Lead:
    return Lead(company="Acme", tier=Tier.RECRUITER, phone=phone, contact_name="Neha")


def test_recruiter_who_shared_number_is_callable_in_india(policy):
    assert check(_recruiter(), [], WED_11_IST, policy, set()).allowed


def test_no_calls_on_saturday(policy):
    saturday = WED_11_IST + timedelta(days=3)
    assert not check(_recruiter(), [], saturday, policy, set()).allowed


def test_recruiters_at_one_company_are_separate_leads():
    assert _recruiter("+919800000001").key != _recruiter("+919800000002").key


def test_published_company_line_is_callable_in_india(policy):
    cold = Lead(company="Acme", tier=Tier.COLD, phone="+917900000000")
    assert not check(cold, [], WED_11_IST, policy, set()).allowed
    listed = cold.model_copy(update={"published_line": True})
    assert check(listed, [], WED_11_IST, policy, set()).allowed
