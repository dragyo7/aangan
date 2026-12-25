from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Point tests at an isolated temporary SQLite database.
_tmp_dir = tempfile.mkdtemp(prefix="aangan_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir, 'test.db').as_posix()}"
os.environ["AUTH_MODE"] = "local"
os.environ["APP_ENV"] = "development"
os.environ["LOCAL_JWT_SECRET"] = "test-secret-for-pytest-only-do-not-use-in-prod"
os.environ["SARVAM_API_KEY"] = ""

from app.config import get_settings
from app.database import Base, engine
from app.main import create_app
from app.security import rate_limiter


@pytest.fixture(autouse=True)
def reset_db():
    get_settings.cache_clear()
    rate_limiter.reset()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as c:
        yield c
