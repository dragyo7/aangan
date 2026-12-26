"""Regression tests for Gate A/B roadmap evolutions:
- Rate limiting on POST /api/v1/demo/seed (5/min/user)
- Backwards-compatible pagination (limit/offset + X-Total-Count) on notes, memories,
  elder-links, and relative timeline endpoints
"""

from __future__ import annotations

API = "/api/v1"


def _register_and_auth(client, email: str) -> str:
    resp = client.post(
        f"{API}/auth/register",
        json={"email": email, "password": "StrongPass123!", "display_name": "Abhi"},
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    rel = client.post(f"{API}/relatives", json={"full_name": "Kamla Sharma"})
    assert rel.status_code == 201
    return rel.json()["id"]


def test_demo_seed_is_rate_limited(client):
    _register_and_auth(client, "seedlimit@example.com")
    statuses = [client.post(f"{API}/demo/seed").status_code for _ in range(6)]
    assert statuses[:5] == [201] * 5
    assert statuses[5] == 429


def test_list_endpoints_support_limit_offset_and_total_count(client):
    rel_id = _register_and_auth(client, "paginate@example.com")

    # Seed 3 notes (each creates at least 1 memory proposal & timeline event)
    for i in range(3):
        r = client.post(
            f"{API}/notes",
            json={"relative_id": rel_id, "content": f"She enjoyed gardening tip number {i} today."},
        )
        assert r.status_code == 201

    # Seed 3 elder links
    for i in range(3):
        r = client.post(
            f"{API}/elder-links",
            json={"relative_id": rel_id, "display_message": f"Namaste Dadi ji #{i}"},
        )
        assert r.status_code == 201

    # Notes pagination
    n_page = client.get(f"{API}/notes?relative_id={rel_id}&limit=2&offset=0")
    assert n_page.status_code == 200
    assert len(n_page.json()) == 2
    assert int(n_page.headers["X-Total-Count"]) == 3
    n_tail = client.get(f"{API}/notes?relative_id={rel_id}&limit=2&offset=2")
    assert len(n_tail.json()) == 1
    assert n_tail.json()[0]["id"] not in {x["id"] for x in n_page.json()}

    # Memories pagination
    m_all = client.get(f"{API}/memories?relative_id={rel_id}")
    total_m = int(m_all.headers["X-Total-Count"])
    assert total_m >= 3
    m_page = client.get(f"{API}/memories?relative_id={rel_id}&limit=1&offset=1")
    assert m_page.status_code == 200
    assert len(m_page.json()) == 1
    assert int(m_page.headers["X-Total-Count"]) == total_m

    # Elder links pagination
    e_page = client.get(f"{API}/elder-links?relative_id={rel_id}&limit=2&offset=0")
    assert e_page.status_code == 200
    assert len(e_page.json()) == 2
    assert int(e_page.headers["X-Total-Count"]) == 3

    # Timeline pagination
    t_all = client.get(f"{API}/relatives/{rel_id}/timeline")
    total_t = int(t_all.headers["X-Total-Count"])
    assert total_t >= 3
    t_page = client.get(f"{API}/relatives/{rel_id}/timeline?limit=2&offset=0")
    assert t_page.status_code == 200
    assert len(t_page.json()) == 2
    assert int(t_page.headers["X-Total-Count"]) == total_t

    # Bounds validation
    for url in (
        f"{API}/notes?limit=0",
        f"{API}/memories?limit=201",
        f"{API}/elder-links?offset=-1",
        f"{API}/relatives/{rel_id}/timeline?limit=500",
    ):
        assert client.get(url).status_code == 422


def test_cors_exposes_x_total_count_header(client):
    resp = client.options(
        f"{API}/notes",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    assert "x-total-count" in resp.headers.get("access-control-expose-headers", "").lower() or (
        "x-total-count"
        in client.get(f"{API}/notes", headers={"Origin": "http://localhost:5173"}).headers.get(
            "access-control-expose-headers", ""
        ).lower()
    )


def test_anonymous_users_receive_tighter_ai_and_seed_quotas(client):
    from app.auth import AuthenticatedUser, get_current_user

    reg = client.post(
        f"{API}/auth/register",
        json={"email": "anon-quota@example.com", "password": "StrongPass123!", "display_name": "Demo"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    me = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    uid = me.json()["user_id"]

    # Override authenticated user on THIS test client's app instance with is_anonymous=True
    target_app = client.app
    orig = target_app.dependency_overrides.get(get_current_user)
    target_app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=uid, email=None, is_anonymous=True
    )
    try:
        # demo/seed capped at 2/min for anonymous users (vs 5/min normal)
        seed_statuses = [client.post(f"{API}/demo/seed").status_code for _ in range(3)]
        assert seed_statuses[:2] == [201, 201]
        assert seed_statuses[2] == 429

        # voice:translate capped at 5/min for anonymous users (vs 20/min normal)
        tr_statuses = [
            client.post(
                f"{API}/voice/translate",
                json={"text": "Namaste", "source_language_code": "en-IN", "target_language_code": "hi-IN"},
            ).status_code
            for _ in range(6)
        ]
        assert tr_statuses[:5] == [200] * 5
        assert tr_statuses[5] == 429
    finally:
        if orig is None:
            target_app.dependency_overrides.pop(get_current_user, None)
        else:
            target_app.dependency_overrides[get_current_user] = orig
