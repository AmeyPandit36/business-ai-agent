"""
Autonomous Business Intelligence Agent — Logging Configuration
================================================================

Provides a single ``setup_logging`` function that configures the Python
logging subsystem for the entire application.  Call once at startup.

Usage:
    from backend.utils.logging_config import setup_logging
    setup_logging()
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from backend.config.settings import settings


import contextvars

# Context variable to hold the correlation ID for the request lifetime
correlation_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("correlation_id", default="-")


class CorrelationIdFilter(logging.Filter):
    """Logging filter to inject correlation_id context into log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = correlation_id_var.get()
        return True


# ---------------------------------------------------------------------------
# Formatters
# ---------------------------------------------------------------------------
_LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)-30s | [req:%(correlation_id)s] | %(message)s"
)
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging() -> None:
    """
    Configure root logger with console (and optionally file) handlers.

    Log level is read from ``settings.LOG_LEVEL``.
    """
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    # --- Console handler -----------------------------------------------------
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(
        logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)
    )
    console_handler.addFilter(CorrelationIdFilter())

    # --- File handler (development only) -------------------------------------
    handlers: list[logging.Handler] = [console_handler]

    if settings.is_development:
        log_dir = settings.PROJECT_ROOT / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(
            filename=log_dir / "app.log",
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)
        )
        file_handler.addFilter(CorrelationIdFilter())
        handlers.append(file_handler)

    # --- Root logger ---------------------------------------------------------
    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True,   # override any prior basicConfig calls
    )

    # Quiet noisy third-party loggers
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("matplotlib").setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging initialised - level=%s - env=%s",
        settings.LOG_LEVEL,
        settings.APP_ENV,
    )
