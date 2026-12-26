"""Tests for connected features:
- Revocable private RFC 5545 .ics calendar feed (token hashing, rotation, revocation, privacy)
- Source-cited multilingual search (approved memories + notes only, Indic scripts, isolation)
- Two-person deterministic kinship path explorer (isolation & path steps)
"""

from __future__ import annotations

from app.main import loggable_path

API = "/api/v1"


def _auth(client, email: str, name: str = "Aarav") -> str:
    r = client.post(f"{API}/auth/register", json={"email": email, "password": "StrongPass123!", "display_name": name})
    assert r.status_code == 201
    token = r.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return token


def test_calendar_feed_rotate_privacy_and_revoke(client):
    _auth(client, "cal-owner@example.com")
    assert client.get(f"{API}/calendar").json()["enabled"] is False

    rel = client.post(
        f"{API}/relatives",
        json={"full_name": "Kamla Sharma", "phone": "+91-9876543210", "birth_date": "1950-05-12"},
    ).json()
    client.post(
        f"{API}/reminders",
        json={
            "relative_id": rel["id"],
            "title": "Sunday call with Dadi",
            "cadence": "weekly",
            "next_due_at": "2027-01-03T18:00:00Z",
            "context_note": "PRIVATE_MEDICAL_SECRET",
        },
    )
    client.post(
        f"{API}/notes",
        json={"relative_id": rel["id"], "content": "PRIVATE_NOTE_NEVER_IN_ICS about knee surgery."},
    )

    rot1 = client.post(f"{API}/calendar/rotate")
    assert rot1.status_code == 200
    url1 = rot1.json()["feed_url"]
    tok1 = url1.rsplit("/", 1)[1].removesuffix(".ics")
    assert "SECRET" not in loggable_path(f"/api/v1/calendar/feed/{tok1}.ics")
    assert tok1 not in loggable_path(f"/api/v1/calendar/feed/{tok1}.ics")

    # Fetch without auth header (calendar apps don't send Bearer tokens)
    saved_hdr = client.headers.pop("Authorization")
    ics = client.get(f"{API}/calendar/feed/{tok1}.ics")
    assert ics.status_code == 200
    assert "text/calendar" in ics.headers["content-type"]
    assert "no-store" in ics.headers["cache-control"]
    body = ics.text
    assert "BEGIN:VCALENDAR" in body
    assert "Sunday call with Dadi (Kamla Sharma)" in body
    assert "RRULE:FREQ=WEEKLY" in body
    assert "Kamla Sharma — Birthday" in body
    # Strict privacy checks: zero private notes, context notes, or phone numbers!
    assert "PRIVATE_MEDICAL_SECRET" not in body
    assert "PRIVATE_NOTE_NEVER_IN_ICS" not in body
    assert "9876543210" not in body
    client.headers["Authorization"] = saved_hdr

    # Rotating invalidates old token immediately
    rot2 = client.post(f"{API}/calendar/rotate")
    tok2 = rot2.json()["feed_url"].rsplit("/", 1)[1].removesuffix(".ics")
    assert tok2 != tok1
    assert client.get(f"{API}/calendar/feed/{tok1}.ics").status_code == 404
    assert client.get(f"{API}/calendar/feed/{tok2}.ics").status_code == 200

    # VALARM default on, alarms=0 disables, festivals=1 adds Indian festivals, download=1 sets attachment
    assert "BEGIN:VALARM" in body
    assert "TRIGGER:-PT30M" in body
    assert "TRIGGER:-PT15H" in body
    assert "Diwali" not in body

    fest_ics = client.get(f"{API}/calendar/feed/{tok2}.ics?festivals=1&alarms=0&download=1")
    assert fest_ics.status_code == 200
    assert fest_ics.headers["content-disposition"].startswith("attachment;")
    assert "Diwali" in fest_ics.text
    assert "BEGIN:VALARM" not in fest_ics.text

    # UTF-8 octet line folding never splits multibyte Devanagari characters
    long_rel = client.post(
        f"{API}/relatives",
        json={"full_name": "श्रीमती कमला देवी शर्मा (दादी जी उदयपुर वाली)", "birth_date": "1949-08-15"},
    ).json()
    folded_res = client.get(f"{API}/calendar/feed/{tok2}.ics")
    assert folded_res.status_code == 200
    for line in folded_res.text.split("\r\n"):
        assert len(line.encode("utf-8")) <= 75
    assert long_rel["id"] in folded_res.text.replace("\r\n ", "")

    # Revoking returns HTTP 410
    rev = client.delete(f"{API}/calendar")
    assert rev.status_code == 200 and rev.json()["enabled"] is False
    assert client.get(f"{API}/calendar/feed/{tok2}.ics").status_code == 410


def test_multilingual_search_isolation_and_approval_gate(client):
    tok_a = _auth(client, "search-a@example.com")
    rel = client.post(f"{API}/relatives", json={"full_name": "Indira Deshmukh"}).json()
    note = client.post(
        f"{API}/notes",
        json={"relative_id": rel["id"], "content": "आजीने दिवाळीचे फोटो मागितले आणि गोड खाणे टाळले."},
    ).json()
    prop_id = note["proposal_result"]["proposals"][0]["id"]
    # Pending proposal should NOT appear in approved_memory results yet
    hits_before = client.get(f"{API}/search", params={"q": "दिवाळीचे"}).json()
    assert all(h["kind"] != "approved_memory" for h in hits_before)
    assert any(h["kind"] == "note" for h in hits_before)

    # Approve memory → now appears with source_note_preview
    client.patch(f"{API}/memories/{prop_id}", json={"status": "approved", "content": "Wants Diwali photos from Pune."})
    hits_en = client.get(f"{API}/search", params={"q": "diwali pune"}).json()
    assert any(h["kind"] == "approved_memory" and h["source_note_preview"] for h in hits_en)

    # Isolation: user B sees zero results for user A's family
    _auth(client, "search-b@example.com", name="Rohan")
    assert client.get(f"{API}/search", params={"q": "diwali"}).json() == []
    assert client.get(f"{API}/search", params={"q": "दिवाळीचे"}).json() == []
    # Restore check just to ensure tok_a still works
    client.headers["Authorization"] = f"Bearer {tok_a}"
    assert len(client.get(f"{API}/search", params={"q": "Indira"}).json()) >= 1


def test_kinship_path_explorer_and_isolation(client):
    tok_a = _auth(client, "path-a@example.com")
    p = client.post(f"{API}/relatives", json={"full_name": "Rajesh", "gender": "male"}).json()
    dadi = client.post(f"{API}/relatives", json={"full_name": "Kamla", "gender": "female"}).json()
    me = next(r["id"] for r in client.get(f"{API}/relatives").json() if r["is_self"])
    client.post(f"{API}/relationships", json={"from_relative_id": dadi["id"], "to_relative_id": p["id"], "relation_type": "parent"})
    client.post(f"{API}/relationships", json={"from_relative_id": p["id"], "to_relative_id": me, "relation_type": "parent"})

    path_res = client.get(f"{API}/relatives/kinship-path", params={"from_id": me, "to_id": dadi["id"]})
    assert path_res.status_code == 200
    data = path_res.json()
    assert data["english_label"] == "Paternal Grandmother"
    assert data["indian_label"] == "Dadi ji"
    assert len(data["path_names"]) == 3

    # Cross-family isolation
    _auth(client, "path-b@example.com", name="Stranger")
    me_b = next(r["id"] for r in client.get(f"{API}/relatives").json() if r["is_self"])
    assert client.get(f"{API}/relatives/kinship-path", params={"from_id": me_b, "to_id": dadi["id"]}).status_code == 404
    client.headers["Authorization"] = f"Bearer {tok_a}"


def test_elder_voice_reply_transcribe_consent_validation_and_revocation(client):
    import io
    import struct
    import wave

    _auth(client, "elder-stt@example.com")
    rel = client.post(f"{API}/relatives", json={"full_name": "Kamla Sharma"}).json()
    created = client.post(
        f"{API}/elder-links",
        json={"relative_id": rel["id"], "display_message": "Namaste Dadi ji", "language_code": "hi-IN"},
    ).json()
    tok = created["share_token"]
    link_id = created["link"]["id"]

    # Build a valid 1-second silent WAV in RAM
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(struct.pack("<" + "h" * 16000, *([0] * 16000)))
    wav_bytes = buf.getvalue()

    saved_hdr = client.headers.pop("Authorization")
    # 1. Missing consent -> 400
    no_consent = client.post(
        f"{API}/elder-links/public/{tok}/transcribe",
        files={"file": ("reply.wav", wav_bytes, "audio/wav")},
        data={"consent_given": "false"},
    )
    assert no_consent.status_code == 400

    # 2. Spoofed fake MP3 -> 415
    spoof = client.post(
        f"{API}/elder-links/public/{tok}/transcribe",
        files={"file": ("reply.mp3", b"NOT_AN_AUDIO_FILE_AT_ALL", "audio/mpeg")},
        data={"consent_given": "true"},
    )
    assert spoof.status_code == 415

    # 3. Valid WAV + consent -> 200 graceful response (offline fallback in local test mode)
    ok = client.post(
        f"{API}/elder-links/public/{tok}/transcribe",
        files={"file": ("reply.wav", wav_bytes, "audio/wav")},
        data={"consent_given": "true"},
    )
    assert ok.status_code == 200
    assert "available" in ok.json()

    # 4. Revoked link -> 410
    client.headers["Authorization"] = saved_hdr
    client.post(f"{API}/elder-links/{link_id}/revoke")
    client.headers.pop("Authorization")
    revoked = client.post(
        f"{API}/elder-links/public/{tok}/transcribe",
        files={"file": ("reply.wav", wav_bytes, "audio/wav")},
        data={"consent_given": "true"},
    )
    assert revoked.status_code == 410
    client.headers["Authorization"] = saved_hdr
