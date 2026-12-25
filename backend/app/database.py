from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine(database_url: str) -> Engine:
    # Normalize Supabase / Heroku Postgres URI schemes for SQLAlchemy + psycopg v3.
    if database_url.startswith("postgres://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgres://"):]
    elif database_url.startswith("postgresql://") and "+psycopg" not in database_url:
        database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]

    connect_args: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        if ":///" in database_url and ":memory:" not in database_url:
            raw_path = database_url.split(":///", 1)[1]
            db_path = Path(raw_path)
            if db_path.parent and str(db_path.parent) not in ("", "."):
                try:
                    db_path.parent.mkdir(parents=True, exist_ok=True)
                except OSError:
                    # Read-only serverless filesystem fallback until DATABASE_URL (Postgres) is configured.
                    database_url = "sqlite:////tmp/aangan.db"
        connect_args["check_same_thread"] = False
    elif database_url.startswith("postgresql+psycopg://"):
        # Safe for Supabase Transaction Pooler (:6543) and serverless environments.
        connect_args["prepare_threshold"] = None
        if "supabase." in database_url and "sslmode=" not in database_url:
            connect_args["sslmode"] = "require"

    engine_kwargs: dict[str, object] = {
        "connect_args": connect_args,
        "pool_pre_ping": True,
        "future": True,
    }
    if database_url.startswith("postgresql+psycopg://"):
        if os.environ.get("VERCEL"):
            # Serverless containers should not hold idle pooled Postgres connections.
            engine_kwargs["poolclass"] = NullPool
        else:
            engine_kwargs["pool_recycle"] = 300

    engine = create_engine(database_url, **engine_kwargs)

    if database_url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_conn, _connection_record):  # type: ignore[no-untyped-def]
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


settings = get_settings()
engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    # Ensure all ORM models are registered before create_all.
    import app.models  # noqa: F401

    # On PostgreSQL (Supabase), schema & RLS are managed via supabase/migrations/.
    # Auto-create tables only for local SQLite dev/test databases.
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
