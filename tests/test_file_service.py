"""
test_file_service — Unit tests for the FileService module.
============================================================

Tests cover:
    - File extension validation (accept/reject)
    - File size validation (within limit / exceeds limit)
    - File saving to disk (bytes and stream modes)
    - Metadata construction
    - FileService.upload() end-to-end flow
    - FileService.list_uploads()

Run with:
    pytest tests/test_file_service.py -v
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import io
import pytest

from backend.services.file_service import (
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE_BYTES,
    FileExtensionError,
    FileMetadata,
    FileSaveError,
    FileService,
    FileSizeError,
    FileValidationError,
    get_file_metadata,
    save_file,
    validate_file,
    _format_file_size,
)


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def tmp_upload_dir(tmp_path: Path) -> Path:
    """Provide a temporary upload directory for test isolation."""
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    return upload_dir


@pytest.fixture
def file_service(tmp_upload_dir: Path) -> FileService:
    """Provide a FileService instance using a temporary directory."""
    return FileService(upload_dir=tmp_upload_dir)


@pytest.fixture
def sample_csv_bytes() -> bytes:
    """Provide sample CSV content as bytes."""
    return b"id,name,amount\n1,Widget A,19.99\n2,Widget B,29.99\n"


# ─────────────────────────────────────────────────────────────────────────────
# Tests: validate_file()
# ─────────────────────────────────────────────────────────────────────────────

class TestValidateFile:
    """Tests for the validate_file() helper function."""

    @pytest.mark.parametrize("filename", [
        "data.csv",
        "report.xlsx",
        "legacy.xls",
        "SALES.CSV",      # uppercase should work (normalised to lower)
        "data.XLSX",
    ])
    def test_valid_extensions_pass(self, filename: str) -> None:
        """Files with allowed extensions should not raise."""
        validate_file(filename, size_bytes=1024)

    @pytest.mark.parametrize("filename", [
        "image.png",
        "document.pdf",
        "script.py",
        "archive.zip",
        "readme.txt",
        "noextension",
    ])
    def test_invalid_extensions_raise(self, filename: str) -> None:
        """Files with disallowed extensions should raise FileExtensionError."""
        with pytest.raises(FileExtensionError):
            validate_file(filename, size_bytes=1024)

    def test_size_within_limit(self) -> None:
        """A file at exactly the size limit should pass."""
        validate_file("data.csv", size_bytes=MAX_FILE_SIZE_BYTES)

    def test_size_exceeds_limit(self) -> None:
        """A file one byte over the limit should raise FileSizeError."""
        with pytest.raises(FileSizeError):
            validate_file("data.csv", size_bytes=MAX_FILE_SIZE_BYTES + 1)

    def test_zero_size_passes(self) -> None:
        """An empty file (0 bytes) should pass validation."""
        validate_file("empty.csv", size_bytes=0)


# ─────────────────────────────────────────────────────────────────────────────
# Tests: save_file()
# ─────────────────────────────────────────────────────────────────────────────

class TestSaveFile:
    """Tests for the save_file() helper function."""

    def test_save_bytes(self, tmp_upload_dir: Path, sample_csv_bytes: bytes) -> None:
        """Saving raw bytes should create a file on disk."""
        file_path, saved_name = save_file(
            sample_csv_bytes, "test.csv", upload_dir=tmp_upload_dir
        )
        assert file_path.exists()
        assert file_path.read_bytes() == sample_csv_bytes
        assert saved_name.endswith("_test.csv")

    def test_save_stream(self, tmp_upload_dir: Path, sample_csv_bytes: bytes) -> None:
        """Saving a binary stream should create a file on disk."""
        stream = io.BytesIO(sample_csv_bytes)
        file_path, saved_name = save_file(
            stream, "stream.csv", upload_dir=tmp_upload_dir
        )
        assert file_path.exists()
        assert file_path.read_bytes() == sample_csv_bytes

    def test_saved_filename_has_timestamp_prefix(
        self, tmp_upload_dir: Path, sample_csv_bytes: bytes
    ) -> None:
        """Saved filename should have a YYYYMMDD_HHMMSS prefix."""
        _, saved_name = save_file(
            sample_csv_bytes, "report.xlsx", upload_dir=tmp_upload_dir
        )
        # Format: 20260706_153000_report.xlsx
        parts = saved_name.split("_", maxsplit=2)
        assert len(parts) == 3
        assert parts[0].isdigit() and len(parts[0]) == 8  # date part

    def test_creates_directory_if_missing(self, tmp_path: Path) -> None:
        """save_file should create the upload directory if it doesn't exist."""
        new_dir = tmp_path / "nonexistent" / "subdir"
        file_path, _ = save_file(b"data", "test.csv", upload_dir=new_dir)
        assert new_dir.exists()
        assert file_path.exists()


# ─────────────────────────────────────────────────────────────────────────────
# Tests: get_file_metadata()
# ─────────────────────────────────────────────────────────────────────────────

class TestGetFileMetadata:
    """Tests for the get_file_metadata() helper function."""

    def test_returns_correct_type(self, tmp_path: Path) -> None:
        """get_file_metadata should return a FileMetadata instance."""
        meta = get_file_metadata(
            filename="data.csv",
            saved_filename="20260706_120000_data.csv",
            size_bytes=2048,
            file_path=tmp_path / "data.csv",
        )
        assert isinstance(meta, FileMetadata)

    def test_metadata_fields(self, tmp_path: Path) -> None:
        """All metadata fields should be populated correctly."""
        meta = get_file_metadata(
            filename="sales.xlsx",
            saved_filename="20260706_120000_sales.xlsx",
            size_bytes=5_000_000,
            file_path=tmp_path / "sales.xlsx",
        )
        assert meta.filename == "sales.xlsx"
        assert meta.extension == ".xlsx"
        assert meta.size_bytes == 5_000_000
        assert "MB" in meta.size_display
        assert meta.upload_timestamp is not None

    def test_metadata_is_immutable(self, tmp_path: Path) -> None:
        """FileMetadata should be frozen (immutable)."""
        meta = get_file_metadata(
            filename="data.csv",
            saved_filename="ts_data.csv",
            size_bytes=100,
            file_path=tmp_path / "data.csv",
        )
        with pytest.raises(AttributeError):
            meta.filename = "changed.csv"  # type: ignore[misc]


# ─────────────────────────────────────────────────────────────────────────────
# Tests: _format_file_size()
# ─────────────────────────────────────────────────────────────────────────────

class TestFormatFileSize:
    """Tests for the _format_file_size() internal helper."""

    def test_bytes(self) -> None:
        assert _format_file_size(500) == "500 B"

    def test_kilobytes(self) -> None:
        result = _format_file_size(2048)
        assert "KB" in result

    def test_megabytes(self) -> None:
        result = _format_file_size(5 * 1024 * 1024)
        assert "MB" in result

    def test_zero(self) -> None:
        assert _format_file_size(0) == "0 B"


# ─────────────────────────────────────────────────────────────────────────────
# Tests: FileService.upload() (integration)
# ─────────────────────────────────────────────────────────────────────────────

class TestFileServiceUpload:
    """Integration tests for the FileService.upload() method."""

    def test_upload_csv_success(
        self, file_service: FileService, sample_csv_bytes: bytes
    ) -> None:
        """A valid CSV upload should return metadata and persist the file."""
        meta = file_service.upload(
            file_data=sample_csv_bytes,
            filename="sales.csv",
            size_bytes=len(sample_csv_bytes),
        )
        assert meta.filename == "sales.csv"
        assert meta.extension == ".csv"
        assert meta.file_path.exists()
        assert meta.size_bytes == len(sample_csv_bytes)

    def test_upload_xlsx_success(self, file_service: FileService) -> None:
        """An xlsx upload (even with dummy bytes) should pass validation."""
        dummy = b"\x00" * 100
        meta = file_service.upload(
            file_data=dummy,
            filename="report.xlsx",
            size_bytes=len(dummy),
        )
        assert meta.extension == ".xlsx"

    def test_upload_rejects_bad_extension(self, file_service: FileService) -> None:
        """FileService should reject files with invalid extensions."""
        with pytest.raises(FileExtensionError):
            file_service.upload(
                file_data=b"data",
                filename="image.png",
                size_bytes=4,
            )

    def test_upload_rejects_oversized(self, file_service: FileService) -> None:
        """FileService should reject files that exceed the size limit."""
        with pytest.raises(FileSizeError):
            file_service.upload(
                file_data=b"x",
                filename="huge.csv",
                size_bytes=MAX_FILE_SIZE_BYTES + 1,
            )


# ─────────────────────────────────────────────────────────────────────────────
# Tests: FileService.list_uploads()
# ─────────────────────────────────────────────────────────────────────────────

class TestFileServiceListUploads:
    """Tests for the FileService.list_uploads() method."""

    def test_empty_directory(self, file_service: FileService) -> None:
        """list_uploads should return an empty list for an empty directory."""
        assert file_service.list_uploads() == []

    def test_lists_uploaded_files(
        self, file_service: FileService, sample_csv_bytes: bytes
    ) -> None:
        """list_uploads should include files that were uploaded."""
        file_service.upload(sample_csv_bytes, "a.csv", len(sample_csv_bytes))
        file_service.upload(sample_csv_bytes, "b.csv", len(sample_csv_bytes))

        uploads = file_service.list_uploads()
        assert len(uploads) == 2

    def test_excludes_gitkeep(self, file_service: FileService) -> None:
        """list_uploads should not include .gitkeep files."""
        (file_service.upload_dir / ".gitkeep").touch()
        assert file_service.list_uploads() == []
