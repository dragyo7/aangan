"""Seed and functionally verify a persistent local QA database with synthetic dummy data.

Stores the SQLite database AND the complete account/entity record strictly under
`backend/data/` (gitignored). Never touches hosted Supabase or production data.

Usage:
    python scripts/seed_qa_database.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
DATA_DIR = BACKEND_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "aangan_qa.db"
RECORD_JSON = DATA_DIR / "QA_ACCOUNTS_AND_DATA_RECORD.json"
RECORD_MD = DATA_DIR / "QA_ACCOUNTS_AND_DATA_RECORD.md"

# Configure isolated local QA environment BEFORE importing app modules.
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH.as_posix()}"
os.environ["AUTH_MODE"] = "local"
os.environ["APP_ENV"] = "development"
os.environ["LOCAL_JWT_SECRET"] = "local-qa-persistent-dev-secret-not-for-production-2026"
os.environ["SARVAM_API_KEY"] = ""
os.environ["PUBLIC_APP_URL"] = "http://localhost:5173"

sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.security import rate_limiter  # noqa: E402


DUMMY_ACCOUNTS = [
    {
        "key": "sharma_en_hi",
        "email": "aarav.sharma.qa@example.com",
        "password": "QaDummy!2026#Sharma",
        "display_name": "Aarav Sharma",
        "family_name": "Sharma Aangan (QA)",
        "preferred_language": "hi-IN",
        "persona": "Busy adult child living away from parents (EN/HI household)",
    },
    {
        "key": "deshmukh_mr",
        "email": "meera.deshmukh.qa@example.com",
        "password": "QaDummy!2026#Deshmukh",
        "display_name": "Meera Deshmukh",
        "family_name": "Deshmukh Parivar (QA)",
        "preferred_language": "mr-IN",
        "persona": "Marathi household organiser caring for grandparents",
    },
    {
        "key": "nair_privacy",
        "email": "rohan.nair.qa@example.com",
        "password": "QaDummy!2026#Nair",
        "display_name": "Rohan Nair",
        "family_name": "Nair Courtyard (QA)",
        "preferred_language": "en-IN",
        "persona": "Privacy-conscious user & cross-family isolation test account",
    },
]


def _auth_hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def main() -> None:
    rate_limiter.reset()
    # Rebuild cleanly so re-running produces deterministic documented records.
    if DB_PATH.exists():
        DB_PATH.unlink()
    Base.metadata.create_all(bind=engine)

    app = create_app()
    record: dict[str, object] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "database_path": str(DB_PATH),
        "auth_mode": "local (SQLite, offline AI fallback)",
        "accounts": [],
        "functional_checks": {},
    }
    checks: dict[str, object] = {}

    with TestClient(app) as client:
        # ── Health ──────────────────────────────────────────────────────────
        r_health = client.get("/health")
        assert r_health.status_code == 200
        checks["health"] = r_health.json()

        tokens: dict[str, str] = {}
        account_records: list[dict[str, object]] = []

        # ── Account 1: Sharma Aangan (EN/HI + [DEMO] seed) ─────────────────
        acc1 = DUMMY_ACCOUNTS[0]
        r1 = client.post("/api/v1/auth/register", json={
            "email": acc1["email"],
            "password": acc1["password"],
            "display_name": acc1["display_name"],
            "family_name": acc1["family_name"],
            "preferred_language": acc1["preferred_language"],
        })
        assert r1.status_code == 201, r1.text
        t1 = r1.json()["access_token"]
        u1_id = r1.json()["user_id"]
        tokens["sharma"] = t1

        client.patch("/api/v1/auth/onboarding", headers=_auth_hdr(t1), json={"onboarding_completed": True})
        r_seed = client.post("/api/v1/demo/seed", headers=_auth_hdr(t1))
        assert r_seed.status_code == 201, r_seed.text
        checks["demo_seed_count"] = r_seed.json()["relatives_added"]

        rels1 = client.get("/api/v1/relatives", headers=_auth_hdr(t1)).json()
        dadi = next(r for r in rels1 if "Dadi" in (r.get("relationship_override") or "") or "Kamla" in r["full_name"])

        # Add a Hindi elder link + reply, and a revoked English elder link
        lnk_hi = client.post("/api/v1/elder-links", headers=_auth_hdr(t1), json={
            "relative_id": dadi["id"],
            "display_message": "नमस्ते दादी जी! आज आपकी याद आ रही थी। रविवार को शाम को फ़ोन करेंगे।",
            "language_code": "hi-IN",
            "expires_in_hours": 168,
        }).json()
        r_pub_hi = client.get(f"/api/v1/elder-links/public/{lnk_hi['share_token']}")
        assert r_pub_hi.status_code == 200
        r_rep_hi = client.post(
            f"/api/v1/elder-links/public/{lnk_hi['share_token']}/reply",
            json={"response_type": "doing_well"},
        )
        assert r_rep_hi.status_code == 201

        lnk_en_rev = client.post("/api/v1/elder-links", headers=_auth_hdr(t1), json={
            "relative_id": dadi["id"],
            "display_message": "Hello Dadi ji, testing a revoked link!",
            "language_code": "en-IN",
            "expires_in_hours": 72,
        }).json()
        r_rev = client.post(f"/api/v1/elder-links/{lnk_en_rev['link']['id']}/revoke", headers=_auth_hdr(t1))
        assert r_rev.status_code == 200
        checks["revoked_elder_link_status"] = client.get(
            f"/api/v1/elder-links/public/{lnk_en_rev['share_token']}"
        ).status_code

        # Add a post-call note + approve one memory + check prep card cache
        note1 = client.post("/api/v1/notes", headers=_auth_hdr(t1), json={
            "relative_id": dadi["id"],
            "content": "She enjoyed morning walks in the park and stopped drinking sweet chai. Her Pune pin code is 411001.",
            "source": "typed",
            "language_code": "en-IN",
        }).json()
        checks["sharma_note_proposals"] = len(note1["proposal_result"]["proposals"])
        prep1 = client.get(f"/api/v1/relatives/{dadi['id']}/prep-card", headers=_auth_hdr(t1)).json()
        checks["sharma_prep_starters"] = len(prep1["conversation_starters"])

        # Add an upcoming important date
        next_week = (datetime.now(timezone.utc) + timedelta(days=7)).date().isoformat()
        client.post(f"/api/v1/relatives/{dadi['id']}/dates", headers=_auth_hdr(t1), json={
            "title": "Dadi ji Tea Gathering (QA)",
            "date_value": next_week,
            "is_recurring_yearly": False,
        })

        account_records.append({
            **acc1,
            "user_id": u1_id,
            "relatives_count": len(rels1),
            "target_relative_id": dadi["id"],
            "target_relative_name": dadi["full_name"],
            "active_elder_links": [
                {
                    "id": lnk_hi["link"]["id"],
                    "language": "hi-IN",
                    "token": lnk_hi["share_token"],
                    "url": lnk_hi["share_url"],
                }
            ],
            "revoked_elder_links": [
                {
                    "id": lnk_en_rev["link"]["id"],
                    "language": "en-IN",
                    "token": lnk_en_rev["share_token"],
                    "url": lnk_en_rev["share_url"],
                }
            ],
        })

        # ── Account 2: Deshmukh Parivar (Marathi household) ────────────────
        acc2 = DUMMY_ACCOUNTS[1]
        r2 = client.post("/api/v1/auth/register", json={
            "email": acc2["email"],
            "password": acc2["password"],
            "display_name": acc2["display_name"],
            "family_name": acc2["family_name"],
            "preferred_language": acc2["preferred_language"],
        })
        assert r2.status_code == 201, r2.text
        t2 = r2.json()["access_token"]
        u2_id = r2.json()["user_id"]
        tokens["deshmukh"] = t2
        client.patch("/api/v1/auth/onboarding", headers=_auth_hdr(t2), json={"onboarding_completed": True})

        rels2_init = client.get("/api/v1/relatives", headers=_auth_hdr(t2)).json()
        me_desh = next(r for r in rels2_init if r["is_self"])
        aai = client.post("/api/v1/relatives", headers=_auth_hdr(t2), json={
            "full_name": "Sunita Deshmukh", "nickname": "Aai", "gender": "female",
            "preferred_language": "mr-IN", "city": "Pune",
        }).json()
        baba = client.post("/api/v1/relatives", headers=_auth_hdr(t2), json={
            "full_name": "Prakash Deshmukh", "nickname": "Baba", "gender": "male",
            "preferred_language": "mr-IN", "city": "Pune",
        }).json()
        aaji = client.post("/api/v1/relatives", headers=_auth_hdr(t2), json={
            "full_name": "Indira Deshmukh", "nickname": "Aaji", "gender": "female",
            "preferred_language": "mr-IN", "city": "Satara",
        }).json()
        # Connect edges
        client.post("/api/v1/relationships", headers=_auth_hdr(t2), json={
            "from_relative_id": aai["id"], "to_relative_id": me_desh["id"], "relation_type": "parent",
        })
        client.post("/api/v1/relationships", headers=_auth_hdr(t2), json={
            "from_relative_id": baba["id"], "to_relative_id": me_desh["id"], "relation_type": "parent",
        })
        client.post("/api/v1/relationships", headers=_auth_hdr(t2), json={
            "from_relative_id": aai["id"], "to_relative_id": baba["id"], "relation_type": "spouse",
        })
        client.post("/api/v1/relationships", headers=_auth_hdr(t2), json={
            "from_relative_id": aaji["id"], "to_relative_id": baba["id"], "relation_type": "parent",
        })
        # Verify cycle rejection
        r_cyc = client.post("/api/v1/relationships", headers=_auth_hdr(t2), json={
            "from_relative_id": me_desh["id"], "to_relative_id": aaji["id"], "relation_type": "parent",
        })
        checks["cycle_prevention_status"] = r_cyc.status_code

        # Check deterministic kinship derivation for Aaji
        aaji_ref = client.get(f"/api/v1/relatives/{aaji['id']}", headers=_auth_hdr(t2)).json()
        checks["deshmukh_aaji_kinship"] = aaji_ref.get("derived_kinship")

        # Marathi reminder + note + pending memory + elder link
        due_soon = (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat()
        client.post("/api/v1/reminders", headers=_auth_hdr(t2), json={
            "relative_id": aaji["id"],
            "title": "आजींशी रविवारी संध्याकाळी बोला",
            "context_note": "मोगऱ्याची बाग कशी आहे ते विचारा",
            "cadence": "weekly",
            "next_due_at": due_soon,
        })
        client.post("/api/v1/notes", headers=_auth_hdr(t2), json={
            "relative_id": aaji["id"],
            "content": "आजींना दररोज सकाळी बागकाम करायला आवडते. त्यांनी आता तळलेले पदार्थ बंद केले आहेत.",
            "source": "typed",
            "language_code": "mr-IN",
        })
        lnk_mr = client.post("/api/v1/elder-links", headers=_auth_hdr(t2), json={
            "relative_id": aaji["id"],
            "display_message": "नमस्कार आजी! तुमची खूप आठवण येत आहे. या रविवारी व्हिडिओ कॉल करूया का?",
            "language_code": "mr-IN",
            "expires_in_hours": 168,
        }).json()
        client.post(
            f"/api/v1/elder-links/public/{lnk_mr['share_token']}/reply",
            json={"response_type": "message", "message": "हो नक्की, संध्याकाळी फोन कर!"},
        )

        rels2 = client.get("/api/v1/relatives", headers=_auth_hdr(t2)).json()
        account_records.append({
            **acc2,
            "user_id": u2_id,
            "relatives_count": len(rels2),
            "target_relative_id": aaji["id"],
            "target_relative_name": aaji["full_name"],
            "active_elder_links": [
                {
                    "id": lnk_mr["link"]["id"],
                    "language": "mr-IN",
                    "token": lnk_mr["share_token"],
                    "url": lnk_mr["share_url"],
                }
            ],
            "revoked_elder_links": [],
        })

        # ── Account 3: Nair Courtyard (Privacy / Secret Filtering / Isolation) ──
        acc3 = DUMMY_ACCOUNTS[2]
        r3 = client.post("/api/v1/auth/register", json={
            "email": acc3["email"],
            "password": acc3["password"],
            "display_name": acc3["display_name"],
            "family_name": acc3["family_name"],
            "preferred_language": acc3["preferred_language"],
        })
        assert r3.status_code == 201, r3.text
        t3 = r3.json()["access_token"]
        u3_id = r3.json()["user_id"]
        tokens["nair"] = t3
        client.patch("/api/v1/auth/onboarding", headers=_auth_hdr(t3), json={"onboarding_completed": True})

        amma = client.post("/api/v1/relatives", headers=_auth_hdr(t3), json={
            "full_name": "Lakshmi Nair", "nickname": "Amma", "gender": "female",
            "preferred_language": "en-IN", "city": "Kochi",
        }).json()
        note3 = client.post("/api/v1/notes", headers=_auth_hdr(t3), json={
            "relative_id": amma["id"],
            "content": "Loves cardamom filter coffee every morning. Her OTP is 492817. Postal pin code is 411001.",
            "source": "typed",
            "language_code": "en-IN",
        }).json()
        prop_texts = [p["content"] for p in note3["proposal_result"]["proposals"]]
        checks["secret_filter_otp_blocked"] = not any("492817" in t for t in prop_texts)
        checks["secret_filter_postal_pin_preserved"] = any("411001" in t for t in prop_texts)

        # Cross-family isolation checks (Nair attempting to access Sharma & Deshmukh)
        checks["isolation_nair_get_sharma_rel"] = client.get(
            f"/api/v1/relatives/{dadi['id']}", headers=_auth_hdr(t3)
        ).status_code
        checks["isolation_nair_del_deshmukh_rel"] = client.delete(
            f"/api/v1/relatives/{aaji['id']}", headers=_auth_hdr(t3)
        ).status_code

        # Export check (zero secrets / hashes / other families)
        exp3 = client.get("/api/v1/auth/export", headers=_auth_hdr(t3))
        exp_text = json.dumps(exp3.json())
        checks["export_status"] = exp3.status_code
        checks["export_isolated"] = "Kamla" not in exp_text and "Sunita" not in exp_text
        checks["export_no_hashes"] = "token_hash" not in exp_text and "password_hash" not in exp_text

        rels3 = client.get("/api/v1/relatives", headers=_auth_hdr(t3)).json()
        account_records.append({
            **acc3,
            "user_id": u3_id,
            "relatives_count": len(rels3),
            "target_relative_id": amma["id"],
            "target_relative_name": amma["full_name"],
            "active_elder_links": [],
            "revoked_elder_links": [],
        })

        # Voice magic-byte rejection check
        r_bad_audio = client.post(
            "/api/v1/voice/transcribe",
            headers=_auth_hdr(t1),
            files={"file": ("fake.mp3", b"\xff\xe0NOT_MP3_" * 10, "audio/mpeg")},
            data={"consent_given": "true"},
        )
        checks["voice_fake_mp3_status"] = r_bad_audio.status_code

    record["accounts"] = account_records
    record["functional_checks"] = checks

    RECORD_JSON.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        "# Aangan — Local QA Dummy Accounts & Seeded Data Record",
        "",
        f"**Generated:** `{record['generated_at']}`",
        f"**Database:** `{DB_PATH}` *(gitignored — local QA only)*",
        "**Auth Mode:** `local` (SQLite, offline AI fallback)",
        "",
        "> **Do NOT commit this file.** It lives under gitignored `backend/data/`.",
        "",
        "## Seeded Dummy Accounts",
        "",
        "| Family | Email | Local QA Password | Lang | Relatives | Persona |",
        "| :--- | :--- | :--- | :---: | :---: | :--- |",
    ]
    for a in account_records:
        md_lines.append(
            f"| {a['family_name']} | `{a['email']}` | `{a['password']}` | `{a['preferred_language']}` | {a['relatives_count']} | {a['persona']} |"
        )
    md_lines += [
        "",
        "## Seeded Elder Links (Open directly in browser / Android emulator)",
        "",
    ]
    for a in account_records:
        for lnk in a["active_elder_links"]:
            md_lines.append(f"- **ACTIVE ({lnk['language']}, {a['family_name']}):** `{lnk['url']}`")
        for lnk in a["revoked_elder_links"]:
            md_lines.append(f"- **REVOKED ({lnk['language']}, {a['family_name']}):** `{lnk['url']}` *(expects `410`)*")
    md_lines += [
        "",
        "## Functional Check Results",
        "",
        "```json",
        json.dumps(checks, indent=2, ensure_ascii=False),
        "```",
    ]
    RECORD_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(json.dumps({"db": str(DB_PATH), "record_json": str(RECORD_JSON), "checks": checks}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
