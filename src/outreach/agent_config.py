"""Agent-as-code: render the ElevenLabs agent payload from the prompt files and candidate profile.

Deploy-time values use ${name} (filled from config/candidate.yaml).
Per-call values use {{name}} (ElevenLabs dynamic variables, filled at dial time).
"""

from __future__ import annotations

from pathlib import Path
from string import Template

import yaml

from .config import ROOT, Candidate, Settings
from .personalize import WEB_DEFAULTS, web_opening


def render_prompt(c: Candidate, root: Path = ROOT) -> str:
    text = (root / "agent/system_prompt.md").read_text()
    return Template(text).substitute(c.prompt_vars())


def build_payload(settings: Settings, c: Candidate, voice_id: str, root: Path = ROOT) -> dict:
    analysis = yaml.safe_load((root / "agent/analysis.yaml").read_text())
    placeholders = {**WEB_DEFAULTS, "opening": web_opening(c)}
    return {
        "name": settings.agent.name,
        "conversation_config": {
            "agent": {
                "first_message": (root / "agent/first_message.md").read_text().strip(),
                "language": "en",
                # Hindi replies keep English tech words, the way Hinglish speakers talk.
                "hinglish_mode": True,
                "max_conversation_duration_message": (
                    "Sorry, I have to wrap up here. I'll follow up by email. Thank you!"
                ),
                "dynamic_variables": {"dynamic_variable_placeholders": placeholders},
                "prompt": {
                    "prompt": render_prompt(c, root),
                    "llm": settings.agent.llm,
                    "timezone": settings.agent.timezone,
                    "temperature": settings.agent.temperature,
                    "built_in_tools": {
                        "end_call": _system_tool("end_call"),
                        "voicemail_detection": _system_tool("voicemail_detection"),
                        "language_detection": _system_tool("language_detection"),
                    },
                },
            },
            # Credit-lean, low-latency turns: answer quickly, filler while the LLM thinks,
            # hang up after 15 s of silence.
            "tts": {"voice_id": voice_id, "model_id": "eleven_flash_v2", "similarity_boost": 0.85},
            "turn": {
                "turn_eagerness": "normal",
                "speculative_turn": True,
                "turn_timeout": 6,
                "silence_end_call_timeout": 15,
                "soft_timeout_config": {
                    "timeout_seconds": 1.5,
                    "message": "Mm-hmm.",
                    "additional_soft_timeout_messages": ["Right."],
                    "disable_until_first_user_message": True,
                },
            },
            # Hindi and Hinglish: the language tool switches mid-call; flash v2.5 speaks Hindi.
            "language_presets": {
                "hi": {
                    "overrides": {
                        "tts": {"model_id": "eleven_flash_v2_5", "voice_id": voice_id},
                        "turn": {"soft_timeout_config": {"message": "Hmm, ek second."}},
                    }
                }
            },
            "conversation": {"max_duration_seconds": settings.agent.max_call_seconds},
        },
        "platform_settings": {
            # Lets a batch row open the call in Hindi for leads marked language=hi.
            "overrides": {"conversation_config_override": {"agent": {"language": True}}},
            "data_collection": analysis["data_collection"],
            "evaluation": {
                "criteria": [
                    {
                        "id": e["id"],
                        "name": e["name"],
                        "type": "prompt",
                        "conversation_goal_prompt": e["prompt"],
                    }
                    for e in analysis["evaluation"]
                ]
            },
        },
    }


def _system_tool(kind: str) -> dict:
    return {"type": "system", "name": kind, "description": "", "params": {"system_tool_type": kind}}
