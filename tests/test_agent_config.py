from outreach.agent_config import build_payload, render_prompt
from outreach.config import Settings


def test_prompt_renders_candidate_and_keeps_runtime_vars(candidate):
    prompt = render_prompt(candidate)
    assert "Alex Example" in prompt and "${" not in prompt
    assert "{{company}}" in prompt  # filled by ElevenLabs per call


def test_payload_has_analysis_and_placeholders(candidate):
    payload = build_payload(Settings(), candidate, voice_id="v1")
    agent = payload["conversation_config"]["agent"]
    assert agent["first_message"] == "{{opening}}"
    assert "opening" in agent["dynamic_variables"]["dynamic_variable_placeholders"]
    criteria = {c["id"] for c in payload["platform_settings"]["evaluation"]["criteria"]}
    assert {"ai_disclosed", "respected_exit"} <= criteria


def test_contact_details_stay_private_until_allowed(candidate):
    hidden = candidate.model_copy(update={"email": "a@example.test"})
    assert "a@example.test" not in render_prompt(hidden)
    shared = hidden.model_copy(update={"share_contact": True})
    assert "a@example.test" in render_prompt(shared)


def test_pronouns_render(candidate):
    she = candidate.model_copy(update={"pronoun": "she"})
    assert "her next role" in render_prompt(she)
