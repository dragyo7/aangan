from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone

import httpx

from app.ai.safety import redact_sensitive_sentences
from app.ai.sarvam import SarvamAIProvider
from app.main import loggable_path
from app.services.reminders import advance_due_date

API = "/api/v1"


def _login(client):
    body = {"email": "fix@example.com", "password": "StrongPass123!", "display_name": "Abhi"}
    token = client.post(f"{API}/auth/register", json=body).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client.post(f"{API}/relatives", json={"full_name": "Kamla Sharma"}).json()["id"]


def test_deleted_memory_text_is_gone_from_export(client):
    rid = _login(client)
    for delete_note in (False, True):
        res = client.post(f"{API}/notes", json={"relative_id": rid, "content": "She loves marigold flowers."}).json()
        mem = res["proposal_result"]["proposals"][0]["id"]
        client.patch(f"{API}/memories/{mem}", json={"status": "approved"})
        assert "marigold" in client.get(f"{API}/auth/export").text
        client.delete(f"{API}/memories/{mem}")
        client.delete(f"{API}/notes/{res['note']['id']}")
        assert "marigold" not in client.get(f"{API}/auth/export").text


def test_late_reminder_keeps_its_time_of_day():
    due = datetime(2027, 1, 3, 18, 0, tzinfo=timezone.utc)
    done = datetime(2027, 1, 5, 9, 13, tzinfo=timezone.utc)
    assert advance_due_date(due, "weekly", from_now=done) == datetime(2027, 1, 12, 18, 0, tzinfo=timezone.utc)


def test_elder_token_is_not_logged():
    assert "SECRET" not in loggable_path("/api/v1/elder-links/public/SECRET/reply")


def test_credentials_are_not_sent_to_sarvam():
    assert redact_sensitive_sentences("Dadi is well. Her OTP is 492817.") == "Dadi is well."
    sent: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.content.decode())
        reply = {"memories": [{"content": "Dadi is doing well.", "category": "health"}]}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    provider = SarvamAIProvider(api_key="k", transport=httpx.MockTransport(handler))
    result = asyncio.run(provider.extract_memories("Kamla", None, "Dadi is well. Her OTP is 492817."))
    assert result.is_ai_generated and len(sent) == 1 and "492817" not in sent[0]


def test_duplicate_sarvam_starters_are_deduplicated():
    def handler(_request: httpx.Request) -> httpx.Response:
        reply = {
            "starters": [
                {"text": "Ask about the Diwali photos you shared.", "basis": "Approved memory"},
                {"text": "  ask about the  diwali photos you shared. ", "basis": "Approved memory"},
                {"text": "Wish her a warm advance happy birthday!", "basis": "Upcoming date"},
            ]
        }
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    provider = SarvamAIProvider(api_key="k", transport=httpx.MockTransport(handler))
    result = asyncio.run(
        provider.generate_conversation_starters("Kamla", "Dadi ji", ["Diwali photos"], ["Birthday soon"], [])
    )
    assert result.is_ai_generated
    assert len(result.starters) == 2
    assert result.starters[0].text == "Ask about the Diwali photos you shared."
    assert result.starters[1].text == "Wish her a warm advance happy birthday!"


def test_browser_recording_type_is_accepted_by_sarvam():
    sent: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.content)
        return httpx.Response(200, json={"transcript": "नमस्ते", "language_code": "hi-IN"})

    provider = SarvamAIProvider(api_key="k", transport=httpx.MockTransport(handler))
    result = asyncio.run(provider.transcribe_audio(b"audio", "note.webm", "audio/webm;codecs=opus", "hi-IN"))
    assert result.transcript == "नमस्ते"
    assert b"Content-Type: audio/webm\r\n" in sent[0] and b"codecs" not in sent[0]
