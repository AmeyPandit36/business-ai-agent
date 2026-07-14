"""
backend.database — Database Layer
===================================

Provides database connectivity, ORM infrastructure, and Supabase client access.

Modules:
    connection — Engine, session factory, health check, and Supabase client.
"""

from backend.database.connection import check_connection, get_session, get_supabase_client

__all__ = ["get_session", "check_connection", "get_supabase_client"]

