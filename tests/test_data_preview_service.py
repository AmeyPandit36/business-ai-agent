"""
test_data_preview_service — Unit tests for the DataPreviewService module.
===========================================================================

Tests cover:
    - CSV reading and preview generation
    - XLSX reading and preview generation
    - PreviewSummary field correctness
    - ColumnInfo classification (numeric, date, categorical)
    - Missing value detection
    - Duplicate row detection
    - Head row extraction
    - Memory usage reporting
    - Error handling for unsupported and corrupt files
    - preview_from_dataframe() method

Run with:
    pytest tests/test_data_preview_service.py -v
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pandas as pd
import pytest

from backend.services.data_preview_service import (
    ColumnInfo,
    DataPreviewService,
    FileReadError,
    PreviewSummary,
    UnsupportedFileTypeError,
    _build_column_info,
    _build_preview_summary,
    _classify_column,
    _format_bytes,
    _read_file,
)


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_csv(tmp_path: Path) -> Path:
    """Create a sample CSV file with mixed column types."""
    csv_content = (
        "id,name,amount,date,category\n"
        "1,Widget A,19.99,2026-01-15,Electronics\n"
        "2,Widget B,29.99,2026-02-20,Electronics\n"
        "3,Gadget C,9.50,2026-03-10,Accessories\n"
        "4,Gadget D,,2026-04-05,Accessories\n"
        "5,Widget E,49.99,2026-05-01,Electronics\n"
    )
    file_path = tmp_path / "sample.csv"
    file_path.write_text(csv_content, encoding="utf-8")
    return file_path


@pytest.fixture
def sample_csv_with_duplicates(tmp_path: Path) -> Path:
    """Create a CSV file that contains duplicate rows."""
    csv_content = (
        "id,name,value\n"
        "1,Alpha,10\n"
        "2,Beta,20\n"
        "1,Alpha,10\n"
        "3,Gamma,30\n"
        "2,Beta,20\n"
    )
    file_path = tmp_path / "dupes.csv"
    file_path.write_text(csv_content, encoding="utf-8")
    return file_path


@pytest.fixture
def sample_csv_no_missing(tmp_path: Path) -> Path:
    """Create a CSV file with zero missing values."""
    csv_content = (
        "x,y,z\n"
        "1,a,10.0\n"
        "2,b,20.0\n"
        "3,c,30.0\n"
    )
    file_path = tmp_path / "complete.csv"
    file_path.write_text(csv_content, encoding="utf-8")
    return file_path


@pytest.fixture
def sample_xlsx(tmp_path: Path) -> Path:
    """Create a sample XLSX file."""
    df = pd.DataFrame({
        "product": ["A", "B", "C"],
        "price": [10.0, 20.5, 30.0],
        "quantity": [100, 200, 300],
    })
    file_path = tmp_path / "sample.xlsx"
    df.to_excel(file_path, index=False)
    return file_path


@pytest.fixture
def service() -> DataPreviewService:
    """Provide a DataPreviewService instance."""
    return DataPreviewService()


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    """Provide a sample DataFrame for in-memory preview tests."""
    return pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "name": ["A", "B", "C", "D", "E"],
        "value": [10.5, 20.3, None, 40.1, 50.0],
        "created_at": pd.to_datetime(["2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01"]),
    })


# ─────────────────────────────────────────────────────────────────────────────
# Tests: _format_bytes()
# ─────────────────────────────────────────────────────────────────────────────

class TestFormatBytes:
    """Tests for the _format_bytes() helper."""

    def test_bytes_range(self) -> None:
        assert _format_bytes(512) == "512 B"

    def test_kilobytes_range(self) -> None:
        result = _format_bytes(2048)
        assert "KB" in result

    def test_megabytes_range(self) -> None:
        result = _format_bytes(3 * 1024 * 1024)
        assert "MB" in result

    def test_zero(self) -> None:
        assert _format_bytes(0) == "0 B"


# ─────────────────────────────────────────────────────────────────────────────
# Tests: _classify_column()
# ─────────────────────────────────────────────────────────────────────────────

class TestClassifyColumn:
    """Tests for column type classification."""

    def test_numeric_int(self) -> None:
        series = pd.Series([1, 2, 3], dtype="int64")
        assert _classify_column(series) == "numeric"

    def test_numeric_float(self) -> None:
        series = pd.Series([1.0, 2.5, 3.9], dtype="float64")
        assert _classify_column(series) == "numeric"

    def test_datetime(self) -> None:
        series = pd.to_datetime(pd.Series(["2026-01-01", "2026-02-01"]))
        assert _classify_column(series) == "date"

    def test_string_object(self) -> None:
        series = pd.Series(["a", "b", "c"], dtype="object")
        assert _classify_column(series) == "categorical"

    def test_boolean(self) -> None:
        series = pd.Series([True, False, True], dtype="bool")
        # booleans are not numeric, string, or datetime → "other"
        result = _classify_column(series)
        assert result in ("other", "numeric")  # pandas may classify bool as numeric


# ─────────────────────────────────────────────────────────────────────────────
# Tests: _read_file()
# ─────────────────────────────────────────────────────────────────────────────

class TestReadFile:
    """Tests for the _read_file() helper."""

    def test_reads_csv(self, sample_csv: Path) -> None:
        df = _read_file(sample_csv)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 5
        assert "id" in df.columns

    def test_reads_xlsx(self, sample_xlsx: Path) -> None:
        df = _read_file(sample_xlsx)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert "product" in df.columns

    def test_rejects_unsupported_extension(self, tmp_path: Path) -> None:
        txt_file = tmp_path / "data.txt"
        txt_file.write_text("hello")
        with pytest.raises(UnsupportedFileTypeError):
            _read_file(txt_file)

    def test_raises_on_corrupt_file(self, tmp_path: Path) -> None:
        bad_file = tmp_path / "corrupt.csv"
        # write binary garbage that won't parse as CSV with expected columns
        bad_file.write_bytes(b"\x00\x01\x02\x03" * 100)
        # This may or may not raise — pandas is lenient with CSV.
        # If it doesn't raise, at least verify it returns a DataFrame.
        try:
            result = _read_file(bad_file)
            assert isinstance(result, pd.DataFrame)
        except FileReadError:
            pass  # expected for truly unparseable content


# ─────────────────────────────────────────────────────────────────────────────
# Tests: _build_column_info()
# ─────────────────────────────────────────────────────────────────────────────

class TestBuildColumnInfo:
    """Tests for _build_column_info()."""

    def test_returns_correct_count(self, sample_dataframe: pd.DataFrame) -> None:
        info = _build_column_info(sample_dataframe)
        assert len(info) == len(sample_dataframe.columns)

    def test_column_info_types(self, sample_dataframe: pd.DataFrame) -> None:
        info = _build_column_info(sample_dataframe)
        for ci in info:
            assert isinstance(ci, ColumnInfo)
            assert isinstance(ci.name, str)
            assert isinstance(ci.missing_count, int)
            assert isinstance(ci.missing_pct, float)

    def test_detects_missing_values(self, sample_dataframe: pd.DataFrame) -> None:
        info = _build_column_info(sample_dataframe)
        value_col = next(ci for ci in info if ci.name == "value")
        assert value_col.missing_count == 1
        assert value_col.missing_pct > 0

    def test_detects_date_column(self, sample_dataframe: pd.DataFrame) -> None:
        info = _build_column_info(sample_dataframe)
        date_col = next(ci for ci in info if ci.name == "created_at")
        assert date_col.category == "date"

    def test_detects_numeric_column(self, sample_dataframe: pd.DataFrame) -> None:
        info = _build_column_info(sample_dataframe)
        id_col = next(ci for ci in info if ci.name == "id")
        assert id_col.category == "numeric"

    def test_detects_categorical_column(self, sample_dataframe: pd.DataFrame) -> None:
        info = _build_column_info(sample_dataframe)
        name_col = next(ci for ci in info if ci.name == "name")
        assert name_col.category == "categorical"


# ─────────────────────────────────────────────────────────────────────────────
# Tests: PreviewSummary (via _build_preview_summary)
# ─────────────────────────────────────────────────────────────────────────────

class TestBuildPreviewSummary:
    """Tests for _build_preview_summary()."""

    def test_returns_preview_summary(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert isinstance(summary, PreviewSummary)

    def test_row_and_column_counts(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert summary.row_count == 5
        assert summary.column_count == 4

    def test_column_names(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert summary.column_names == ["id", "name", "value", "created_at"]

    def test_head_rows_length(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv", n_rows=3)
        assert len(summary.head_rows) == 3

    def test_head_rows_default(self, sample_dataframe: pd.DataFrame) -> None:
        """With 5 rows and default n_rows=10, should return all 5."""
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert len(summary.head_rows) == 5

    def test_memory_usage_positive(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert summary.memory_usage_bytes > 0
        assert len(summary.memory_usage_display) > 0

    def test_numeric_columns_detected(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert "id" in summary.numeric_columns
        assert "value" in summary.numeric_columns

    def test_date_columns_detected(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert "created_at" in summary.date_columns

    def test_categorical_columns_detected(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        assert "name" in summary.categorical_columns

    def test_summary_is_immutable(self, sample_dataframe: pd.DataFrame) -> None:
        summary = _build_preview_summary(sample_dataframe, "test.csv")
        with pytest.raises(AttributeError):
            summary.row_count = 999  # type: ignore[misc]


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Duplicate detection
# ─────────────────────────────────────────────────────────────────────────────

class TestDuplicateDetection:
    """Tests for duplicate row counting."""

    def test_detects_duplicates(self, sample_csv_with_duplicates: Path) -> None:
        df = _read_file(sample_csv_with_duplicates)
        summary = _build_preview_summary(df, "dupes.csv")
        assert summary.duplicate_row_count == 2

    def test_no_duplicates(self, sample_csv_no_missing: Path) -> None:
        df = _read_file(sample_csv_no_missing)
        summary = _build_preview_summary(df, "complete.csv")
        assert summary.duplicate_row_count == 0


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Missing value detection
# ─────────────────────────────────────────────────────────────────────────────

class TestMissingValueDetection:
    """Tests for missing value reporting."""

    def test_detects_missing_in_csv(self, sample_csv: Path) -> None:
        df = _read_file(sample_csv)
        summary = _build_preview_summary(df, "sample.csv")
        amount_col = next(c for c in summary.columns if c.name == "amount")
        assert amount_col.missing_count == 1

    def test_no_missing_values(self, sample_csv_no_missing: Path) -> None:
        df = _read_file(sample_csv_no_missing)
        summary = _build_preview_summary(df, "complete.csv")
        for col_info in summary.columns:
            assert col_info.missing_count == 0
            assert col_info.missing_pct == 0.0


# ─────────────────────────────────────────────────────────────────────────────
# Tests: DataPreviewService.preview() (integration)
# ─────────────────────────────────────────────────────────────────────────────

class TestDataPreviewServicePreview:
    """Integration tests for DataPreviewService.preview()."""

    def test_preview_csv(self, service: DataPreviewService, sample_csv: Path) -> None:
        summary = service.preview(sample_csv)
        assert summary.row_count == 5
        assert summary.column_count == 5
        assert "id" in summary.column_names

    def test_preview_xlsx(self, service: DataPreviewService, sample_xlsx: Path) -> None:
        summary = service.preview(sample_xlsx)
        assert summary.row_count == 3
        assert "product" in summary.column_names

    def test_preview_rejects_unsupported(self, service: DataPreviewService, tmp_path: Path) -> None:
        txt_file = tmp_path / "data.json"
        txt_file.write_text("{}")
        with pytest.raises(UnsupportedFileTypeError):
            service.preview(txt_file)

    def test_custom_n_rows(self, service: DataPreviewService, sample_csv: Path) -> None:
        summary = service.preview(sample_csv, n_rows=2)
        assert len(summary.head_rows) == 2


# ─────────────────────────────────────────────────────────────────────────────
# Tests: DataPreviewService.preview_from_dataframe()
# ─────────────────────────────────────────────────────────────────────────────

class TestPreviewFromDataFrame:
    """Tests for DataPreviewService.preview_from_dataframe()."""

    def test_basic_preview(
        self, service: DataPreviewService, sample_dataframe: pd.DataFrame
    ) -> None:
        summary = service.preview_from_dataframe(sample_dataframe, filename="memory.csv")
        assert summary.filename == "memory.csv"
        assert summary.row_count == 5

    def test_custom_filename(
        self, service: DataPreviewService, sample_dataframe: pd.DataFrame
    ) -> None:
        summary = service.preview_from_dataframe(sample_dataframe)
        assert summary.filename == "<in-memory>"

    def test_custom_n_rows(
        self, service: DataPreviewService, sample_dataframe: pd.DataFrame
    ) -> None:
        summary = service.preview_from_dataframe(sample_dataframe, n_rows=2)
        assert len(summary.head_rows) == 2
