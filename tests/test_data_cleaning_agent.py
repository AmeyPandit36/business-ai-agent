"""
test_data_cleaning_agent — Unit tests for the DataCleaningAgent module.
========================================================================

Tests cover:
    - BaseAgent interface inheritance and name property
    - Input validation (valid/invalid payload types, empty DataFrame)
    - Empty row and column removal
    - Duplicate row detection and removal
    - Column name standardisation (snake_case conversion, variations resolution, concept collision)
    - Whitespace trimming and text case normalization
    - Numeric conversions (stripping symbols, parsing success/failure, null filling)
    - Date conversions (parsing success/failure, parsing error warning logging)
    - Business logic violations detection (negative values, future dates)
    - Structured AgentOutput checking (success status, metadata matching)

Run with:
    pytest tests/test_data_cleaning_agent.py -v
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from datetime import datetime, timedelta
import pytest
import pandas as pd
import numpy as np

from backend.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from backend.agents.data_cleaning_agent import DataCleaningAgent, _to_snake_case, _normalize_string


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def agent() -> DataCleaningAgent:
    """Provide a DataCleaningAgent instance."""
    return DataCleaningAgent()


@pytest.fixture
def base_raw_dataframe() -> pd.DataFrame:
    """Provide a standard raw DataFrame with typical retail variations and anomalies."""
    future_date = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
    return pd.DataFrame({
        "Invoice No": ["INV-001", "INV-002", "INV-003", "INV-003", None, "INV-004"],
        "Product Name": ["  widgets  ", "gadget", "thingy", "thingy", None, "future item"],
        "price": ["$10.50", "20.00", "-5.00", "20.00", None, "100.00"],
        "Qty": ["5", " 10 ", "2", "2", None, "abc"],  # non-numeric abc
        "date": ["2026-01-01", "2026-02-01", "invalid-date", "2026-02-01", None, future_date],
        "unrelatedcol": [1, 2, 3, 3, None, 4]
    })


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Helpers
# ─────────────────────────────────────────────────────────────────────────────

class TestHelpers:
    """Test helper functions of the module."""

    @pytest.mark.parametrize("input_name, expected", [
        ("Invoice No.", "invoice_no"),
        ("Product Name", "product_name"),
        ("GST Amount (%)", "gst_amount"),
        ("unit   price", "unit_price"),
        ("QuantitySold", "quantity_sold"),
        ("camelCaseTest", "camel_case_test"),
        ("__leading_trailing__", "leading_trailing"),
    ])
    def test_to_snake_case(self, input_name: str, expected: str) -> None:
        assert _to_snake_case(input_name) == expected

    def test_normalize_string(self) -> None:
        assert _normalize_string("Invoice No.") == "invoiceno"
        assert _normalize_string("QTY sold") == "qtysold"


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Base Interface & validation
# ─────────────────────────────────────────────────────────────────────────────

class TestAgentInterface:
    """Test validation and base interface properties."""

    def test_inherits_base_agent(self, agent: DataCleaningAgent) -> None:
        assert isinstance(agent, BaseAgent)

    def test_name(self, agent: DataCleaningAgent) -> None:
        assert agent.name == "DataCleaningAgent"

    @pytest.mark.asyncio
    async def test_validate_input_none(self, agent: DataCleaningAgent) -> None:
        assert await agent.validate_input(None) is False

    @pytest.mark.asyncio
    async def test_validate_input_invalid_type(self, agent: DataCleaningAgent) -> None:
        agent_input = AgentInput(data="not-a-dataframe", metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_empty_df(self, agent: DataCleaningAgent) -> None:
        agent_input = AgentInput(data=pd.DataFrame(), metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, agent: DataCleaningAgent, base_raw_dataframe: pd.DataFrame) -> None:
        agent_input = AgentInput(data=base_raw_dataframe, metadata={})
        assert await agent.validate_input(agent_input) is True


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Execution and pipeline
# ─────────────────────────────────────────────────────────────────────────────

class TestExecutionPipeline:
    """Test full execution of the cleaning pipeline."""

    @pytest.mark.asyncio
    async def test_execute_validation_failure(self, agent: DataCleaningAgent) -> None:
        agent_input = AgentInput(data="invalid-payload", metadata={})
        result = await agent.execute(agent_input)
        assert result.status == "failed"
        assert len(result.errors) > 0
        assert result.data is None

    @pytest.mark.asyncio
    async def test_execute_empty_rows_and_cols(self, agent: DataCleaningAgent) -> None:
        df = pd.DataFrame([
            [None, None, None],
            [1, "Widget A", None],
            [None, None, None]
        ], columns=["id", "product", "empty_col"])

        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data is not None

        # Empty column "empty_col" should be removed
        assert "empty_col" not in result.data.columns
        # Empty rows should be removed (leaving only 1 row)
        assert len(result.data) == 1

        report = result.metadata["cleaning_report"]
        assert report["rows_removed"] == 2
        assert "empty_col" in report["columns_removed"]

    @pytest.mark.asyncio
    async def test_execute_duplicate_rows(self, agent: DataCleaningAgent) -> None:
        df = pd.DataFrame({
            "invoice": ["1", "2", "1", "3"],
            "product": ["Widget", "Gadget", "Widget", "Thingy"]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert len(result.data) == 3
        assert result.metadata["cleaning_report"]["duplicates_removed"] == 1

    @pytest.mark.asyncio
    async def test_execute_text_case_normalization(self, agent: DataCleaningAgent) -> None:
        df = pd.DataFrame({
            "product": ["  WIDGET A  ", "gadget b", None],
            "customer": ["john doe", "  JANE DOE  ", None],
            "supplier": ["acme corp", "global ltd", None]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        cleaned_df = result.data
        assert cleaned_df["product"].iloc[0] == "Widget A"
        assert cleaned_df["product"].iloc[1] == "Gadget B"
        assert cleaned_df["customer"].iloc[0] == "John Doe"
        assert cleaned_df["customer"].iloc[1] == "Jane Doe"
        assert cleaned_df["supplier"].iloc[0] == "Acme Corp"
        assert cleaned_df["supplier"].iloc[1] == "Global Ltd"

    @pytest.mark.asyncio
    async def test_execute_numeric_conversions(self, agent: DataCleaningAgent) -> None:
        df = pd.DataFrame({
            "price": ["$12.50", "  1,000.00 ", "-15.00", "invalid_num"],
            "qty": ["5", "10", None, "abc"]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        cleaned_df = result.data
        # Standardised concepts rename
        assert "price" in cleaned_df.columns
        assert "quantity" in cleaned_df.columns

        # Verify pricing numeric conversions
        assert cleaned_df["price"].iloc[0] == 12.5
        assert cleaned_df["price"].iloc[1] == 1000.0
        assert cleaned_df["price"].iloc[2] == -15.0  # Kept negative (invalid logic handles warning)
        assert cleaned_df["price"].iloc[3] == 0.0     # Invalid converted to 0.0

        # Verify quantity conversion and missing value fills
        assert cleaned_df["quantity"].iloc[0] == 5.0
        assert cleaned_df["quantity"].iloc[2] == 0.0
        assert cleaned_df["quantity"].iloc[3] == 0.0

        report = result.metadata["cleaning_report"]
        assert "price" in report["data_type_conversions"]
        assert "quantity" in report["data_type_conversions"]
        # Check null values handled list
        assert report["null_values_handled"]["quantity"] >= 1

    @pytest.mark.asyncio
    async def test_execute_date_conversions(self, agent: DataCleaningAgent) -> None:
        df = pd.DataFrame({
            "date": ["2026-01-15", "2026-02-15", "invalid-date-format"]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        cleaned_df = result.data
        assert pd.api.types.is_datetime64_any_dtype(cleaned_df["date"])
        assert not pd.isna(cleaned_df["date"].iloc[0])
        assert pd.isna(cleaned_df["date"].iloc[2])  # Unparseable coerced to NaT

        report = result.metadata["cleaning_report"]
        assert "date" in report["date_conversions"]
        assert report["null_values_handled"]["date"] == 1

    @pytest.mark.asyncio
    async def test_execute_business_invalid_values(self, agent: DataCleaningAgent) -> None:
        future_date = (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d")
        df = pd.DataFrame({
            "price": [10.0, -2.5, 0.0],
            "qty": [10, -5, 1],
            "date": ["2026-01-01", "2026-01-02", future_date]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["cleaning_report"]
        assert report["invalid_values_found"]["price"] == 1
        assert report["invalid_values_found"]["quantity"] == 1
        assert report["invalid_values_found"]["date"] == 1
        assert len(report["warnings"]) >= 3

    @pytest.mark.asyncio
    async def test_concept_name_collision(self, agent: DataCleaningAgent) -> None:
        # Create columns that map to the same target standard name
        df = pd.DataFrame({
            "Invoice No": [1, 2],
            "Bill No": [3, 4]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        # Both should map to invoice, but be suffix-differentiated
        cols = list(result.data.columns)
        assert "invoice" in cols
        assert "invoice_1" in cols

    @pytest.mark.asyncio
    async def test_unexpected_error_handling(self, agent: DataCleaningAgent, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock df.copy() to raise an exception to test top-level try/except block
        def mock_copy(*args, **kwargs):
            raise ValueError("Simulated Copy Error")

        df = pd.DataFrame({"col": [1]})
        monkeypatch.setattr(df, "copy", mock_copy)

        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "Simulated Copy Error" in result.errors[0]

    @pytest.mark.asyncio
    async def test_numeric_fillna_for_existing_numeric_column(self, agent: DataCleaningAgent) -> None:
        # Test filling null values when a column is already numeric (lines 339-340)
        df = pd.DataFrame({
            "price": [10.5, None, 20.0],
            "other": [1, 2, 3]  # Ensure row is not dropped as completely empty
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["price"].iloc[1] == 0.0
        assert result.metadata["cleaning_report"]["null_values_handled"]["price"] == 1

    @pytest.mark.asyncio
    async def test_text_standardization_error_handling(self, agent: DataCleaningAgent) -> None:
        # Test text standardisation error handling block (lines 289-290)
        class BadString(str):
            def strip(self, *args, **kwargs):
                raise ValueError("Simulated Strip Error")

        df = pd.DataFrame({
            "product": pd.Series([BadString("hello"), "world"], dtype=object)
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert len(result.metadata["cleaning_report"]["warnings"]) > 0
        assert "Could not standardise text" in result.metadata["cleaning_report"]["warnings"][0]

    @pytest.mark.asyncio
    async def test_numeric_conversion_error_handling(self, agent: DataCleaningAgent) -> None:
        # Test numeric conversion error handling block (lines 333-334)
        class BadObject:
            def __str__(self):
                raise ValueError("Simulated Str Error")

        df = pd.DataFrame({
            "price": [BadObject(), "10.0"]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert len(result.metadata["cleaning_report"]["warnings"]) > 0
        assert "Failed to convert column" in result.metadata["cleaning_report"]["warnings"][0]

    @pytest.mark.asyncio
    async def test_date_conversion_error_handling(self, agent: DataCleaningAgent, monkeypatch: pytest.MonkeyPatch) -> None:
        # Test datetime conversion error handling block (lines 367-368)
        def mock_to_datetime(*args, **kwargs):
            raise ValueError("Simulated DateTime Error")

        monkeypatch.setattr(pd, "to_datetime", mock_to_datetime)

        df = pd.DataFrame({
            "date": ["2026-01-01", "2026-02-01"]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert len(result.metadata["cleaning_report"]["warnings"]) > 0
        assert "Failed to convert column" in result.metadata["cleaning_report"]["warnings"][0]

