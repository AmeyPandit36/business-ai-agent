"""
Autonomous Business Intelligence Agent — Database Connection
=============================================================

Provides a SQLAlchemy engine and session factory for PostgreSQL,
and a Supabase client factory for Storage API access.

Usage:
    from backend.database.connection import get_session

    with get_session() as session:
        # perform queries
        ...

    from backend.database.connection import get_supabase_client

    sb = get_supabase_client()
    sb.storage.from_("uploads").upload(...)
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from backend.config.settings import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Engine & session factory (lazy-initialised)
# ---------------------------------------------------------------------------
_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def _get_engine() -> Engine:
    """
    Create and cache the SQLAlchemy engine.

    Configured for Supabase's pgbouncer transaction-mode pooler:
      - pool_pre_ping=True   → verify connections before use
      - prepare_on_first_use  → disabled (pgbouncer doesn't support prepared statements)

    Raises:
        ValueError: If DATABASE_URL is not configured.
    """
    global _engine  # noqa: PLW0603

    if _engine is not None:
        return _engine

    if not settings.DATABASE_URL:
        raise ValueError(
            "DATABASE_URL is not set. "
            "Please configure it in your .env file."
        )

    # Build connect_args for Supabase pgbouncer compatibility
    connect_args: dict = {}
    # Detect Supabase pooler URL (contains "pooler.supabase.com")
    if "supabase" in settings.DATABASE_URL.lower():
        connect_args["options"] = "-c statement_timeout=60000"

    _engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.is_development,   # SQL logging in dev mode
        pool_pre_ping=True,             # verify connections before use
        pool_size=5,
        max_overflow=10,
        connect_args=connect_args,
        # Supabase pgbouncer in transaction mode doesn't support
        # server-side prepared statements
        pool_use_lifo=True,
    )

    logger.info("Database engine created for %s", settings.DATABASE_URL.split("@")[-1])
    return _engine


def _get_session_factory() -> sessionmaker[Session]:
    """Return (and cache) a sessionmaker bound to the engine."""
    global _SessionLocal  # noqa: PLW0603

    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=_get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _SessionLocal


# ---------------------------------------------------------------------------
# Public API — SQLAlchemy Session
# ---------------------------------------------------------------------------
@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    Context-managed database session.

    Commits on success, rolls back on exception, and always closes.

    Example:
        with get_session() as session:
            session.execute(text("SELECT 1"))
    """
    session = _get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("Session rolled back due to exception")
        raise
    finally:
        session.close()


def check_connection() -> bool:
    """
    Verify that the database is reachable.

    Returns:
        True if a simple query succeeds, False otherwise.
    """
    try:
        engine = _get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection verified ✓")
        return True
    except Exception:
        logger.exception("Database connection check failed")
        return False


# ---------------------------------------------------------------------------
# Public API — Supabase Client (for Storage, Realtime, etc.)
# ---------------------------------------------------------------------------
_supabase_client = None


def get_supabase_client():
    """
    Return a cached Supabase client using the service_role key.

    The service_role key bypasses RLS, which is required for backend
    operations like writing to runs/run_kpis and uploading to Storage.

    Returns:
        supabase.Client instance, or None if credentials are not configured.
    """
    global _supabase_client  # noqa: PLW0603

    if _supabase_client is not None:
        return _supabase_client

    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        logger.warning(
            "Supabase credentials not configured (SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY). "
            "Storage uploads and Realtime will be unavailable."
        )
        return None

    try:
        from supabase import create_client

        _supabase_client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_ROLE_KEY,
        )
        logger.info("Supabase client initialised for %s", settings.SUPABASE_URL)
        return _supabase_client
    except Exception:
        logger.exception("Failed to create Supabase client")
        return None

