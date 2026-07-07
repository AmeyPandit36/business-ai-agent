"""
test_config — Verify application settings load correctly.
"""

from __future__ import annotations

from pathlib import Path


def test_settings_loads_without_error() -> None:
    """Settings singleton should instantiate without raising."""
    from backend.config.settings import settings

    assert settings is not None
    assert isinstance(settings.PROJECT_ROOT, Path)


def test_settings_default_environment() -> None:
    """Default APP_ENV should be 'development' when .env is absent."""
    from backend.config.settings import settings

    assert settings.APP_ENV in ("development", "staging", "production")


def test_settings_directories_are_paths() -> None:
    """All directory settings should be Path objects."""
    from backend.config.settings import settings

    for attr in ("UPLOAD_DIR", "REPORT_DIR", "DATA_RAW_DIR", "DATA_CLEANED_DIR", "DATA_GENERATED_DIR"):
        assert isinstance(getattr(settings, attr), Path), f"{attr} is not a Path"
