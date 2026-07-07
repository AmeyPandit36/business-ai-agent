"""
backend.config — Application Configuration
=============================================

Modules:
    settings — Centralised Settings dataclass loaded from .env.
"""

from backend.config.settings import settings

__all__ = ["settings"]
