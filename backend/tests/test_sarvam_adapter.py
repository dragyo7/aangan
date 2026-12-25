"""Contract tests for SarvamAIProvider verifying exact endpoints, models, and graceful fallbacks."""

import asyncio
import json

import httpx

from app.ai.sarvam import SarvamAIProvider


def test_sarvam_stt_uses_saaras_v4_and_auth_header():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["key"] = request.headers.get("api-subscription-key")
        seen["body"] = request.content.decode("utf-8", errors="ignore")
        return httpx.Response(200, json={"transcript": "Namaste Dadi ji", "language_code": "hi-IN"})

    provider = SarvamAIProvider(api_key="test-key", transport=httpx.MockTransport(handler))
    res = asyncio.run(provider.transcribe_audio(b"fakewav", "clip.wav", "audio/wav", "hi-IN"))
    assert res.available is True
    assert res.provider == "saaras:v4"
    assert res.transcript == "Namaste Dadi ji"
    assert seen["url"] == "https://api.sarvam.ai/speech-to-text"
    assert seen["key"] == "test-key"
    assert "saaras:v4" in seen["body"]


def test_sarvam_llm_memory_extraction_uses_v2_and_strict_schema():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "memories": [
                                        {"content": "Recovering from knee surgery.", "category": "health"},
                                        {"content": "Enjoys gardening.", "category": "interest"},
                                    ]
                                }
                            )
                        }
                    }
                ]
            },
        )

    provider = SarvamAIProvider(api_key="test-key", transport=httpx.MockTransport(handler))
    res = asyncio.run(provider.extract_memories("Kamla", "Dadi ji", "Recovering from knee surgery and enjoys gardening."))
    assert seen["url"] == "https://api.sarvam.ai/v2/chat/completions"
    assert seen["payload"]["model"] == "sarvam-105b"
    assert seen["payload"]["response_format"]["type"] == "json_object"
    assert res.is_ai_generated is True
    assert res.provider == "sarvam-105b"
    assert len(res.proposals) == 2
    assert res.proposals[0].category == "health"


def test_sarvam_llm_handles_whitespace_json_keys_and_placeholder_items():
    """Regression test for live sarvam-105b quirk returning padded keys or '...' placeholders."""
    raw = (
        '```json\n'
        '{"memories": ['
        '{"      content": "Kamla Sharma wants Diwali photos.", "category": "preference"},'
        '{"content": "...", "category": "family"}'
        ']}\n```'
    )

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": raw}}]})

    provider = SarvamAIProvider(api_key="test-key", transport=httpx.MockTransport(handler))
    res = asyncio.run(provider.extract_memories("Kamla", "Dadi ji", "Wants Diwali photos."))
    assert res.is_ai_generated is True
    assert len(res.proposals) == 1
    assert res.proposals[0].content == "Kamla Sharma wants Diwali photos."


def test_sarvam_tts_uses_bulbul_v4_flash():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(200, json={"request_id": "req_1", "audios": ["UklGRg=="]})

    provider = SarvamAIProvider(api_key="test-key", transport=httpx.MockTransport(handler))
    res = asyncio.run(provider.synthesize_speech("Namaste", "hi-IN"))
    assert seen["url"] == "https://api.sarvam.ai/text-to-speech"
    assert seen["payload"]["model"] == "bulbul:v4-flash"
    assert seen["payload"]["speaker"] == "kavya_hi_conversational"
    assert res.available is True
    assert res.audio_base64 == "UklGRg=="


def test_sarvam_unavailable_gracefully_falls_back():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "overloaded"})

    provider = SarvamAIProvider(api_key="test-key", transport=httpx.MockTransport(handler))
    stt = asyncio.run(provider.transcribe_audio(b"abc", "a.wav", "audio/wav", "en-IN"))
    assert stt.available is False

    mem = asyncio.run(provider.extract_memories("Kamla", "Dadi ji", "Dadi is recovering from surgery and enjoys gardening."))
    assert mem.is_ai_generated is False
    assert mem.provider == "extractive_fallback"
    assert len(mem.proposals) >= 1

    tts = asyncio.run(provider.synthesize_speech("Hello", "en-IN"))
    assert tts.available is False
    assert tts.provider == "browser_fallback"
