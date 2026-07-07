"""
test_report_agent — Unit tests for the Report Agent.
=====================================================

Tests cover:
    - BaseAgent contract inheritance and properties
    - Input validation scenarios (missing filename, invalid dictionary format)
    - Execution behavior (successful PDF write, failure on write exceptions)
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pytest

from backend.agents.base_agent import AgentInput, BaseAgent
from backend.agents.report_agent import ReportAgent


@pytest.fixture
def report_agent() -> ReportAgent:
    """Fixture returning an instance of ReportAgent."""
    return ReportAgent()


@pytest.fixture
def valid_executive_report() -> dict[str, Any]:
    """Fixture returning a mock valid executive report payload."""
    return {
        "business_health_score": 85,
        "confidence_score": 90,
        "executive_summary": "Overall sales are strong, but inventory turn has decreased.",
        "revenue_analysis": "Revenue trends indicate 10% month-over-month growth.",
        "profit_analysis": "Gross margins remain steady at 45%.",
        "inventory_analysis": "Stock level alert on 5 key product lines.",
        "customer_analysis": "Top 10% customers represent 60% of total transactions.",
        "top_opportunities": ["Promote high-margin product categories", "Bundle slow items"],
        "top_risks": ["Overstocking of seasonal products"],
        "priority_actions": ["Run inventory promo", "Re-negotiate supplier cost"],
        "estimated_business_impact": "Expected margin improvement of 2-3%.",
        "weekly_focus": "Audit inventory counts.",
        "monthly_focus": "Roll out discount strategy.",
    }


class TestReportAgentInterface:
    """Validate standard base agent requirements."""

    def test_inherits_base_agent(self, report_agent: ReportAgent) -> None:
        assert isinstance(report_agent, BaseAgent)

    def test_name(self, report_agent: ReportAgent) -> None:
        assert report_agent.name == "ReportAgent"

    @pytest.mark.asyncio
    async def test_validate_input_none(self, report_agent: ReportAgent) -> None:
        assert not await report_agent.validate_input(None)  # type: ignore

    @pytest.mark.asyncio
    async def test_validate_input_invalid_type(self, report_agent: ReportAgent) -> None:
        assert not await report_agent.validate_input(AgentInput(data=["not_a_dict"], metadata={}))  # type: ignore

    @pytest.mark.asyncio
    async def test_validate_input_missing_filename(self, report_agent: ReportAgent, valid_executive_report: dict[str, Any]) -> None:
        assert not await report_agent.validate_input(
            AgentInput(data={"executive_report": valid_executive_report}, metadata={})
        )

    @pytest.mark.asyncio
    async def test_validate_input_missing_executive_report(self, report_agent: ReportAgent) -> None:
        assert not await report_agent.validate_input(
            AgentInput(data={"filename": "test_sales.csv"}, metadata={})
        )

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, report_agent: ReportAgent, valid_executive_report: dict[str, Any]) -> None:
        assert await report_agent.validate_input(
            AgentInput(
                data={
                    "filename": "test_sales.csv",
                    "executive_report": valid_executive_report,
                },
                metadata={},
            )
        )


class TestReportAgentExecution:
    """Validate report agent PDF compilation workflows."""

    @pytest.mark.asyncio
    async def test_execute_invalid_input(self, report_agent: ReportAgent) -> None:
        result = await report_agent.execute(AgentInput(data={}, metadata={}))
        assert result.status == "failed"
        assert len(result.errors) > 0

    @pytest.mark.asyncio
    async def test_execute_success(self, report_agent: ReportAgent, valid_executive_report: dict[str, Any]) -> None:
        agent_input = AgentInput(
            data={
                "filename": "test_sales.csv",
                "executive_report": valid_executive_report,
                "analytics_report": {"kpis": {"total_revenue": 150000.0}},
            },
            metadata={"filename": "test_sales.csv"},
        )
        result = await report_agent.execute(agent_input)

        assert result.status == "success"
        assert len(result.errors) == 0
        assert "report_filename" in result.data
        assert "report_path" in result.data
        assert result.data["size_bytes"] > 0

        # Clean up generated test PDF
        generated_path = Path(result.data["report_path"])
        if generated_path.exists():
            generated_path.unlink()

    @pytest.mark.asyncio
    async def test_execute_pdf_generation_failure(self, report_agent: ReportAgent, valid_executive_report: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
        # Force a generic write/build failure to trigger exception path
        def mock_generate_pdf_sync(*args, **kwargs):
            raise IOError("Disk full or permission denied")

        monkeypatch.setattr(report_agent, "_generate_pdf_sync", mock_generate_pdf_sync)

        agent_input = AgentInput(
            data={
                "filename": "test_sales.csv",
                "executive_report": valid_executive_report,
            },
            metadata={"filename": "test_sales.csv"},
        )
        result = await report_agent.execute(agent_input)

        assert result.status == "failed"
        assert len(result.errors) > 0
        assert "PDF generation failed" in result.errors[0]
