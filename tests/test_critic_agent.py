"""
test_critic_agent — Unit tests for the Critic Agent (Gemini mock).
==================================================================

Target: 100% test coverage on backend/agents/critic_agent.py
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
from backend.agents.critic_agent import CriticAgent, CriticReport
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
def agent() -> CriticAgent:
    """Fixture returning an instance of the Critic Agent."""
    return CriticAgent()


@pytest.fixture
def valid_inputs() -> dict:
    """Fixture returning a valid input context for the Critic Agent."""
    return {
        "analytics_report": {"kpis": {"total_revenue": 100.0}},
        "executive_report": {"business_health_score": 85},
    }


class TestAgentInterface:
    """Verify that CriticAgent adheres to the BaseAgent API contracts."""

    def test_inherits_base_agent(self, agent: CriticAgent) -> None:
        assert isinstance(agent, BaseAgent)

    def test_name(self, agent: CriticAgent) -> None:
        assert agent.name == "CriticAgent"

    @pytest.mark.asyncio
    async def test_validate_input_none(self, agent: CriticAgent) -> None:
        assert not await agent.validate_input(None)  # type: ignore

    @pytest.mark.asyncio
    async def test_validate_input_invalid_type(self, agent: CriticAgent) -> None:
        assert not await agent.validate_input(AgentInput(data=["not_dict"], metadata={}))  # type: ignore

    @pytest.mark.asyncio
    async def test_validate_input_missing_analytics(self, agent: CriticAgent) -> None:
        assert not await agent.validate_input(AgentInput(data={"executive_report": {}}, metadata={}))

    @pytest.mark.asyncio
    async def test_validate_input_missing_executive(self, agent: CriticAgent) -> None:
        assert not await agent.validate_input(AgentInput(data={"analytics_report": {}}, metadata={}))

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, agent: CriticAgent, valid_inputs: dict) -> None:
        assert await agent.validate_input(AgentInput(data=valid_inputs, metadata={}))


class TestExecutionPipeline:
    """Verify execution logic, prompts formats, and Gemini integrations."""

    @pytest.mark.asyncio
    async def test_execute_invalid_input(self, agent: CriticAgent) -> None:
        result = await agent.execute(AgentInput(data={}, metadata={}))
        assert result.status == "failed"
        assert len(result.errors) > 0

    @pytest.mark.asyncio
    async def test_execute_missing_api_key(self, agent: CriticAgent, valid_inputs: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "")
        agent_input = AgentInput(data=valid_inputs, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "API Key is not configured" in result.errors[0]

    @pytest.mark.asyncio
    async def test_execute_success_with_clean_json(self, agent: CriticAgent, valid_inputs: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        mock_data = {
            "approval_status": "approved",
            "confidence_score": 95,
            "detected_contradictions": [],
            "weak_recommendations": [],
            "missing_opportunities": [],
            "missing_risks": [],
            "suggested_improvements": ["Suggested Improvement 1"],
            "final_verdict": "The report is solid."
        }

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(json.dumps(mock_data)))

        agent_input = AgentInput(data=valid_inputs, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        res_data = result.data
        assert res_data["approval_status"] == "approved"
        assert res_data["confidence_score"] == 95
        assert res_data["final_verdict"] == "The report is solid."
        assert len(res_data["suggested_improvements"]) == 1

    @pytest.mark.asyncio
    async def test_execute_success_with_markdown_brackets(self, agent: CriticAgent, valid_inputs: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        mock_data = {
            "approval_status": "rejected",
            "confidence_score": 75,
            "detected_contradictions": ["Wrong margins"],
            "weak_recommendations": ["Marketing suggestion"],
            "missing_opportunities": ["Overstock items discount"],
            "missing_risks": ["Cash flow constraint"],
            "suggested_improvements": ["Check profit logic"],
            "final_verdict": "Needs minor revision."
        }

        markdown_wrapped = f"```json\n{json.dumps(mock_data)}\n```"

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(markdown_wrapped))

        agent_input = AgentInput(data=valid_inputs, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        res_data = result.data
        assert res_data["approval_status"] == "rejected"
        assert res_data["confidence_score"] == 75

    @pytest.mark.asyncio
    async def test_execute_json_decode_error(self, agent: CriticAgent, valid_inputs: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")
        bad_json = "{'bad_json': unquoted"

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(bad_json))

        agent_input = AgentInput(data=valid_inputs, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "Failed to parse critic feedback report" in result.errors[0]

    @pytest.mark.asyncio
    async def test_execute_api_connection_error(self, agent: CriticAgent, valid_inputs: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = ConnectionError("API connection error simulated.")
        monkeypatch.setattr(genai, "Client", lambda api_key: mock_client)

        agent_input = AgentInput(data=valid_inputs, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "failed"
        assert "Critic agent failed to execute" in result.errors[0]

    @pytest.mark.asyncio
    async def test_execute_missing_prompt_template_file(self, agent: CriticAgent, valid_inputs: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")
        object.__setattr__(settings, "PROJECT_ROOT", Path("/tmp/invalid_path"))

        mock_data = {
            "approval_status": "approved",
            "confidence_score": 85,
            "detected_contradictions": [],
            "weak_recommendations": [],
            "missing_opportunities": [],
            "missing_risks": [],
            "suggested_improvements": [],
            "final_verdict": "Fallback prompt works."
        }

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(json.dumps(mock_data)))

        agent_input = AgentInput(data=valid_inputs, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["final_verdict"] == "Fallback prompt works."

    @pytest.mark.asyncio
    async def test_execute_prompt_read_error(self, agent: CriticAgent, valid_inputs: dict, monkeypatch: pytest.MonkeyPatch) -> None:
        object.__setattr__(settings, "GEMINI_API_KEY", "TEST_KEY")

        def mock_read_text(*args, **kwargs):
            raise IOError("Simulated read template error")
        monkeypatch.setattr(Path, "read_text", mock_read_text)

        mock_data = {
            "approval_status": "approved",
            "confidence_score": 85,
            "detected_contradictions": [],
            "weak_recommendations": [],
            "missing_opportunities": [],
            "missing_risks": [],
            "suggested_improvements": [],
            "final_verdict": "Read error fallback prompt works."
        }

        monkeypatch.setattr(genai, "Client", lambda api_key: _make_client_mock(json.dumps(mock_data)))

        agent_input = AgentInput(data=valid_inputs, metadata={})
        result = await agent.execute(agent_input)

        assert result.status == "success"
        assert result.data["final_verdict"] == "Read error fallback prompt works."

    def test_critic_report_dataclass(self) -> None:
        report = CriticReport(
            approval_status="approved",
            confidence_score=90,
            detected_contradictions=["Contradiction"],
            weak_recommendations=["Weak"],
            missing_opportunities=["Opp"],
            missing_risks=["Risk"],
            suggested_improvements=["Improvement"],
            final_verdict="All good."
        )
        r_dict = report.to_dict()
        assert r_dict["approval_status"] == "approved"
        assert r_dict["confidence_score"] == 90
        assert r_dict["detected_contradictions"] == ["Contradiction"]
