"""
Autonomous Business Intelligence Agent — Application Settings
=============================================================

Centralised configuration loaded from environment variables via python-dotenv.
All modules should import settings from here rather than reading os.environ
directly, ensuring a single source of truth.

Usage:
    from backend.config.settings import settings
    print(settings.DATABASE_URL)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Resolve project root and load .env
# ---------------------------------------------------------------------------
# settings.py lives at  business-ai-agent/backend/config/settings.py
# Project root is two levels up.
_PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]

_dotenv_path = _PROJECT_ROOT / ".env"
# override=True ensures .env values are applied even when the OS environment
# already has the variable set (e.g. an empty GEMINI_API_KEY from a parent
# shell would otherwise silently shadow the value in the file).
load_dotenv(dotenv_path=_dotenv_path, override=True)


# ---------------------------------------------------------------------------
# Settings dataclass
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Settings:
    """Immutable application-wide settings populated from environment."""

    # --- Paths ---------------------------------------------------------------
    PROJECT_ROOT: Path = field(default_factory=lambda: _PROJECT_ROOT)
    UPLOAD_DIR: Path = field(default_factory=lambda: _PROJECT_ROOT / "backend" / "uploads")
    REPORT_DIR: Path = field(default_factory=lambda: _PROJECT_ROOT / "backend" / "reports")
    DATA_RAW_DIR: Path = field(default_factory=lambda: _PROJECT_ROOT / "data" / "raw")
    DATA_CLEANED_DIR: Path = field(default_factory=lambda: _PROJECT_ROOT / "data" / "cleaned")
    DATA_GENERATED_DIR: Path = field(default_factory=lambda: _PROJECT_ROOT / "data" / "generated")

    # --- Database ------------------------------------------------------------
    DATABASE_URL: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "").replace("DATABASE_URL=", "").strip()
    )

    # --- Supabase ─────────────────────────────────────────────────────────────
    SUPABASE_URL: str = field(
        default_factory=lambda: os.getenv("SUPABASE_URL", "")
    )
    SUPABASE_ANON_KEY: str = field(
        default_factory=lambda: os.getenv("SUPABASE_ANON_KEY", "")
    )
    SUPABASE_SERVICE_ROLE_KEY: str = field(
        default_factory=lambda: os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    )

    # --- AI / LLM ------------------------------------------------------------
    GEMINI_API_KEY: str = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY", "")
    )

    # --- Application ---------------------------------------------------------
    APP_ENV: Literal["development", "staging", "production"] = field(
        default_factory=lambda: os.getenv("APP_ENV", "development")  # type: ignore[arg-type]
    )
    LOG_LEVEL: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO")
    )

    # --- Server (future API) -------------------------------------------------
    API_HOST: str = field(
        default_factory=lambda: os.getenv("API_HOST", "0.0.0.0")
    )
    API_PORT: int = field(
        default_factory=lambda: int(os.getenv("API_PORT", "8000"))
    )

    # --- n8n Automation ------------------------------------------------------
    # Secret header value n8n sends with every request for basic auth
    N8N_WEBHOOK_SECRET: str = field(
        default_factory=lambda: os.getenv("N8N_WEBHOOK_SECRET", "")
    )

    # --- Email (SMTP) ---------------------------------------------------------
    SMTP_HOST: str = field(
        default_factory=lambda: os.getenv("SMTP_HOST", "smtp.gmail.com")
    )
    SMTP_PORT: int = field(
        default_factory=lambda: int(os.getenv("SMTP_PORT", "587"))
    )
    SMTP_USER: str = field(
        default_factory=lambda: os.getenv("SMTP_USER", "")
    )
    SMTP_PASSWORD: str = field(
        default_factory=lambda: os.getenv("SMTP_PASSWORD", "")
    )
    SMTP_FROM_EMAIL: str = field(
        default_factory=lambda: os.getenv("SMTP_FROM_EMAIL", "")
    )
    REPORT_RECIPIENT_EMAIL: str = field(
        default_factory=lambda: os.getenv("REPORT_RECIPIENT_EMAIL", "")
    )

    # --- Derived helpers -----------------------------------------------------
    @property
    def is_development(self) -> bool:
        """Return True when running in the development environment."""
        return self.APP_ENV == "development"

    @property
    def is_production(self) -> bool:
        """Return True when running in the production environment."""
        return self.APP_ENV == "production"

    def ensure_directories(self) -> None:
        """Create all required runtime directories if they do not exist."""
        for directory in (
            self.UPLOAD_DIR,
            self.REPORT_DIR,
            self.DATA_RAW_DIR,
            self.DATA_CLEANED_DIR,
            self.DATA_GENERATED_DIR,
        ):
            directory.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
settings = Settings()
