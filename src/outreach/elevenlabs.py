"""Thin ElevenLabs Agents API client: only the calls this system needs."""

from __future__ import annotations

import httpx

BASE_URL = "https://api.elevenlabs.io/v1/convai"


class ElevenLabsError(RuntimeError):
    pass


class ElevenLabs:
    def __init__(self, api_key: str, client: httpx.Client | None = None):
        self.http = client or httpx.Client(
            base_url=BASE_URL, headers={"xi-api-key": api_key}, timeout=30
        )

    def _req(self, method: str, path: str, **kw) -> dict:
        resp = self.http.request(method, path, **kw)
        if resp.is_error:
            raise ElevenLabsError(f"{method} {path} -> {resp.status_code}: {resp.text[:300]}")
        return resp.json() if resp.content else {}

    def upsert_agent(self, payload: dict, agent_id: str = "") -> str:
        if agent_id:
            self._req("PATCH", f"/agents/{agent_id}", json=payload)
            return agent_id
        return self._req("POST", "/agents/create", json=payload)["agent_id"]

    def submit_batch(
        self, name: str, agent_id: str, phone_number_id: str, recipients: list[dict]
    ) -> str:
        """recipients: [{"phone_number": "+1...", "variables": {...}}]. Returns the batch id."""
        body = {
            "call_name": name,
            "agent_id": agent_id,
            "agent_phone_number_id": phone_number_id,
            "recipients": [_recipient(r) for r in recipients],
        }
        return self._req("POST", "/batch-calling/submit", json=body)["id"]

    def get_batch(self, batch_id: str) -> dict:
        return self._req("GET", f"/batch-calling/{batch_id}")

    def get_conversation(self, conversation_id: str) -> dict:
        return self._req("GET", f"/conversations/{conversation_id}")


def _recipient(r: dict) -> dict:
    """One batch row. A Hindi lead starts the call in Hindi (the agent allows this override)."""
    data: dict = {"dynamic_variables": r["variables"]}
    if r.get("language", "en") != "en":
        data["conversation_config_override"] = {"agent": {"language": r["language"]}}
    return {"phone_number": r["phone_number"], "conversation_initiation_client_data": data}
