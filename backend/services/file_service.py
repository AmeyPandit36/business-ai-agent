"""
Autonomous Business Intelligence Agent — File Upload Service
==============================================================

Handles file upload validation, storage, and metadata extraction.

This service is the single entry point for all file ingestion operations.
It enforces extension whitelisting, size limits, safe filesystem storage,
and optionally uploads files to Supabase Storage for cloud persistence.

Usage:
    from backend.services.file_service import FileService

    service = FileService()
    metadata = service.upload(uploaded_file_bytes, "sales_q1.csv")
"""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO

from backend.config.settings import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".csv", ".xlsx", ".xls"})
MAX_FILE_SIZE_BYTES: int = 100 * 1024 * 1024  # 100 MB


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------
class FileValidationError(Exception):
    """Raised when an uploaded file fails validation checks."""


class FileExtensionError(FileValidationError):
    """Raised when the file extension is not in the allowed set."""


class FileSizeError(FileValidationError):
    """Raised when the file exceeds the maximum allowed size."""


class FileSaveError(Exception):
    """Raised when the file cannot be written to disk."""


# ---------------------------------------------------------------------------
# Data Transfer Object — File Metadata
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FileMetadata:
    """Immutable metadata returned after a successful file upload.

    Attributes:
        filename:          Original name of the uploaded file.
        saved_filename:    Name used on disk (may include timestamp prefix).
        extension:         Normalised file extension (e.g. ".csv").
        size_bytes:        File size in bytes.
        size_display:      Human-readable file size (e.g. "2.4 MB").
        upload_timestamp:  UTC datetime when the file was saved.
        file_path:         Absolute path to the saved file on disk.
        storage_url:       Supabase Storage path (None if upload was skipped).
    """

    filename: str
    saved_filename: str
    extension: str
    size_bytes: int
    size_display: str
    upload_timestamp: datetime
    file_path: Path
    storage_url: str | None = None


# ---------------------------------------------------------------------------
# Helper Functions (module-level, stateless)
# ---------------------------------------------------------------------------

def _format_file_size(size_bytes: int) -> str:
    """Convert a byte count into a human-readable string.

    Args:
        size_bytes: File size in bytes.

    Returns:
        Formatted string, e.g. "1.5 MB" or "340 KB".
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def validate_file(filename: str, size_bytes: int) -> None:
    """Validate a file's extension and size before saving.

    Args:
        filename:   Original filename (used for extension check).
        size_bytes: File size in bytes.

    Raises:
        FileExtensionError: If the file extension is not allowed.
        FileSizeError:      If the file exceeds MAX_FILE_SIZE_BYTES.
    """
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise FileExtensionError(
            f"Extension '{extension}' is not allowed. "
            f"Accepted: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    if size_bytes > MAX_FILE_SIZE_BYTES:
        max_display = _format_file_size(MAX_FILE_SIZE_BYTES)
        actual_display = _format_file_size(size_bytes)
        raise FileSizeError(
            f"File size ({actual_display}) exceeds the maximum "
            f"allowed size ({max_display})."
        )

    logger.debug(
        "File validated: %s (%s, %s)", filename, extension, _format_file_size(size_bytes)
    )


def save_file(
    file_data: BinaryIO | bytes,
    filename: str,
    upload_dir: Path | None = None,
) -> tuple[Path, str]:
    """Persist file data to the upload directory.

    A UTC timestamp prefix is prepended to the filename to prevent
    collisions when the same file is uploaded multiple times.

    Args:
        file_data:  File content — either a bytes object or a readable
                    binary stream (e.g. ``UploadedFile`` from Streamlit).
        filename:   Original filename (used for the saved name).
        upload_dir: Target directory.  Defaults to ``settings.UPLOAD_DIR``.

    Returns:
        A tuple of (absolute_path, saved_filename).

    Raises:
        FileSaveError: If the file cannot be written to disk.
    """
    target_dir = upload_dir or settings.UPLOAD_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    # Timestamp prefix avoids name collisions
    timestamp_prefix = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_name = f"{timestamp_prefix}_{filename}"
    dest_path = target_dir / safe_name

    try:
        if isinstance(file_data, bytes):
            dest_path.write_bytes(file_data)
        else:
            # Stream-based write (handles Streamlit UploadedFile objects)
            with open(dest_path, "wb") as f:
                shutil.copyfileobj(file_data, f)

        logger.info("File saved: %s → %s", filename, dest_path)
        return dest_path, safe_name

    except OSError as exc:
        logger.exception("Failed to save file: %s", filename)
        raise FileSaveError(
            f"Could not save file '{filename}' to disk: {exc}"
        ) from exc


def _upload_to_supabase_storage(
    file_path: Path,
    storage_path: str,
    bucket: str = "uploads",
) -> str | None:
    """Upload a file to Supabase Storage (best-effort).

    Args:
        file_path:    Local path to the file to upload.
        storage_path: Path within the bucket (e.g. "20240713_120000_sales.csv").
        bucket:       Supabase Storage bucket name.

    Returns:
        The storage path on success, or None on failure.
    """
    try:
        from backend.database.connection import get_supabase_client

        client = get_supabase_client()
        if client is None:
            logger.debug("Supabase client not available — skipping storage upload.")
            return None

        file_bytes = file_path.read_bytes()

        # Determine content type
        ext = file_path.suffix.lower()
        content_type_map = {
            ".csv": "text/csv",
            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ".xls": "application/vnd.ms-excel",
        }
        content_type = content_type_map.get(ext, "application/octet-stream")

        client.storage.from_(bucket).upload(
            path=storage_path,
            file=file_bytes,
            file_options={"content-type": content_type},
        )

        logger.info("Uploaded to Supabase Storage: %s/%s", bucket, storage_path)
        return storage_path

    except Exception:
        logger.warning(
            "Failed to upload to Supabase Storage (non-fatal). "
            "Local file is still available at %s",
            file_path,
            exc_info=True,
        )
        return None


def get_file_metadata(
    filename: str,
    saved_filename: str,
    size_bytes: int,
    file_path: Path,
    storage_url: str | None = None,
) -> FileMetadata:
    """Build a FileMetadata object from upload details.

    Args:
        filename:       Original uploaded filename.
        saved_filename: Timestamped name used on disk.
        size_bytes:     File size in bytes.
        file_path:      Absolute path where the file was saved.
        storage_url:    Supabase Storage path (optional).

    Returns:
        A populated FileMetadata dataclass instance.
    """
    return FileMetadata(
        filename=filename,
        saved_filename=saved_filename,
        extension=Path(filename).suffix.lower(),
        size_bytes=size_bytes,
        size_display=_format_file_size(size_bytes),
        upload_timestamp=datetime.now(timezone.utc),
        file_path=file_path,
        storage_url=storage_url,
    )


# ---------------------------------------------------------------------------
# FileService — primary entry point
# ---------------------------------------------------------------------------
class FileService:
    """Orchestrates file upload: validate → save → return metadata.

    This class follows the Service Layer pattern.  It composes the
    module-level helper functions into a single cohesive workflow.

    Attributes:
        upload_dir: Directory where uploaded files are stored.

    Example:
        service = FileService()
        meta = service.upload(raw_bytes, "report.xlsx", len(raw_bytes))
    """

    def __init__(self, upload_dir: Path | None = None) -> None:
        """Initialise the service with an optional custom upload directory.

        Args:
            upload_dir: Override the default upload location from settings.
        """
        self._upload_dir: Path = upload_dir or settings.UPLOAD_DIR
        self._upload_dir.mkdir(parents=True, exist_ok=True)
        logger.info("FileService initialised  ·  upload_dir=%s", self._upload_dir)

    # --- Public API ----------------------------------------------------------

    def upload(
        self,
        file_data: BinaryIO | bytes,
        filename: str,
        size_bytes: int,
    ) -> FileMetadata:
        """Validate, save, and return metadata for an uploaded file.

        This is the **main entry point** — call this from the Streamlit
        frontend or any API endpoint.

        Args:
            file_data:  Raw file content (bytes or binary stream).
            filename:   Original filename from the user.
            size_bytes: Size of the file in bytes.

        Returns:
            FileMetadata with all upload details.

        Raises:
            FileExtensionError: If the extension is not whitelisted.
            FileSizeError:      If the file is too large.
            FileSaveError:      If disk write fails.
        """
        # 1. Validate
        validate_file(filename, size_bytes)

        # 2. Persist to disk
        file_path, saved_filename = save_file(
            file_data, filename, upload_dir=self._upload_dir
        )

        # 3. Upload to Supabase Storage (best-effort)
        storage_url = _upload_to_supabase_storage(file_path, saved_filename)

        # 4. Build metadata
        metadata = get_file_metadata(
            filename=filename,
            saved_filename=saved_filename,
            size_bytes=size_bytes,
            file_path=file_path,
            storage_url=storage_url,
        )

        logger.info(
            "Upload complete: %s  ·  %s  ·  %s",
            metadata.filename,
            metadata.size_display,
            metadata.extension,
        )
        return metadata

    def list_uploads(self) -> list[Path]:
        """Return all files currently in the upload directory.

        Returns:
            Sorted list of Path objects for each uploaded file.
        """
        if not self._upload_dir.exists():
            return []
        return sorted(
            p for p in self._upload_dir.iterdir()
            if p.is_file() and p.name != ".gitkeep"
        )

    @property
    def upload_dir(self) -> Path:
        """Return the configured upload directory path."""
        return self._upload_dir

