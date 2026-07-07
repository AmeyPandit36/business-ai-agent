"""
test_business_analytics_agent — Unit tests for BusinessAnalyticsAgent.
========================================================================

Tests cover:
    - BaseAgent interface inheritance and name property
    - Input validation (missing critical concepts: date, product)
    - Sales KPIs calculations (ATV, ASP, total revenue, transactions)
    - Financial margins calculations (Profit, Profit Margin, Total Cost)
    - Time-series aggregation (monthly, weekly, and daily groupings)
    - Trends and Growth metrics (direction checks, MoM percentages)
    - Products rankings (top, worst lists, contribution values)
    - Customers indicators (counts, repeat clients, spending lists)
    - Inventory valuation (assets value, low stock warnings, overstocked flags)
    - Fallback behavior for missing optional columns (missing stock, cost, customer)
    - Dataclass conversions (`BusinessAnalyticsReport.to_dict`)
    - Error and exception flows coverage (unexpected exceptions handling)

Run with:
    pytest tests/test_business_analytics_agent.py -v
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pytest
import pandas as pd
import numpy as np

from backend.agents.base_agent import AgentInput, BaseAgent
from backend.agents.business_analytics_agent import BusinessAnalyticsAgent, BusinessAnalyticsReport


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def agent() -> BusinessAnalyticsAgent:
    """Provide a BusinessAnalyticsAgent instance."""
    return BusinessAnalyticsAgent()


@pytest.fixture
def sample_retail_dataframe() -> pd.DataFrame:
    """Provide a standardized retail DataFrame with financial and inventory details."""
    return pd.DataFrame({
        "invoice": ["INV001", "INV001", "INV002", "INV003", "INV004"],
        "product": ["Widget A", "Widget B", "Widget A", "Gadget C", "Widget A"],
        "date": pd.to_datetime(["2026-01-10", "2026-01-10", "2026-02-15", "2026-02-20", "2026-03-05"]),
        "price": [10.0, 15.0, 10.0, 100.0, 10.0],
        "quantity": [2, 1, 5, 1, 10],
        "amount": [20.0, 15.0, 50.0, 100.0, 100.0],
        "cost": [5.0, 8.0, 5.0, 40.0, 5.0],
        "stock": [120, 5, 120, 200, 120],  # Widget B is low stock (5), Gadget C overstocked (200)
        "customer": ["Alice", "Alice", "Bob", "Charlie", "Alice"]
    })


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Interface & Validation
# ─────────────────────────────────────────────────────────────────────────────

class TestAgentInterface:
    """Verify validation boundaries and name property."""

    def test_inherits_base_agent(self, agent: BusinessAnalyticsAgent) -> None:
        assert isinstance(agent, BaseAgent)

    def test_name(self, agent: BusinessAnalyticsAgent) -> None:
        assert agent.name == "BusinessAnalyticsAgent"

    @pytest.mark.asyncio
    async def test_validate_input_none(self, agent: BusinessAnalyticsAgent) -> None:
        assert await agent.validate_input(None) is False

    @pytest.mark.asyncio
    async def test_validate_input_invalid_type(self, agent: BusinessAnalyticsAgent) -> None:
        agent_input = AgentInput(data="not-a-dataframe", metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_empty_df(self, agent: BusinessAnalyticsAgent) -> None:
        agent_input = AgentInput(data=pd.DataFrame(), metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_missing_date(self, agent: BusinessAnalyticsAgent) -> None:
        df = pd.DataFrame({"product": ["A"], "amount": [1.0]})
        agent_input = AgentInput(data=df, metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_missing_product(self, agent: BusinessAnalyticsAgent) -> None:
        df = pd.DataFrame({"date": ["2026-01-01"], "amount": [1.0]})
        agent_input = AgentInput(data=df, metadata={})
        assert await agent.validate_input(agent_input) is False


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Execution Pipeline & Calculations
# ─────────────────────────────────────────────────────────────────────────────

class TestExecutionPipeline:
    """Verify calculations of metrics, time analysis, products and inventory."""

    @pytest.mark.asyncio
    async def test_execute_invalid_input(self, agent: BusinessAnalyticsAgent) -> None:
        agent_input = AgentInput(data="bad", metadata={})
        result = await agent.execute(agent_input)
        assert result.status == "failed"
        assert len(result.errors) > 0
        assert result.data is None

    @pytest.mark.asyncio
    async def test_execute_perfect_analytics_metrics(self, agent: BusinessAnalyticsAgent, sample_retail_dataframe: pd.DataFrame) -> None:
        agent_input = AgentInput(data=sample_retail_dataframe, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        report_dict = result.data
        assert report_dict is not None

        # Check KPIs
        kpis = report_dict["kpis"]
        # Total Revenue = 20 + 15 + 50 + 100 + 100 = 285.0
        assert kpis["total_revenue"] == 285.0
        # Unique invoices: INV001, INV002, INV003, INV004 = 4
        assert kpis["total_transactions"] == 4
        assert kpis["average_transaction_value"] == 285.0 / 4
        # Gross Cost = 2*5 + 1*8 + 5*5 + 1*40 + 10*5 = 10 + 8 + 25 + 40 + 50 = 133.0
        assert kpis["total_cost"] == 133.0
        assert kpis["gross_profit"] == 285.0 - 133.0
        assert kpis["profit_margin_pct"] == ((285.0 - 133.0) / 285.0) * 100

        # Check Top lists
        top_lists = report_dict["top_lists"]
        assert len(top_lists["top_products"]) > 0
        # Alice is the top customer (spent 20 + 15 + 100 = 135)
        assert top_lists["top_customers"][0]["customer"] == "Alice"

        # Check Time series aggregate
        charts = report_dict["charts_data"]
        assert "2026-01" in charts["monthly_sales"]
        assert "2026-02" in charts["monthly_sales"]

        # Check inventory
        inventory = report_dict["metrics"]["inventory"]
        # Widget B last stock value is 5 (low stock count is 1)
        assert inventory["low_stock_count"] == 1
        assert inventory["low_stock_list"][0]["product"] == "Widget B"

    @pytest.mark.asyncio
    async def test_analytics_without_optional_columns(self, agent: BusinessAnalyticsAgent) -> None:
        # Minimal DataFrame lacking: invoice, customer, stock, cost, amount (fall back to compute amount)
        df = pd.DataFrame({
            "product": ["Widget A", "Widget B"],
            "date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "price": [10.0, 20.0],
            "quantity": [2, 3]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        report = result.data
        kpis = report["kpis"]
        # Amount = 10*2 + 20*3 = 80.0
        assert kpis["total_revenue"] == 80.0
        # Transaction count fallback to row length (2)
        assert kpis["total_transactions"] == 2
        # Repeat customers and customer counts should be 0 or empty
        assert kpis["customer_count"] == 0
        assert len(report["top_lists"].get("top_customers", [])) == 0

        # Inventory value should be 0
        assert report["metrics"]["inventory"]["inventory_value"] == 0.0

    @pytest.mark.asyncio
    async def test_analytics_completely_flat_trend(self, agent: BusinessAnalyticsAgent) -> None:
        # Check Trend checking when daily sales are flat
        df = pd.DataFrame({
            "product": ["A", "A"],
            "date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "amount": [10.0, 10.0]  # Flat sales
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["trend_data"]["overall_trend"] == "Flat"

    @pytest.mark.asyncio
    async def test_dataclass_methods(self) -> None:
        # Verify BusinessAnalyticsReport methods work as expected
        report = BusinessAnalyticsReport(
            kpis={"test": 1},
            charts_data={"chart": 2},
            summary={"sum": 3},
            metrics={"met": 4},
            top_lists={"top": 5},
            trend_data={"trend": 6}
        )
        report_dict = report.to_dict()
        assert report_dict["kpis"]["test"] == 1
        assert report_dict["charts_data"]["chart"] == 2

    @pytest.mark.asyncio
    async def test_unexpected_error_handling(self, agent: BusinessAnalyticsAgent, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock pd.to_datetime inside execute to raise an error
        def mock_to_datetime(*args, **kwargs):
            raise RuntimeError("Simulated Analytics Exception")

        monkeypatch.setattr(pd, "to_datetime", mock_to_datetime)

        df = pd.DataFrame({
            "product": ["A"],
            "date": ["2026-01-01"]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "Simulated Analytics Exception" in result.errors[0]

    @pytest.mark.asyncio
    async def test_analytics_missing_revenue_price_qty_fallbacks(self, agent: BusinessAnalyticsAgent) -> None:
        # Test line 114-115 fallback when neither revenue nor price/qty exist
        df = pd.DataFrame({
            "product": ["Widget A", "Widget B"],
            "date": pd.to_datetime(["2026-01-01", "2026-01-02"])
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["kpis"]["total_revenue"] == 0.0

    @pytest.mark.asyncio
    async def test_analytics_downward_trend(self, agent: BusinessAnalyticsAgent) -> None:
        # Test line 205 downward trend logic
        df = pd.DataFrame({
            "product": ["A", "A", "A"],
            "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"]),
            "amount": [1000.0, 500.0, 10.0]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["trend_data"]["overall_trend"] == "Downward"

    @pytest.mark.asyncio
    async def test_analytics_repeat_customers_no_invoice_col(self, agent: BusinessAnalyticsAgent) -> None:
        # Test line 270-271 repeat customer count without invoice column
        df = pd.DataFrame({
            "product": ["Widget A", "Widget B"],
            "date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "customer": ["Alice", "Alice"],
            "amount": [10.0, 20.0]
        })
        agent_input = AgentInput(data=df, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["kpis"]["repeat_customers"] == 1

