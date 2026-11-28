from pathlib import Path

import pytest
from conftest import WED_11_IST

from outreach.config import Candidate
from outreach.leads import load_leads, rank
from outreach.models import Attempt, Lead, Outcome, Tier
from outreach.personalize import dynamic_variables, invite_email
from outreach.pipeline import apply_analysis


def test_load_skips_bad_rows_and_dedupes(tmp_path: Path):
    csv = tmp_path / "leads.csv"
    csv.write_text("company,phone,tier\nAcme,+919800000000,warm\nACME,,cold\nBad Co,12345,cold\n")
    leads, errors = load_leads(csv)
    assert [lead.company for lead in leads] == ["Acme"]
    assert len(errors) == 1 and "phone" in errors[0]


def test_warm_ranks_first():
    cold = Lead(company="Voice AI Co", segment="voice_ai", stage="series_a")
    warm = Lead(company="Local Co", tier=Tier.WARM)
    assert rank([cold, warm])[0] is warm


def test_dynamic_variables_disclose_ai(warm_in, candidate):
    v = dynamic_variables(warm_in, candidate, WED_11_IST)
    assert v["opening"].startswith("Good morning, Priya!") and "AI twin" in v["opening"]
    assert v["local_time"].startswith("Wednesday") and v["local_time"].endswith("11:00")
    assert v["country"] == "India" and v["timezone"] == "Asia/Kolkata"


def test_invite_offers_opt_out(warm_in, candidate):
    _, body = invite_email(warm_in, candidate, "https://example.test/agent")
    assert "https://example.test/agent" in body and "won't follow up" in body


@pytest.mark.parametrize(
    "raw,expected",
    [("meeting_booked", Outcome.MEETING_BOOKED), ("nonsense", Outcome.NO_CONVERSATION)],
)
def test_apply_analysis(raw, expected):
    convo = {
        "analysis": {
            "data_collection_results": {"outcome": {"value": raw}, "interest_level": {"value": 4}},
            "evaluation_criteria_results": {"ai_disclosed": {"result": "success"}},
        },
        "metadata": {"call_duration_secs": 95},
    }
    a = apply_analysis(Attempt(lead_key="x", started_at=WED_11_IST), convo)
    assert (
        a.outcome is expected and a.duration_s == 95 and a.evaluation["ai_disclosed"] == "success"
    )


def test_digest_flags_weak_criteria():
    from outreach.report import digest

    a = Attempt(
        lead_key="acme",
        started_at=WED_11_IST,
        outcome=Outcome.SEND_RESUME,
        duration_s=80,
        data={"objection": "only senior roles"},
        evaluation={"concise": "failure", "ai_disclosed": "success"},
    )
    out = digest([a])
    assert "Positive (meeting, resume or referral): 1" in out
    assert "concise: 0% of 1  <- review the prompt" in out and "only senior roles" in out


def test_opening_gives_intro_then_asks_if_hiring(warm_in, candidate):
    v = dynamic_variables(warm_in, candidate, WED_11_IST)
    assert "Quick intro: I build ML systems." in v["opening"]
    assert v["opening"].endswith("Are you hiring for that kind of work?")
    assert len(v["opening"].split()) <= 40  # they get a turn within a few seconds


def test_contacts_export_prefers_given_number(warm_in):
    from outreach.export import rows

    convo = {
        "analysis": {
            "data_collection_results": {
                "outcome": {"value": "meeting_booked"},
                "contact_email": {"value": "priya@acme.test"},
                "contact_phone": {"value": "same"},
                "callee_feedback": {"value": "Strong CV work, light on MLOps"},
            }
        },
        "metadata": {"call_duration_secs": 120, "phone_call": {"external_number": "+919800000000"}},
    }
    a = apply_analysis(Attempt(lead_key=warm_in.key, started_at=WED_11_IST), convo)
    [row] = rows([a], [warm_in])
    assert row["company"] == "Acme Vision" and row["phone"] == "+919800000000"
    assert row["email"] == "priya@acme.test" and "MLOps" in row["feedback"]
    a.data["contact_phone"] = "+919811111111"
    assert rows([a], [warm_in])[0]["phone"] == "+919811111111"


def test_opening_uses_full_name(warm_in, candidate):
    assert (
        "This is Alex Example's AI twin"
        in dynamic_variables(warm_in, candidate, WED_11_IST)["opening"]
    )


def test_hindi_lead_opens_in_hindi_and_overrides_language(warm_in, candidate):
    from outreach.elevenlabs import _recipient

    hi = warm_in.model_copy(update={"language": "hi"})
    c = candidate.model_copy(update={"hindi_intro": "Alex एक ML engineer हैं।"})
    opening = dynamic_variables(hi, c, WED_11_IST)["opening"]
    assert opening.startswith("नमस्ते Priya जी!") and "AI twin" in opening
    row = _recipient({"phone_number": hi.phone, "language": "hi", "variables": {}})
    assert row["conversation_initiation_client_data"]["conversation_config_override"] == {
        "agent": {"language": "hi"}
    }
    assert (
        "conversation_config_override"
        not in _recipient({"phone_number": hi.phone, "variables": {}})[
            "conversation_initiation_client_data"
        ]
    )


def test_rendered_prompt_never_says_real_me(candidate):
    from outreach.agent_config import render_prompt

    text = render_prompt(candidate)
    spoken = [line for line in text.splitlines() if not line.startswith("- Never say")]
    assert not any("real me" in line or "the real Alex" in line for line in spoken)
    for key in ("{{country}}", "{{timezone}}", "agenda", "Off-script"):
        assert key in text


def test_greeting_follows_their_clock():
    from datetime import datetime

    from outreach.personalize import greeting

    assert greeting(None) == "Hi"
    assert greeting(datetime(2026, 1, 1, 9)) == "Good morning"
    assert greeting(datetime(2026, 1, 1, 15)) == "Good afternoon"


def test_long_intro_is_rejected(candidate):
    with pytest.raises(ValueError, match="intro is"):
        Candidate(**{**candidate.model_dump(), "intro": "word " * 30})


def test_followup_opening_asks_for_the_contact_not_a_pitch(warm_in, candidate):
    lead = warm_in.model_copy(update={"applied_for": "Platform Engineer", "contact_name": "Asha K"})
    v = dynamic_variables(lead, candidate, WED_11_IST)
    assert "applied for the Platform Engineer role" in v["opening"]
    assert v["opening"].endswith("Could I speak with Asha in HR?")
    assert candidate.intro.strip() not in v["opening"]  # no pitch on a follow-up
    assert v["role_hint"] == "Platform Engineer"
    nobody = lead.model_copy(update={"contact_name": ""})
    assert dynamic_variables(nobody, candidate, WED_11_IST)["opening"].endswith(
        "whoever handles that hiring?"
    )
