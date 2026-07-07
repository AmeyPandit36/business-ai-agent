"""
Autonomous Business Intelligence Agent — Data Preview Service
================================================================

Reads uploaded CSV / Excel files using Pandas and produces a structured
``PreviewSummary`` containing schema information, missing-value counts,
duplicate detection, column type classification, and the first N rows.

This service is **read-only** — it never modifies the source data.

Usage:
    from backend.services.data_preview_service import DataPreviewService

    service = DataPreviewService()
    summary = service.preview(Path("backend/uploads/20260706_sales.csv"))
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DEFAULT_PREVIEW_ROWS: int = 10
SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".csv", ".xlsx", ".xls"})


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------
class DataPreviewError(Exception):
    """Base exception for all data preview failures."""


class UnsupportedFileTypeError(DataPreviewError):
    """Raised when the file extension is not supported for preview."""


class FileReadError(DataPreviewError):
    """Raised when Pandas cannot parse the file."""


# ---------------------------------------------------------------------------
# Data Transfer Object — Column Info
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ColumnInfo:
    """Schema metadata for a single DataFrame column.

    Attributes:
        name:           Column name as it appears in the DataFrame.
        dtype:          Pandas dtype string (e.g. "int64", "object").
        missing_count:  Number of null / NaN values.
        missing_pct:    Percentage of missing values (0.0–100.0).
        unique_count:   Number of distinct non-null values.
        category:       High-level classification — "numeric", "date",
                        "categorical", or "other".
    """

    name: str
    dtype: str
    missing_count: int
    missing_pct: float
    unique_count: int
    category: str


# ---------------------------------------------------------------------------
# Data Transfer Object — Preview Summary
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class PreviewSummary:
    """Immutable summary of a parsed dataset.

    Attributes:
        filename:               Original filename (basename only).
        row_count:              Total number of rows.
        column_count:           Total number of columns.
        column_names:           Ordered list of column names.
        columns:                Per-column schema detail (ColumnInfo list).
        duplicate_row_count:    Number of fully duplicated rows.
        head_rows:              First N rows as a list of dicts.
        memory_usage_bytes:     Approximate DataFrame memory usage.
        memory_usage_display:   Human-readable memory string.
        date_columns:           Column names detected as date / datetime.
        numeric_columns:        Column names detected as numeric.
        categorical_columns:    Column names detected as categorical / object.
    """

    filename: str
    row_count: int
    column_count: int
    column_names: list[str]
    columns: list[ColumnInfo]
    duplicate_row_count: int
    head_rows: list[dict[str, Any]]
    memory_usage_bytes: int
    memory_usage_display: str
    date_columns: list[str]
    numeric_columns: list[str]
    categorical_columns: list[str]


# ---------------------------------------------------------------------------
# Internal helpers (stateless, module-level)
# ---------------------------------------------------------------------------

def _format_bytes(size_bytes: int) -> str:
    """Convert a byte count into a human-readable string.

    Args:
        size_bytes: Size in bytes.

    Returns:
        Formatted string, e.g. "1.5 MB" or "340 KB".
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def _classify_column(series: pd.Series) -> str:
    """Classify a single pandas Series by its data category.

    Args:
        series: A column from a DataFrame.

    Returns:
        One of "numeric", "date", "categorical", or "other".
    """
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    if pd.api.types.is_string_dtype(series) or pd.api.types.is_categorical_dtype(series):
        return "categorical"
    return "other"


def _read_file(file_path: Path) -> pd.DataFrame:
    """Read a CSV or Excel file into a DataFrame.

    For CSV files, datetime columns are inferred automatically.
    For Excel files, the first sheet is read by default.

    Args:
        file_path: Absolute path to the data file.

    Returns:
        Parsed DataFrame.

    Raises:
        UnsupportedFileTypeError: If the extension is not supported.
        FileReadError:            If Pandas fails to parse the file.
    """
    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"Extension '{extension}' is not supported for preview. "
            f"Accepted: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    try:
        if extension == ".csv":
            df = pd.read_csv(file_path, parse_dates=True, infer_datetime_format=True)
        else:
            # .xlsx and .xls — read the first sheet
            df = pd.read_excel(file_path, sheet_name=0)

        logger.info(
            "File read: %s  ·  %d rows × %d cols",
            file_path.name, len(df), len(df.columns),
        )
        return df

    except Exception as exc:
        logger.exception("Failed to read file: %s", file_path)
        raise FileReadError(
            f"Could not parse '{file_path.name}': {exc}"
        ) from exc


def _build_column_info(df: pd.DataFrame) -> list[ColumnInfo]:
    """Build ColumnInfo for every column in the DataFrame.

    Args:
        df: The parsed DataFrame.

    Returns:
        Ordered list of ColumnInfo objects.
    """
    total_rows = len(df)
    result: list[ColumnInfo] = []

    for col_name in df.columns:
        series = df[col_name]
        missing = int(series.isna().sum())
        missing_pct = round((missing / total_rows * 100) if total_rows > 0 else 0.0, 2)
        unique = int(series.nunique(dropna=True))
        category = _classify_column(series)

        result.append(ColumnInfo(
            name=str(col_name),
            dtype=str(series.dtype),
            missing_count=missing,
            missing_pct=missing_pct,
            unique_count=unique,
            category=category,
        ))

    return result


def _build_preview_summary(
    df: pd.DataFrame,
    filename: str,
    n_rows: int = DEFAULT_PREVIEW_ROWS,
) -> PreviewSummary:
    """Assemble a full PreviewSummary from a DataFrame.

    Args:
        df:       The parsed DataFrame.
        filename: Original filename (basename).
        n_rows:   Number of head rows to include.

    Returns:
        Populated PreviewSummary dataclass.
    """
    columns_info = _build_column_info(df)

    # Classify columns by category
    date_cols = [c.name for c in columns_info if c.category == "date"]
    numeric_cols = [c.name for c in columns_info if c.category == "numeric"]
    categorical_cols = [c.name for c in columns_info if c.category == "categorical"]

    # Memory usage (deep introspection for accurate object-column sizing)
    mem_bytes = int(df.memory_usage(deep=True).sum())

    # Head rows — convert to list of dicts for serialisation safety.
    # Replace NaN/NaT with None so JSON / Streamlit can handle them.
    head_df = df.head(n_rows).copy()
    head_rows: list[dict[str, Any]] = head_df.where(head_df.notna(), None).to_dict(orient="records")

    # Duplicate count
    duplicate_count = int(df.duplicated().sum())

    return PreviewSummary(
        filename=filename,
        row_count=len(df),
        column_count=len(df.columns),
        column_names=[str(c) for c in df.columns],
        columns=columns_info,
        duplicate_row_count=duplicate_count,
        head_rows=head_rows,
        memory_usage_bytes=mem_bytes,
        memory_usage_display=_format_bytes(mem_bytes),
        date_columns=date_cols,
        numeric_columns=numeric_cols,
        categorical_columns=categorical_cols,
    )


# ---------------------------------------------------------------------------
# DataPreviewService — primary entry point
# ---------------------------------------------------------------------------
class DataPreviewService:
    """Read-only service that parses data files and returns schema summaries.

    This service **never** modifies the underlying data.  It reads, inspects,
    and returns a ``PreviewSummary`` for downstream display or analysis.

    Example:
        service = DataPreviewService()
        summary = service.preview(Path("backend/uploads/20260706_sales.csv"))
        print(summary.row_count, summary.column_names)
    """

    def preview(
        self,
        file_path: Path,
        n_rows: int = DEFAULT_PREVIEW_ROWS,
    ) -> PreviewSummary:
        """Parse a file and return its preview summary.

        Args:
            file_path: Absolute path to a CSV or Excel file.
            n_rows:    Number of head rows to include in the preview.

        Returns:
            PreviewSummary containing full schema and sample data.

        Raises:
            UnsupportedFileTypeError: If the extension is not supported.
            FileReadError:            If the file cannot be parsed.
        """
        logger.info("Generating preview for: %s", file_path.name)

        df = _read_file(file_path)
        summary = _build_preview_summary(df, filename=file_path.name, n_rows=n_rows)

        logger.info(
            "Preview complete: %s  ·  %d rows × %d cols  ·  %s",
            summary.filename,
            summary.row_count,
            summary.column_count,
            summary.memory_usage_display,
        )
        return summary

    def preview_from_dataframe(
        self,
        df: pd.DataFrame,
        filename: str = "<in-memory>",
        n_rows: int = DEFAULT_PREVIEW_ROWS,
    ) -> PreviewSummary:
        """Build a preview summary from an already-loaded DataFrame.

        Useful when the file has already been read (e.g. via Streamlit's
        ``UploadedFile``) and converting to a DataFrame is cheaper than
        re-reading from disk.

        Args:
            df:       A pandas DataFrame.
            filename: Label to attach to the summary.
            n_rows:   Number of head rows to include.

        Returns:
            PreviewSummary for the given DataFrame.
        """
        return _build_preview_summary(df, filename=filename, n_rows=n_rows)
