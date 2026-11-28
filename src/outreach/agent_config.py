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
    return Template(text).substitute(c.model_dump())


def build_payload(settings: Settings, c: Candidate, voice_id: str, root: Path = ROOT) -> dict:
    analysis = yaml.safe_load((root / "agent/analysis.yaml").read_text())
    placeholders = {**WEB_DEFAULTS, "opening": web_opening(c)}
    return {
        "name": settings.agent.name,
        "conversation_config": {
            "agent": {
                "first_message": (root / "agent/first_message.md").read_text().strip(),
                "language": "en",
                "dynamic_variables": {"dynamic_variable_placeholders": placeholders},
                "prompt": {
                    "prompt": render_prompt(c, root),
                    "llm": settings.agent.llm,
                    "temperature": settings.agent.temperature,
                    "built_in_tools": {
                        "end_call": _system_tool("end_call"),
                        "voicemail_detection": _system_tool("voicemail_detection"),
                    },
                },
            },
            "tts": {"voice_id": voice_id},
            "conversation": {"max_duration_seconds": settings.agent.max_call_seconds},
        },
        "platform_settings": {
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
