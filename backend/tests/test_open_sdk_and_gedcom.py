"""Tests for OpenAI-compatible BYO/local LLM provider, factory routing, and GEDCOM 5.5.1 export."""

from __future__ import annotations

import asyncio
import json

import httpx

from app.ai.factory import get_ai_provider
from app.ai.fallback import FallbackAIProvider
from app.ai.openai_compat import OpenAICompatibleAIProvider
from app.ai.sarvam import SarvamAIProvider
from app.config import Settings

API = "/api/v1"


def _auth(client, email: str, name: str = "Aarav") -> None:
    r = client.post(f"{API}/auth/register", json={"email": email, "password": "StrongPass123!", "display_name": name})
    assert r.status_code == 201
    client.headers["Authorization"] = f"Bearer {r.json()['access_token']}"


def test_ai_factory_routes_auto_sarvam_openai_compat_and_fallback():
    s_default = Settings(auth_mode="local", sarvam_api_key="", openai_compat_base_url="", openai_compat_model="")
    assert isinstance(get_ai_provider(s_default), FallbackAIProvider)

    s_byo = Settings(
        auth_mode="local",
        sarvam_api_key="",
        openai_compat_base_url="http://localhost:11434/v1",
        openai_compat_model="gemma3:4b",
    )
    assert isinstance(get_ai_provider(s_byo), OpenAICompatibleAIProvider)

    s_both = Settings(
        auth_mode="local",
        sarvam_api_key="sk-test-sarvam",
        openai_compat_base_url="http://localhost:11434/v1",
        openai_compat_model="gemma3:4b",
    )
    assert isinstance(get_ai_provider(s_both), SarvamAIProvider)

    s_override = s_both.model_copy(update={"ai_provider": "openai_compat"})
    assert isinstance(get_ai_provider(s_override), OpenAICompatibleAIProvider)

    s_fb = s_both.model_copy(update={"ai_provider": "fallback"})
    assert isinstance(get_ai_provider(s_fb), FallbackAIProvider)


def test_openai_compat_extract_starters_translate_and_safety_filters():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        calls.append(body)
        prompt = body["messages"][1]["content"]
        if "Note:" in prompt:
            # First call simulates older local server rejecting response_format
            if "response_format" in body:
                return httpx.Response(400, text="response_format is not supported by this model")
            payload = {
                "memories": [
                    {"content": "Enjoys tending marigold pots every morning.", "category": "interest"},
                    {"content": "Her bank OTP is 482913.", "category": "life_update"},
                ]
            }
        elif "approved_memories" in prompt:
            payload = {
                "starters": [
                    {"text": "How are the marigold pots doing this week?", "basis": "Approved interest"},
                    {"text": "how are the marigold pots doing this week?", "basis": "Duplicate check"},
                ]
            }
        else:
            payload = {"translated_text": "नमस्ते दादी जी, कैसे हैं आप?"}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(payload)}}]})

    provider = OpenAICompatibleAIProvider(
        base_url="http://localhost:11434",
        model="gemma3:4b",
        transport=httpx.MockTransport(handler),
    )

    async def _run():
        ext = await provider.extract_memories("Kamla", "Dadi ji", "Enjoys tending marigold pots every morning.")
        assert ext.is_ai_generated is True
        assert ext.provider == "openai-compat:gemma3:4b"
        assert len(ext.proposals) == 1
        assert "marigold" in ext.proposals[0].content
        assert "482913" not in ext.proposals[0].content

        starters = await provider.generate_conversation_starters(
            "Kamla", "Dadi ji", ["Enjoys tending marigold pots every morning."], [], []
        )
        assert starters.is_ai_generated is True
        assert len(starters.starters) == 1

        tr = await provider.translate_text("Namaste Dadi ji, how are you?", "en-IN", "hi-IN")
        assert tr.available is True
        assert "नमस्ते" in (tr.translated_text or "")

    asyncio.run(_run())
    # Verifies retry without response_format happened cleanly
    assert "response_format" in calls[0]
    assert "response_format" not in calls[1]


def test_openai_compat_http_error_falls_back_gracefully():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="model loading")

    provider = OpenAICompatibleAIProvider(
        base_url="http://localhost:11434/v1",
        model="gemma3:4b",
        transport=httpx.MockTransport(handler),
    )
    res = asyncio.run(provider.extract_memories("Kamla", "Dadi ji", "Recovering well from knee surgery."))
    assert res.is_ai_generated is False
    assert res.provider == "extractive_fallback"


def test_gedcom_export_structure_and_privacy(client):
    _auth(client, "ged-owner@example.com")
    dadi = client.post(
        f"{API}/relatives",
        json={
            "full_name": "Kamla Sharma",
            "nickname": "Dadi",
            "gender": "female",
            "birth_date": "1950-05-12",
            "city": "Udaipur",
            "phone": "+91-9876543210",
            "email": "kamla@example.com",
            "notes": "PRIVATE_PROFILE_SECRET",
        },
    ).json()
    dad = client.post(
        f"{API}/relatives",
        json={"full_name": "Rajesh Sharma", "gender": "male", "city": "Jaipur"},
    ).json()
    client.post(
        f"{API}/relationships",
        json={"from_relative_id": dadi["id"], "to_relative_id": dad["id"], "relation_type": "parent"},
    )
    client.post(
        f"{API}/notes",
        json={"relative_id": dadi["id"], "content": "PRIVATE_NOTE_NEVER_IN_GEDCOM"},
    )

    resp = client.get(f"{API}/relatives/export.ged")
    assert resp.status_code == 200
    assert "attachment;" in resp.headers["content-disposition"]
    assert "no-store" in resp.headers["cache-control"]
    body = resp.text
    assert "0 HEAD" in body
    assert "2 VERS 5.5.1" in body
    assert "1 CHAR UTF-8" in body
    assert "1 NAME Kamla /Sharma/" in body
    assert "2 NICK Dadi" in body
    assert "1 SEX F" in body
    assert "2 DATE 12 MAY 1950" in body
    assert "2 PLAC Udaipur" in body
    assert "0 @F1@ FAM" in body
    assert "1 CHIL" in body
    assert "0 TRLR" in body
    # Strict privacy checks
    assert "PRIVATE_PROFILE_SECRET" not in body
    assert "PRIVATE_NOTE_NEVER_IN_GEDCOM" not in body
    assert "9876543210" not in body
    assert "kamla@example.com" not in body
