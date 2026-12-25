"""Checks SQLite cannot make: CHECK limits, RLS, composite keys and parallel first requests.

Set TEST_POSTGRES_URL to a DISPOSABLE database. Its `public` and `auth` schemas are reset.
"""

from __future__ import annotations

import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

URL = os.environ.get("TEST_POSTGRES_URL", "")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_POSTGRES_URL is not set")
MIGRATIONS = Path(__file__).resolve().parents[2] / "supabase" / "migrations"
API = "/api/v1"


@pytest.fixture(scope="module")
def engine():
    from app.database import _build_engine

    if "supabase." in URL:
        pytest.fail("Refusing to reset a hosted Supabase database.")
    eng = _build_engine(URL)
    raw = eng.raw_connection()
    cur = raw.cursor()
    cur.execute(
        """
        drop schema if exists public cascade; create schema public;
        drop schema if exists auth cascade; create schema auth;
        create table auth.users (id uuid primary key);
        do $$ begin create role anon; exception when duplicate_object then null; end $$;
        do $$ begin create role authenticated; exception when duplicate_object then null; end $$;
        create function auth.uid() returns uuid language sql stable as
          $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
        grant usage on schema public, auth to anon, authenticated;
        """
    )
    for path in sorted(MIGRATIONS.glob("*.sql")):
        # gen_random_uuid() is built in since Postgres 13.
        cur.execute(path.read_text(encoding="utf-8").replace('create extension if not exists "pgcrypto";', ""))
    cur.execute("grant all on all tables in schema public to authenticated")
    raw.commit()
    raw.close()
    yield eng
    eng.dispose()


@pytest.fixture
def api(engine):
    from app.auth import AuthenticatedUser, get_current_user
    from app.config import get_settings
    from app.database import get_db
    from app.main import create_app

    app = create_app()
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def db():
        with Session() as session:
            yield session

    app.dependency_overrides[get_db] = db
    app.dependency_overrides[get_settings] = lambda: get_settings().model_copy(update={"auth_mode": "supabase"})
    client = TestClient(app, raise_server_exceptions=False)

    def login(profile: dict[str, str] | None = None) -> str:
        uid = str(uuid.uuid4())
        with engine.begin() as conn:
            conn.execute(text("insert into auth.users values (:u)"), {"u": uid})
        switch(uid, profile)
        return uid

    def switch(uid: str, profile: dict[str, str] | None = None) -> None:
        app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
            user_id=uid, email="abhi.k@example.com", profile=profile or {}
        )

    client.login, client.switch = login, switch  # type: ignore[attr-defined]
    return client


def _relative(api) -> str:
    api.get(f"{API}/auth/me")
    return api.post(f"{API}/relatives", json={"full_name": "Kamla Sharma"}).json()["id"]


@pytest.mark.parametrize("length", [1, 380, 600])
def test_elder_reply_of_any_allowed_length_is_saved(api, length):
    api.login()
    rid = _relative(api)
    token = api.post(f"{API}/elder-links", json={"relative_id": rid, "display_message": "Namaste"}).json()["share_token"]
    reply = api.post(
        f"{API}/elder-links/public/{token}/reply", json={"response_type": "message", "message": "a" * length}
    )
    assert reply.status_code == 201
    assert len(api.get(f"{API}/elder-links").json()[0]["responses"][0]["message"]) == length


def test_parallel_first_requests_create_one_family(api, engine):
    uid = api.login({"display_name": "Abhi", "family_name": "Aware Aangan", "preferred_language": "mr-IN"})
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda _: api.get(f"{API}/auth/me"), range(6)))
    assert [r.status_code for r in results] == [200] * 6
    space = results[0].json()["family_space"]
    assert (space["display_name"], space["family_name"], space["preferred_language"]) == ("Abhi", "Aware Aangan", "mr-IN")
    with engine.connect() as conn:
        count = conn.execute(text("select count(*) from relatives where owner_id = :u and is_self"), {"u": uid})
        assert count.scalar() == 1


def test_bad_input_is_a_client_error(api):
    api.login()
    rid = _relative(api)
    due = {"relative_id": rid, "title": "Call", "next_due_at": "2027-01-01T10:00:00Z"}
    rem = api.post(f"{API}/reminders", json=due).json()["id"]
    assert api.get(f"{API}/relatives/not-a-uuid").status_code == 400
    assert api.post(f"{API}/notes", json={"relative_id": rid, "content": "   "}).status_code == 422
    assert api.post(f"{API}/notes", json={"relative_id": rid, "content": "a\x00b"}).status_code == 201
    assert api.patch(f"{API}/reminders/{rem}", json={"next_due_at": None, "title": None}).status_code == 200
    assert api.patch(f"{API}/relatives/{rid}", json={"full_name": None}).status_code == 200


def test_rows_cannot_reference_another_family(api, engine):
    api.login()
    rid = _relative(api)
    other = api.login()
    assert api.get(f"{API}/relatives/{rid}").status_code == 404
    with engine.connect() as conn:
        conn.execute(text("set local role authenticated"))
        conn.execute(text("select set_config('request.jwt.claim.sub', :u, true)"), {"u": other})
        assert conn.execute(text("select count(*) from relatives where id = :r"), {"r": rid}).scalar() == 0
        with pytest.raises(IntegrityError):
            conn.execute(
                text("insert into memories (owner_id, relative_id, content) values (:u, :r, 'x')"),
                {"u": other, "r": rid},
            )


def test_delete_account_removes_the_login_too(api, engine):
    uid = api.login()
    assert api.post(f"{API}/demo/seed").status_code == 201
    deleted = api.delete(f"{API}/auth/me")
    assert deleted.status_code == 200 and "Your account" in deleted.json()["message"]
    with engine.connect() as conn:
        assert conn.execute(text("select count(*) from auth.users where id = :u"), {"u": uid}).scalar() == 0
        assert conn.execute(text("select count(*) from relatives where owner_id = :u"), {"u": uid}).scalar() == 0
    # A still-valid token for the deleted login is refused, not a server error.
    assert api.get(f"{API}/auth/me").status_code == 401
