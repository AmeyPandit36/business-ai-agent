"""
test_executive_intelligence_agent — Unit tests for the ExecutiveIntelligenceAgent module.
========================================================================================

Tests cover:
    - BaseAgent interface inheritance and name property
    - Input validation (missing critical analytics schemas)
    - Output schemas (`ExecutiveReport` dataclass conversions)
    - API Key checks (fails cleanly if GEMINI_API_KEY is not defined)
    - Successful execution flow with Mocked Gemini (markdown code fence cleaning, correct JSON parsing)
    - JSON parsing error handling (unparseable Gemini response)
    - General exception handling (Gemini connection/timeout errors)
    - Fallback behavior when prompt text template file is missing

Run with:
    pytest tests/test_executive_intelligence_agent.py -v
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pytest
from google import genai

from backend.agents.base_agent import AgentInput, BaseAgent
from backend.agents.executive_intelligence_agent import ExecutiveIntelligenceAgent, ExecutiveReport
from backend.config.settings import settings


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _make_client_mock(text: str) -> MagicMock:
    """Return a mock genai.Client whose models.generate_content() returns the given text."""
    mock_response = MagicMock()
    mock_response.text = text
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response
    return mock_client


@pytest.fixture
def agent() -> ExecutiveIntelligenceAgent:
    """Provide an ExecutiveIntelligenceAgent instance."""
    return ExecutiveIntelligenceAgent()


@pytest.fixture
def valid_analytics_report() -> dict:
    """Provide a minimal valid BusinessAnalyticsReport dictionary."""
    return {
        "kpis": {
            "total_revenue": 1000.0,
            "total_transactions": 10,
            "average_transaction_value": 100.0,
            "average_selling_price": 10.0,
            "total_cost": 500.0,
            "gross_profit": 500.0,
            "profit_margin_pct": 50.0,
        },
        "charts_data": {"monthly_sales": {"2026-01": 1000.0}},
        "summary": {"product_count": 5},
        "metrics": {"inventory": {"inventory_value": 200.0}},
        "top_lists": {
            "top_products": [{"product": "Prod A", "revenue": 1000.0}],
            "top_customers": [{"customer": "Alice", "revenue": 1000.0}]
        },
        "trend_data": {"overall_trend": "Upward"},
    }


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Interface & Validation
# ─────────────────────────────────────────────────────────────────────────────

class TestAgentInterface:
    """Verify validation boundaries and name property."""

    def test_inherits_base_agent(self, agent: ExecutiveIntelligenceAgent) -> None:
        assert isinstance(agent, BaseAgent)

    def test_name(self, agent: ExecutiveIntelligenceAgent) -> None:
        assert agent.name == "ExecutiveIntelligenceAgent"

    @pytest.mark.asyncio
    async def test_validate_input_none(self, agent: ExecutiveIntelligenceAgent) -> None:
        assert await agent.validate_input(None) is False  # type: ignore

    @pytest.mark.asyncio
    async def test_validate_input_invalid_type(self, agent: ExecutiveIntelligenceAgent) -> None:
        agent_input = AgentInput(data="not-a-dict", metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_missing_kpis(self, agent: ExecutiveIntelligenceAgent) -> None:
        agent_input = AgentInput(data={"top_lists": {}}, metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_missing_top_lists(self, agent: ExecutiveIntelligenceAgent) -> None:
        agent_input = AgentInput(data={"kpis": {}}, metadata={})
        assert await agent.validate_input(agent_input) is False

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict) -> None:
        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        assert await agent.validate_input(agent_input) is True


@pytest.fixture(autouse=True)
def patch_settings():
    """Fixture to safely modify frozen Settings fields and restore them post-test."""
    orig_key = settings.GEMINI_API_KEY
    orig_root = settings.PROJECT_ROOT
    yield
    object.__setattr__(settings, "GEMINI_API_KEY", orig_key)
    object.__setattr__(settings, "PROJECT_ROOT", orig_root)


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Execution Pipeline & Mocked API Calls
# ─────────────────────────────────────────────────────────────────────────────

class TestExecutionPipeline:
    """Verify execution logic, Gemini response parsing, code fence cleaning and errors."""

    @pytest.mark.asyncio
    async def test_execute_invalid_input(self, agent: ExecutiveIntelligenceAgent) -> None:
        agent_input = AgentInput(data="bad", metadata={})
        result = await agent.execute(agent_input)
        assert result.status == "failed"
        assert len(result.errors) > 0

    @pytest.mark.asyncio
    async def test_execute_missing_api_key(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock settings to return an empty API key
        object.__setattr__(settings, "GEMINI_API_KEY", "")
        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "API Key is not configured" in result.errors[0]

    @pytest.mark.asyncio
    async def test_execute_success_with_clean_json(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        # Guarantee API Key is non-empty for test
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        mock_data = {
            "business_health_score": 90,
            "executive_summary": "Outstanding quarterly performance.",
            "revenue_analysis": "Revenue up significantly.",
            "profit_analysis": "Healthy margins.",
            "inventory_analysis": "Inventory stock counts are healthy.",
            "customer_analysis": "Customer repeat metrics are optimal.",
            "top_opportunities": ["Expand Widget A marketing", "Increase Gadget C prices", "Cross-sell customer loyalty program"],
            "top_risks": ["Supply constraints on Widget B", "High concentration of sales on Alice", "Old date anomalies in invoices"],
            "priority_actions": ["Reorder Widget B stock", "Incentivize Bob purchases", "Review invoice metadata dates", "Audit GST rates", "Run sales promo"],
            "estimated_business_impact": "Expected +15% revenue expansion within 60 days.",
            "weekly_focus": "Replenish safety stock of Widget B.",
            "monthly_focus": "Diversify client portfolio to reduce sales dependency on Alice.",
            "confidence_score": 95
        }

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(json.dumps(mock_data)))

        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        res_data = result.data
        assert res_data["executive_summary"] == "Outstanding quarterly performance."
        assert res_data["business_health_score"] == 90
        assert res_data["revenue_analysis"] == "Revenue up significantly."
        assert res_data["profit_analysis"] == "Healthy margins."
        assert res_data["inventory_analysis"] == "Inventory stock counts are healthy."
        assert res_data["customer_analysis"] == "Customer repeat metrics are optimal."
        assert len(res_data["top_opportunities"]) == 3
        assert len(res_data["top_risks"]) == 3
        assert len(res_data["priority_actions"]) == 5
        assert res_data["weekly_focus"] == "Replenish safety stock of Widget B."
        assert res_data["confidence_score"] == 95

    @pytest.mark.asyncio
    async def test_execute_success_with_markdown_brackets(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        mock_data = {
            "business_health_score": 75,
            "executive_summary": "Markdown output test summary.",
            "revenue_analysis": "Revenue looks fine.",
            "profit_analysis": "Profits are stable.",
            "inventory_analysis": "Inventory is stocked.",
            "customer_analysis": "Customer count has grown.",
            "top_opportunities": ["Opp 1", "Opp 2", "Opp 3"],
            "top_risks": ["Risk 1", "Risk 2", "Risk 3"],
            "priority_actions": ["Act 1", "Act 2", "Act 3", "Act 4", "Act 5"],
            "estimated_business_impact": "Medium Impact",
            "weekly_focus": "Weekly focus text",
            "monthly_focus": "Monthly focus text",
            "confidence_score": 90
        }

        # Wrap JSON response in markdown code fences to verify cleaning
        markdown_wrapped = f"```json\n{json.dumps(mock_data)}\n```"

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(markdown_wrapped))

        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        res_data = result.data
        assert res_data["executive_summary"] == "Markdown output test summary."
        assert res_data["business_health_score"] == 75

    @pytest.mark.asyncio
    async def test_execute_json_decode_error(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        # Invalid, unparseable JSON text
        bad_json = "{'bad_json': unquoted_value"

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(bad_json))

        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "Failed to parse strategic report structure" in result.errors[0]

    @pytest.mark.asyncio
    async def test_execute_api_connection_error(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        # Simulate connection/API timeout exception
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = ConnectionError("API connection timed out.")
        monkeypatch.setattr(genai, "Client", lambda api_key: mock_client)

        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "Executive agent failed to execute" in result.errors[0]

    @pytest.mark.asyncio
    async def test_execute_missing_prompt_template_file(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        # Point project root to a dummy path that has no executive_prompt.txt
        object.__setattr__(settings, "PROJECT_ROOT", Path("/tmp/invalid_path"))

        mock_data = {
            "business_health_score": 85,
            "executive_summary": "Summary with fallback template",
            "revenue_analysis": "Rev fallback",
            "profit_analysis": "Profit fallback",
            "inventory_analysis": "Inventory fallback",
            "customer_analysis": "Customer fallback",
            "top_opportunities": ["Opp 1", "Opp 2", "Opp 3"],
            "top_risks": ["Risk 1", "Risk 2", "Risk 3"],
            "priority_actions": ["Act 1", "Act 2", "Act 3", "Act 4", "Act 5"],
            "estimated_business_impact": "Impact text",
            "weekly_focus": "Week focus",
            "monthly_focus": "Month focus",
            "confidence_score": 88
        }

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(json.dumps(mock_data)))

        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["executive_summary"] == "Summary with fallback template"

    @pytest.mark.asyncio
    async def test_execute_prompt_read_error(self, agent: ExecutiveIntelligenceAgent, valid_analytics_report: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        # Mock Path.read_text to raise an exception
        def mock_read_text(*args, **kwargs):
            raise IOError("Simulated read error")
        monkeypatch.setattr(Path, "read_text", mock_read_text)

        mock_data = {
            "business_health_score": 85,
            "executive_summary": "Summary with fallback template due to read error",
            "revenue_analysis": "Rev fallback",
            "profit_analysis": "Profit fallback",
            "inventory_analysis": "Inventory fallback",
            "customer_analysis": "Customer fallback",
            "top_opportunities": ["Opp 1", "Opp 2", "Opp 3"],
            "top_risks": ["Risk 1", "Risk 2", "Risk 3"],
            "priority_actions": ["Act 1", "Act 2", "Act 3", "Act 4", "Act 5"],
            "estimated_business_impact": "Impact text",
            "weekly_focus": "Week focus",
            "monthly_focus": "Month focus",
            "confidence_score": 88
        }

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(json.dumps(mock_data)))

        agent_input = AgentInput(data=valid_analytics_report, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["executive_summary"] == "Summary with fallback template due to read error"

    @pytest.mark.asyncio
    async def test_executive_report_dataclass(self) -> None:
        report = ExecutiveReport(
            business_health_score=80,
            executive_summary="Summary",
            revenue_analysis="Revenue",
            profit_analysis="Profit",
            inventory_analysis="Inventory",
            customer_analysis="Customer",
            top_opportunities=["Opp 1"],
            top_risks=["Risk 1"],
            priority_actions=["Action 1"],
            estimated_business_impact="Impact",
            weekly_focus="Week",
            monthly_focus="Month",
            confidence_score=95
        )
        r_dict = report.to_dict()
        assert r_dict["executive_summary"] == "Summary"
        assert r_dict["business_health_score"] == 80
