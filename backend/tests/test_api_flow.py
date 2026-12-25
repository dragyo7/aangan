"""End-to-end API lifecycle, ownership isolation, elder links, and cascade delete tests."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str, name: str = "Aarav"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "display_name": name,
            "family_name": "Sharma Aangan",
            "preferred_language": "en-IN",
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, res.json()


def test_health_endpoint(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_full_core_loop_elder_link_isolation_and_cascade_delete(client: TestClient):
    headers_a, session_a = _register(client, "aarav@example.com", "Aarav")
    headers_b, _session_b = _register(client, "other@example.com", "Other")

    # Self node exists automatically
    rels = client.get("/api/v1/relatives", headers=headers_a).json()
    assert len(rels) == 1 and rels[0]["is_self"] is True
    self_id = rels[0]["id"]

    # Create 5 relatives (Father, Mother, Dadi, Dada, Chacha)
    def add_rel(name: str, gender: str):
        r = client.post(
            "/api/v1/relatives",
            headers=headers_a,
            json={"full_name": name, "gender": gender, "preferred_language": "hi-IN"},
        )
        assert r.status_code == 201, r.text
        return r.json()

    father = add_rel("Rajesh Sharma", "male")
    mother = add_rel("Sunita Sharma", "female")
    dada = add_rel("Harish Sharma", "male")
    dadi = add_rel("Kamla Sharma", "female")
    chacha = add_rel("Manoj Sharma", "male")

    # Owner isolation: User B cannot view User A's relative
    assert client.get(f"/api/v1/relatives/{dadi['id']}", headers=headers_b).status_code == 404
    assert client.get("/api/v1/relatives", headers=headers_b).json()[0]["full_name"] == "Other"

    # Connect family edges
    for src, dst, rt in [
        (father["id"], self_id, "parent"),
        (mother["id"], self_id, "parent"),
        (father["id"], mother["id"], "spouse"),
        (dada["id"], father["id"], "parent"),
        (dadi["id"], father["id"], "parent"),
        (dada["id"], chacha["id"], "parent"),
    ]:
        er = client.post(
            "/api/v1/relationships",
            headers=headers_a,
            json={"from_relative_id": src, "to_relative_id": dst, "relation_type": rt},
        )
        assert er.status_code == 201, er.text

    # Deterministic kinship checks
    dadi_kin = client.get(f"/api/v1/relationships/kinship?to_id={dadi['id']}", headers=headers_a).json()
    assert dadi_kin["english_label"] == "Paternal Grandmother"
    assert dadi_kin["indian_label"] == "Dadi ji"

    chacha_kin = client.get(f"/api/v1/relationships/kinship?to_id={chacha['id']}", headers=headers_a).json()
    assert chacha_kin["english_label"] == "Paternal Uncle"
    assert chacha_kin["indian_label"] == "Chacha / Tau ji"

    # Family tree renders all 6 nodes
    tree = client.get("/api/v1/relationships/tree", headers=headers_a).json()
    assert len(tree["nodes"]) == 6
    assert len(tree["edges"]) == 6

    # Create a due reminder
    due_at = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    rem = client.post(
        "/api/v1/reminders",
        headers=headers_a,
        json={
            "relative_id": dadi["id"],
            "title": "Check on Dadi ji",
            "context_note": "Ask about knee recovery",
            "cadence": "weekly",
            "next_due_at": due_at,
        },
    )
    assert rem.status_code == 201, rem.text
    rem_id = rem.json()["id"]
    assert rem.json()["is_due"] is True

    dash = client.get("/api/v1/dashboard", headers=headers_a).json()
    assert len(dash["due_reminders"]) == 1

    # Voice note rejected without consent or >30s
    bad_voice = client.post(
        "/api/v1/notes",
        headers=headers_a,
        json={
            "relative_id": dadi["id"],
            "content": "Quick test",
            "source": "voice",
            "recording_consent_given": False,
        },
    )
    assert bad_voice.status_code == 400

    too_long = client.post(
        "/api/v1/notes",
        headers=headers_a,
        json={
            "relative_id": dadi["id"],
            "content": "Too long",
            "source": "voice",
            "recording_consent_given": True,
            "voice_duration_seconds": 45,
        },
    )
    assert too_long.status_code in (400, 422)

    # Valid typed note triggers grounded memory proposals (fallback when Sarvam key unset)
    note_resp = client.post(
        "/api/v1/notes",
        headers=headers_a,
        json={
            "relative_id": dadi["id"],
            "content": "Dadi ji is recovering from surgery and enjoys gardening on the terrace.",
            "source": "typed",
            "auto_propose_memories": True,
        },
    )
    assert note_resp.status_code == 201, note_resp.text
    note_id = note_resp.json()["note"]["id"]
    proposals = note_resp.json()["proposal_result"]["proposals"]
    assert len(proposals) >= 1
    assert proposals[0]["status"] == "pending"
    assert proposals[0]["source_note_id"] == note_id

    # Edit & approve first proposal; reject second if present
    approved = client.patch(
        f"/api/v1/memories/{proposals[0]['id']}",
        headers=headers_a,
        json={"content": "Recovering well from knee surgery.", "status": "approved"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    if len(proposals) > 1:
        rej = client.patch(
            f"/api/v1/memories/{proposals[1]['id']}",
            headers=headers_a,
            json={"status": "rejected"},
        )
        assert rej.status_code == 200
        assert rej.json()["status"] == "rejected"

    # Prep card includes approved memory and excludes rejected
    prep = client.get(f"/api/v1/relatives/{dadi['id']}/prep-card", headers=headers_a).json()
    assert any("knee surgery" in m["content"] for m in prep["approved_memories"])
    assert len(prep["pending_proposals"]) == 0
    assert len(prep["conversation_starters"]) >= 1

    # Timeline includes approved memory with source note reference
    timeline = client.get(f"/api/v1/relatives/{dadi['id']}/timeline", headers=headers_a).json()
    mem_entries = [t for t in timeline if t["item_type"] == "approved_memory"]
    assert len(mem_entries) == 1
    assert mem_entries[0]["source_note_id"] == note_id
    assert "gardening" in (mem_entries[0]["source_note_content"] or "")

    # Pause, resume, complete reminder
    paused = client.patch(f"/api/v1/reminders/{rem_id}", headers=headers_a, json={"is_paused": True}).json()
    assert paused["is_paused"] is True and paused["is_due"] is False
    resumed = client.patch(f"/api/v1/reminders/{rem_id}", headers=headers_a, json={"is_paused": False}).json()
    assert resumed["is_paused"] is False
    completed = client.post(f"/api/v1/reminders/{rem_id}/complete", headers=headers_a).json()
    assert completed["last_completed_at"] is not None
    assert completed["is_due"] is False

    # Elder link: generate, public access (no private notes!), reply, revoke
    created_link = client.post(
        "/api/v1/elder-links",
        headers=headers_a,
        json={
            "relative_id": dadi["id"],
            "display_message": "Namaste Dadi ji! Thinking of you.",
            "language_code": "hi-IN",
            "expires_in_hours": 48,
        },
    )
    assert created_link.status_code == 201, created_link.text
    share_token = created_link.json()["share_token"]
    link_id = created_link.json()["link"]["id"]

    pub = client.get(f"/api/v1/elder-links/public/{share_token}")
    assert pub.status_code == 200
    pub_json = pub.json()
    assert pub_json["display_message"] == "Namaste Dadi ji! Thinking of you."
    # Verify NO private notes or surgery details leak!
    assert "surgery" not in str(pub_json).lower()
    assert "gardening" not in str(pub_json).lower()

    reply = client.post(
        f"/api/v1/elder-links/public/{share_token}/reply",
        json={"response_type": "call_me", "message": "Call me after 6 PM beta."},
    )
    assert reply.status_code == 201

    revoked = client.post(f"/api/v1/elder-links/{link_id}/revoke", headers=headers_a)
    assert revoked.status_code == 200 and revoked.json()["is_active"] is False
    assert client.get(f"/api/v1/elder-links/public/{share_token}").status_code == 410

    # Delete relative cascades all dependent data
    del_res = client.delete(f"/api/v1/relatives/{dadi['id']}", headers=headers_a)
    assert del_res.status_code == 204
    assert client.get(f"/api/v1/relatives/{dadi['id']}", headers=headers_a).status_code == 404
    assert client.get(f"/api/v1/reminders", headers=headers_a).json() == []
    assert client.get(f"/api/v1/notes", headers=headers_a).json() == []
    assert client.get(f"/api/v1/memories", headers=headers_a).json() == []
    assert client.get(f"/api/v1/elder-links", headers=headers_a).json() == []


def test_demo_seed_creates_labeled_multi_generation_family(client: TestClient):
    headers, _ = _register(client, "demo@example.com", "Aarav")
    res = client.post("/api/v1/demo/seed", headers=headers)
    assert res.status_code == 201
    assert res.json()["seeded"] is True
    rels = client.get("/api/v1/relatives", headers=headers).json()
    assert len(rels) == 11  # self + 10 demo relatives
    assert any("[DEMO]" in (r["relationship_label"] or "") for r in rels)
