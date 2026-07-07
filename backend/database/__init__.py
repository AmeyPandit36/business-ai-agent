"""
backend.database — Database Layer
===================================

Provides database connectivity and ORM infrastructure.

Modules:
    connection — Engine, session factory, and health check.
    (future)   — Alembic migration helpers.
"""

from backend.database.connection import check_connection, get_session

__all__ = ["get_session", "check_connection"]
