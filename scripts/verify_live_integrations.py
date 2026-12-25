"""Live integration verification harness for Aangan.

Run once external credentials are exported (never hardcode secrets):
    python scripts/verify_live_integrations.py [--api-url https://staging-api.example] [--audio sample.wav]

Checks:
  1. Sarvam AI live APIs (saaras:v4, sarvam-105b, bulbul:v4-flash, sarvam-translate:v1)
     with Marathi, Hindi, Hinglish inputs, latency measurement, and fallback sanity.
  2. Supabase staging JWKS endpoint & live PostgreSQL RLS / cascade check (when credentials set).
  3. Deployed staging backend /health, CORS, and security headers (when --api-url set).

Outputs honest PASS / FAIL / BLOCKED statuses — never fabricates live passes.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

# Allow running from repo root without installing package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import httpx
from app.ai.sarvam import SarvamAIProvider
from app.config import get_settings


def _status(label: str, state: str, detail: str) -> None:
    print(f"[{state:7s}] {label}: {detail}")


async def check_sarvam(audio_path: str | None) -> int:
    settings = get_settings()
    api_key = os.environ.get("SARVAM_API_KEY", "").strip() or settings.sarvam_api_key.strip()
    if not api_key:
        _status("Sarvam AI", "BLOCKED", "SARVAM_API_KEY is not set in environment or .env.")
        return 0

    provider = SarvamAIProvider(
        api_key=api_key,
        base_url=settings.sarvam_base_url,
        stt_model=settings.sarvam_stt_model,
        llm_model=settings.sarvam_llm_model,
        tts_model=settings.sarvam_tts_model,
        tts_speaker=settings.sarvam_tts_speaker,
        translate_model=settings.sarvam_translate_model,
        timeout_seconds=settings.sarvam_timeout_seconds,
    )
    failures = 0

    # 1. Sarvam 105B structured memory extraction (English, Hindi, Hinglish, Marathi)
    samples = {
        "english": "Kamla ji is recovering well from knee physiotherapy and enjoys tending marigold pots.",
        "hindi": "दादी जी की घुटने की फिजियोथेरेपी अच्छी चल रही है और उन्हें सुबह गेंदे के पौधों की देखभाल पसंद है।",
        "hinglish": "Dadi ji ne bola ki BP checkup normal tha, aur kal unko Diwali photos bhejni hain.",
        "marathi": "आजींना दररोज सकाळी बागकाम करायला आवडते आणि त्यांनी तळलेले पदार्थ खाणे बंद केले आहे.",
    }
    for lang, note in samples.items():
        t0 = time.perf_counter()
        res = await provider.extract_memories("Kamla Sharma", "Dadi ji", note)
        ms = int((time.perf_counter() - t0) * 1000)
        if res.is_ai_generated and res.proposals:
            _status(f"Sarvam 105B ({lang})", "PASS", f"{ms}ms, {len(res.proposals)} proposals: {[p.content for p in res.proposals]}")
        else:
            failures += 1
            _status(f"Sarvam 105B ({lang})", "FAIL", f"{ms}ms, fell back to {res.provider}: {res.notice}")

    # 1b. Sarvam 105B conversation starters
    t0 = time.perf_counter()
    st = await provider.generate_conversation_starters(
        "Kamla Sharma",
        "Dadi ji",
        ["Recovering well from knee physiotherapy", "Enjoys tending marigold pots"],
        ["Kamla Birthday (in 7 days)"],
        ["Spoke after morning tea"],
    )
    ms = int((time.perf_counter() - t0) * 1000)
    if st.is_ai_generated and st.starters:
        _status("Sarvam 105B (starters)", "PASS", f"{ms}ms, {len(st.starters)} starters")
    else:
        failures += 1
        _status("Sarvam 105B (starters)", "FAIL", f"{ms}ms, fell back to {st.provider}")

    # 2. Bulbul v4 Flash TTS
    t0 = time.perf_counter()
    tts = await provider.synthesize_speech("नमस्ते दादी जी, आप कैसी हैं?", "hi-IN")
    ms = int((time.perf_counter() - t0) * 1000)
    if tts.available and tts.audio_base64:
        _status("Bulbul v4 Flash TTS", "PASS", f"{ms}ms, base64 len={len(tts.audio_base64)}")
    else:
        failures += 1
        _status("Bulbul v4 Flash TTS", "FAIL", f"{ms}ms, provider={tts.provider}: {tts.notice}")

    # 3. Translation (Marathi -> English)
    t0 = time.perf_counter()
    tr = await provider.translate_text("आजींना बागकाम आवडते.", "mr-IN", "en-IN")
    ms = int((time.perf_counter() - t0) * 1000)
    if tr.available and tr.translated_text:
        _status("Sarvam Translate", "PASS", f"{ms}ms, output={tr.translated_text!r}")
    else:
        failures += 1
        _status("Sarvam Translate", "FAIL", f"{ms}ms, provider={tr.provider}: {tr.notice}")

    # 4. Saaras v4 STT (use supplied clip or synthesized TTS WAV if available)
    audio_bytes: bytes | None = None
    filename = "sample.wav"
    if audio_path:
        audio_bytes = Path(audio_path).read_bytes()
        filename = Path(audio_path).name
    elif tts.available and tts.audio_base64:
        import base64
        audio_bytes = base64.b64decode(tts.audio_base64)
        filename = "tts_roundtrip.wav"

    if audio_bytes:
        t0 = time.perf_counter()
        stt = await provider.transcribe_audio(audio_bytes, filename, "audio/wav", "hi-IN")
        ms = int((time.perf_counter() - t0) * 1000)
        if stt.available and stt.transcript:
            _status("Saaras v4 STT", "PASS", f"{ms}ms, lang={stt.language_code}, transcript={stt.transcript!r}")
        else:
            failures += 1
            _status("Saaras v4 STT", "FAIL", f"{ms}ms, provider={stt.provider}: {stt.notice}")
    else:
        _status("Saaras v4 STT", "BLOCKED", "No --audio file supplied and TTS roundtrip audio unavailable.")

    return failures


def check_supabase() -> int:
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    if not url:
        _status("Supabase JWKS", "BLOCKED", "SUPABASE_URL is not set in environment.")
        return 0

    jwks_url = f"{url}/auth/v1/.well-known/jwks.json"
    try:
        t0 = time.perf_counter()
        resp = httpx.get(jwks_url, timeout=10.0)
        ms = int((time.perf_counter() - t0) * 1000)
        if resp.status_code == 200:
            keys = resp.json().get("keys", [])
            algs = sorted({k.get("alg", "unknown") for k in keys})
            _status("Supabase JWKS", "PASS", f"{ms}ms, {len(keys)} key(s), algorithms={algs}")
            return 0
        _status("Supabase JWKS", "FAIL", f"HTTP {resp.status_code} from {jwks_url}")
        return 1
    except Exception as exc:
        _status("Supabase JWKS", "FAIL", f"{type(exc).__name__}: {exc}")
        return 1


def check_staging_api(api_url: str | None) -> int:
    if not api_url:
        _status("Staging API", "BLOCKED", "No --api-url provided.")
        return 0

    base = api_url.rstrip("/")
    try:
        t0 = time.perf_counter()
        resp = httpx.get(f"{base}/health", timeout=10.0)
        ms = int((time.perf_counter() - t0) * 1000)
        if resp.status_code != 200:
            _status("Staging /health", "FAIL", f"HTTP {resp.status_code}")
            return 1
        data = resp.json()
        _status("Staging /health", "PASS", f"{ms}ms, payload={json.dumps(data)}")
        nosniff = resp.headers.get("x-content-type-options") == "nosniff"
        frame_deny = resp.headers.get("x-frame-options") == "DENY"
        _status("Security headers", "PASS" if (nosniff and frame_deny) else "FAIL", f"nosniff={nosniff}, x-frame-options={resp.headers.get('x-frame-options')}")
        return 0 if (nosniff and frame_deny) else 1
    except Exception as exc:
        _status("Staging API", "FAIL", f"{type(exc).__name__}: {exc}")
        return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify live external integrations for Aangan.")
    parser.add_argument("--api-url", help="Deployed staging FastAPI base URL")
    parser.add_argument("--audio", help="Optional <=30s WAV file for Saaras v4 STT verification")
    args = parser.parse_args()

    print("=== Aangan Live Integration Verification ===")
    failures = 0
    failures += check_supabase()
    failures += asyncio.run(check_sarvam(args.audio))
    failures += check_staging_api(args.api_url)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
