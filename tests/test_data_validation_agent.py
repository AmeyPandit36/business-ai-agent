"""
test_data_validation_agent — Unit tests for the DataValidationAgent module.
==========================================================================

Tests cover:
    - BaseAgent interface inheritance and name property
    - Input validation (valid/invalid payload types)
    - Short-circuiting on empty datasets
    - Dataset schema validations (duplicate column names, missing concepts, null IDs)
    - Inconsistent invoice metadata checks (duplicate invoices linked to multiple clients/dates)
    - Pricing logic checks (negative, zero, extreme values, cost > price)
    - Quantity limits validation (negative, extreme values)
    - Chronological validations (future timestamps, NaT checks, wide/old dates range)
    - Revenue logical validations (negative, zero amounts)
    - GST rate validity (negative rates, rates > 30%)
    - Stock counts consistency (negative inventory counts)
    - Transaction fields integrity (blank customer names, blank supplier names)
    - Quality score computation logic (proper deduction checks and clamps)

Run with:
    pytest tests/test_data_validation_agent.py -v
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

from backend.agents.base_agent import AgentInput, BaseAgent
from backend.agents.data_validation_agent import DataValidationAgent, RuleResult


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def agent() -> DataValidationAgent:
    """Provide a DataValidationAgent instance."""
    return DataValidationAgent()


@pytest.fixture
def perfect_cleaned_dataframe() -> pd.DataFrame:
    """Provide a clean, logically consistent retail DataFrame."""
    return pd.DataFrame({
        "invoice": ["INV001", "INV001", "INV002"],
        "product": ["Widget A", "Widget B", "Gadget C"],
        "date": pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-02"]),
        "price": [10.0, 15.0, 20.0],
        "quantity": [2, 1, 5],
        "amount": [20.0, 15.0, 100.0],
        "gst": [5.0, 5.0, 10.0],
        "cost": [7.0, 10.0, 15.0],
        "stock": [100, 50, 200],
        "customer": ["Alice", "Alice", "Bob"],
        "supplier": ["Supplier X", "Supplier X", "Supplier Y"]
    })


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Interface & Validation
# ─────────────────────────────────────────────────────────────────────────────

class TestAgentInterface:
    """Verify validation boundary conditions and properties."""

    def test_inherits_base_agent(self, agent: DataValidationAgent) -> None:
        assert isinstance(agent, BaseAgent)

    def test_name(self, agent: DataValidationAgent) -> None:
        assert agent.name == "DataValidationAgent"

    @pytest.mark.asyncio
    async def test_validate_input_none(self, agent: DataValidationAgent) -> None:
        assert await agent.validate_input(None) is False

    @pytest.mark.asyncio
    async def test_validate_input_invalid_type(self, agent: DataValidationAgent) -> None:
        agent_input = AgentInput(data="not-a-dataframe", metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, agent: DataValidationAgent, perfect_cleaned_dataframe: pd.DataFrame) -> None:
        agent_input = AgentInput(data=perfect_cleaned_dataframe, metadata={})
        assert await agent.validate_input(agent_input) is True


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Validation Rule Outputs
# ─────────────────────────────────────────────────────────────────────────────

class TestValidationRules:
    """Verify execution of retail business validation constraints."""

    @pytest.mark.asyncio
    async def test_execute_invalid_input(self, agent: DataValidationAgent) -> None:
        agent_input = AgentInput(data="bad", metadata={})
        result = await agent.execute(agent_input)
        assert result.status == "failed"
        assert len(result.errors) > 0

    @pytest.mark.asyncio
    async def test_empty_dataset_check(self, agent: DataValidationAgent) -> None:
        df = pd.DataFrame()
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        report = result.metadata["validation_report"]
        assert report["quality_score"] == 50  # 100 - 50 (critical empty check)
        assert len(report["errors"]) == 1
        assert "empty_dataset" in [r["rule"] for r in report["failed_rules"]]

    @pytest.mark.asyncio
    async def test_duplicate_columns_check(self, agent: DataValidationAgent) -> None:
        df = pd.DataFrame([[1, 2]], columns=["col", "col"])
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        assert any(r["rule"] == "duplicate_columns" for r in report["failed_rules"])

    @pytest.mark.asyncio
    async def test_missing_business_concepts_check(self, agent: DataValidationAgent) -> None:
        # Lacks date and financial/qty columns
        df = pd.DataFrame({"product": ["A"]})
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        assert any(r["rule"] == "missing_business_concepts" for r in report["failed_rules"])

    @pytest.mark.asyncio
    async def test_missing_primary_identifiers_check(self, agent: DataValidationAgent) -> None:
        df = pd.DataFrame({
            "date": pd.to_datetime(["2026-01-01"]),
            "invoice": [None],
            "product": [None],
            "amount": [10.0]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        assert any(r["rule"] == "missing_primary_identifiers" for r in report["failed_rules"])

    @pytest.mark.asyncio
    async def test_duplicate_invoice_anomalies(self, agent: DataValidationAgent) -> None:
        # Same invoice mapped to different customers and different dates
        df = pd.DataFrame({
            "invoice": ["INV001", "INV001"],
            "product": ["Widget A", "Widget B"],
            "date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "amount": [10.0, 20.0],
            "customer": ["Alice", "Bob"]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        assert any(r["rule"] == "duplicate_invoice_anomalies" for r in report["failed_rules"])

    @pytest.mark.asyncio
    async def test_price_rules_checks(self, agent: DataValidationAgent) -> None:
        df = pd.DataFrame({
            "invoice": ["INV001", "INV002", "INV003", "INV004"],
            "product": ["A", "B", "C", "D"],
            "date": pd.to_datetime(["2026-01-01"] * 4),
            "price": [-5.0, 0.0, 15000.0, 10.0],
            "quantity": [1, 1, 1, 1],
            "cost": [0.0, 0.0, 0.0, 15.0]  # cost > price for item D
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        failed = [r["rule"] for r in report["failed_rules"]]
        assert "negative_price" in failed
        assert "zero_price" in failed
        assert "extremely_high_price" in failed
        assert "cost_exceeds_selling_price" in failed

    @pytest.mark.asyncio
    async def test_quantity_rules_checks(self, agent: DataValidationAgent) -> None:
        df = pd.DataFrame({
            "invoice": ["INV001", "INV002"],
            "product": ["A", "B"],
            "date": pd.to_datetime(["2026-01-01"] * 2),
            "price": [10.0, 10.0],
            "quantity": [-2, 20000]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        failed = [r["rule"] for r in report["failed_rules"]]
        assert "negative_quantity" in failed
        assert "extremely_large_quantity" in failed

    @pytest.mark.asyncio
    async def test_dates_anomalies_checks(self, agent: DataValidationAgent) -> None:
        future_date = (datetime.now() + timedelta(days=10))
        very_old_date = datetime(1995, 1, 1)

        df = pd.DataFrame({
            "invoice": ["INV001", "INV002", "INV003"],
            "product": ["A", "B", "C"],
            "date": pd.Series([future_date, None, very_old_date], dtype="object"),
            "amount": [10.0, 10.0, 10.0]
        })
        # Coerce/convert to Datetime inside test for testing anomalies
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        failed = [r["rule"] for r in report["failed_rules"]]
        assert "future_dates" in failed
        assert "impossible_dates" in failed
        assert "date_range_anomalies" in failed

    @pytest.mark.asyncio
    async def test_revenue_and_gst_checks(self, agent: DataValidationAgent) -> None:
        df = pd.DataFrame({
            "invoice": ["INV001", "INV002", "INV003"],
            "product": ["A", "B", "C"],
            "date": pd.to_datetime(["2026-01-01"] * 3),
            "amount": [-10.0, 0.0, 50.0],
            "gst": [0.0, 0.0, 35.0]  # GST rate 35% is invalid (>30%)
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        failed = [r["rule"] for r in report["failed_rules"]]
        assert "negative_revenue" in failed
        assert "zero_revenue" in failed
        assert "invalid_gst_percentages" in failed

    @pytest.mark.asyncio
    async def test_inventory_and_blank_names_checks(self, agent: DataValidationAgent) -> None:
        df = pd.DataFrame({
            "invoice": ["INV001", "INV002"],
            "product": ["A", "B"],
            "date": pd.to_datetime(["2026-01-01"] * 2),
            "amount": [10.0, 10.0],
            "stock": [-5, 10],
            "customer": [None, "Bob"],
            "supplier": ["Supplier X", ""]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        failed = [r["rule"] for r in report["failed_rules"]]
        assert "negative_stock" in failed
        assert "blank_customer_names" in failed
        assert "blank_supplier_names" in failed

    @pytest.mark.asyncio
    async def test_perfect_dataframe_passes_all(self, agent: DataValidationAgent, perfect_cleaned_dataframe: pd.DataFrame) -> None:
        agent_input = AgentInput(data=perfect_cleaned_dataframe, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        report = result.metadata["validation_report"]
        assert report["quality_score"] == 100
        assert len(report["failed_rules"]) == 0
        assert report["validation_summary"]["failed_count"] == 0
        assert report["validation_summary"]["critical_errors_count"] == 0
        assert report["validation_summary"]["warnings_count"] == 0

    @pytest.mark.asyncio
    async def test_date_range_anomaly_old_date_only(self, agent: DataValidationAgent) -> None:
        # Date range span is 0 days (not > 10 years), but year is < 2000
        df = pd.DataFrame({
            "invoice": ["INV001"],
            "product": ["A"],
            "date": pd.to_datetime([datetime(1995, 1, 1)]),
            "amount": [10.0]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        report = result.metadata["validation_report"]
        assert any(r["rule"] == "date_range_anomalies" for r in report["failed_rules"])
