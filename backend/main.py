"""
Autonomous Business Intelligence Agent — Backend Entry Point
=============================================================

This module bootstraps the backend application:
    1. Loads environment variables and settings.
    2. Initialises logging.
    3. Ensures runtime directories exist.
    4. Provides a health-check entry point.

Run directly for a quick smoke test:
    python -m backend.main
"""

from __future__ import annotations

import logging
import sys

from backend.config.settings import settings
from backend.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


def bootstrap() -> None:
    """
    Perform one-time application startup tasks.

    Call this before any other backend work — it is safe to call multiple
    times (idempotent).
    """
    # 1. Logging
    setup_logging()

    # 2. Runtime directories
    settings.ensure_directories()
    logger.info("Runtime directories verified ✓")

    # 3. Future: register agents, connect to database, etc.
    logger.info(
        "Backend bootstrapped  ·  env=%s  ·  root=%s",
        settings.APP_ENV,
        settings.PROJECT_ROOT,
    )


def health_check() -> dict[str, str]:
    """
    Return a simple health-check payload.

    This will be expanded later to include database connectivity,
    agent readiness, etc.
    """
    return {
        "status": "ok",
        "environment": settings.APP_ENV,
        "version": "0.1.0",
    }


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    bootstrap()
    status = health_check()
    logger.info("Health check: %s", status)
    sys.exit(0)
