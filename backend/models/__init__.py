"""
backend.models — SQLAlchemy ORM Models
========================================

This package will contain all database table definitions:
    - UploadedFile
    - AnalysisResult
    - Report
    - AgentRun
    - User (future)

Models will inherit from a shared declarative base defined here.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""

    pass
