"""
backend.services — Business Service Layer
============================================

This package contains service modules that orchestrate business logic
between agents, the database, and external APIs:
    - FileService           — upload handling, validation, storage
    - DataPreviewService    — file reading, schema detection, preview
    - AnalysisService       — trigger and manage analysis pipelines (future)
    - ReportService         — PDF generation and retrieval (future)
    - GeminiService         — Gemini API wrapper (prompt → response) (future)
"""

from backend.services.data_preview_service import (
    ColumnInfo,
    DataPreviewError,
    DataPreviewService,
    PreviewSummary,
)
from backend.services.file_service import (
    FileMetadata,
    FileService,
    FileValidationError,
)

__all__ = [
    "ColumnInfo",
    "DataPreviewError",
    "DataPreviewService",
    "FileMetadata",
    "FileService",
    "FileValidationError",
    "PreviewSummary",
]

