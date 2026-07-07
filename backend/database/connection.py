"""
Autonomous Business Intelligence Agent — Database Connection
=============================================================

Provides a SQLAlchemy engine and session factory for PostgreSQL.

Usage:
    from backend.database.connection import get_session

    with get_session() as session:
        # perform queries
        ...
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

    _engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.is_development,   # SQL logging in dev mode
        pool_pre_ping=True,             # verify connections before use
        pool_size=5,
        max_overflow=10,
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
# Public API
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
