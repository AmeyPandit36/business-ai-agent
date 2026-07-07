"""
test_business_workflow — Unit tests for LangGraph BI Multi-Agent Orchestration.
=============================================================================

Tests cover:
    - Successful pipeline execution (Linear START -> Cleaning -> Validation -> Analytics -> Advisor -> END)
    - Clean retry cycle: Validation returns critical errors, triggers cleaning retry once, and then succeeds
    - Halted retry cycle: Validation fails twice in a row, routing to END with failed_validation status
    - Error handling: Node level exceptions are caught gracefully and stored in errors list, status="failed"
    - Node validation: Correct state transitions and metrics populated at each step

Run with:
    pytest tests/test_business_workflow.py -v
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
import pandas as pd

from backend.agents.base_agent import AgentOutput
from backend.agents.business_analytics_agent import BusinessAnalyticsAgent
from backend.agents.data_cleaning_agent import DataCleaningAgent
from backend.agents.data_validation_agent import DataValidationAgent
from backend.agents.executive_intelligence_agent import ExecutiveIntelligenceAgent
from backend.agents.critic_agent import CriticAgent
from backend.workflows.business_workflow import WorkflowState, run_business_workflow


# ─────────────────────────────────────────────────────────────────────────────
# Mocks & Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def raw_test_df() -> pd.DataFrame:
    """Provide a mock raw DataFrame to execute through the graph."""
    return pd.DataFrame({"product": ["A", "B"], "date": ["2026-01-01", "2026-01-02"]})


# ─────────────────────────────────────────────────────────────────────────────
# Tests: Orchestrated Graph Pipeline
# ─────────────────────────────────────────────────────────────────────────────

class TestWorkflowPipeline:
    """Verify state propagation, routing rules, retry counts, and graceful node failures."""

    @pytest.mark.asyncio
    async def test_successful_pipeline_execution(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock DataCleaningAgent
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        # Mock DataValidationAgent
        mock_val_report = {
            "validation_summary": {
                "critical_errors_count": 0,
                "warnings_count": 0
            }
        }
        async def mock_val_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={"validation_report": mock_val_report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        # Mock BusinessAnalyticsAgent
        mock_analytics_report = {"kpis": {"total_revenue": 100.0}, "top_lists": {}}
        async def mock_anal_execute(*args, **kwargs):
            return AgentOutput(data=mock_analytics_report, metadata={"analytics_report": mock_analytics_report}, status="success", errors=[])
        monkeypatch.setattr(BusinessAnalyticsAgent, "execute", mock_anal_execute)

        # Mock ExecutiveIntelligenceAgent
        mock_executive_report = {"business_health_score": 85}
        async def mock_exec_execute(*args, **kwargs):
            return AgentOutput(data=mock_executive_report, metadata={"executive_report": mock_executive_report}, status="success", errors=[])
        monkeypatch.setattr(ExecutiveIntelligenceAgent, "execute", mock_exec_execute)

        # Mock CriticAgent
        mock_critic_report = {"approval_status": "approved", "confidence_score": 90}
        async def mock_critic_execute(*args, **kwargs):
            return AgentOutput(data=mock_critic_report, metadata={"critic_report": mock_critic_report}, status="success", errors=[])
        monkeypatch.setattr(CriticAgent, "execute", mock_critic_execute)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "success"
        assert final_state["cleaned_data"] is not None
        assert final_state["validation_report"] == mock_val_report
        assert final_state["analytics_report"] == mock_analytics_report
        assert final_state["executive_report"] == mock_executive_report
        assert "Executive Intelligence Node" in final_state["completed_steps"]
        assert len(final_state["errors"]) == 0

    @pytest.mark.asyncio
    async def test_validation_failure_triggers_retry_once_and_succeeds(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock DataCleaningAgent
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        # Mock DataValidationAgent: returns failure on first check, success on retry
        call_count = 0
        async def mock_val_execute(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # First run has critical error
                report = {"validation_summary": {"critical_errors_count": 1}}
            else:
                # Second run has no errors
                report = {"validation_summary": {"critical_errors_count": 0}}
            return AgentOutput(data=raw_test_df, metadata={"validation_report": report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        # Mock BusinessAnalyticsAgent
        async def mock_anal_execute(*args, **kwargs):
            return AgentOutput(data={}, metadata={"analytics_report": {}}, status="success", errors=[])
        monkeypatch.setattr(BusinessAnalyticsAgent, "execute", mock_anal_execute)

        # Mock ExecutiveIntelligenceAgent
        async def mock_exec_execute(*args, **kwargs):
            return AgentOutput(data={}, metadata={"executive_report": {}}, status="success", errors=[])
        monkeypatch.setattr(ExecutiveIntelligenceAgent, "execute", mock_exec_execute)

        # Mock CriticAgent
        async def mock_critic_execute(*args, **kwargs):
            return AgentOutput(data={"approval_status": "approved"}, metadata={"critic_report": {"approval_status": "approved"}}, status="success", errors=[])
        monkeypatch.setattr(CriticAgent, "execute", mock_critic_execute)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "success"
        assert final_state["retry_count"] == 1
        assert any("Critical validation errors detected" in err for err in final_state["errors"])
        assert call_count == 2  # Validation executed twice

    @pytest.mark.asyncio
    async def test_validation_failure_twice_halts_workflow(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock DataCleaningAgent
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        # Mock DataValidationAgent: returns critical errors every time
        mock_val_report = {"validation_summary": {"critical_errors_count": 3}}
        async def mock_val_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={"validation_report": mock_val_report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed_validation"
        assert final_state["retry_count"] == 1
        # It should halt, meaning Analytics and Executive nodes were not run
        assert final_state["analytics_report"] is None
        assert final_state["executive_report"] is None
        assert "Business Analytics Node" not in final_state["completed_steps"]

    @pytest.mark.asyncio
    async def test_node_exception_handling_clean(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        # Simulate exception during clean step execution
        async def mock_clean_exception(*args, **kwargs):
            raise RuntimeError("Cleaning error occurred!")
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_exception)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert any("Unexpected cleaning node error" in err for err in final_state["errors"])

    @pytest.mark.asyncio
    async def test_node_exception_handling_validation(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        # Simulate exception during validation execution
        async def mock_val_exception(*args, **kwargs):
            raise RuntimeError("Validation error occurred!")
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_exception)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert any("Unexpected validation node error" in err for err in final_state["errors"])

    @pytest.mark.asyncio
    async def test_node_exception_handling_analytics(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        mock_val_report = {"validation_summary": {"critical_errors_count": 0}}
        async def mock_val_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={"validation_report": mock_val_report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        # Simulate exception during analytics execution
        async def mock_anal_exception(*args, **kwargs):
            raise RuntimeError("Analytics error occurred!")
        monkeypatch.setattr(BusinessAnalyticsAgent, "execute", mock_anal_exception)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert any("Unexpected analytics node error" in err for err in final_state["errors"])

    @pytest.mark.asyncio
    async def test_node_exception_handling_executive(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        mock_val_report = {"validation_summary": {"critical_errors_count": 0}}
        async def mock_val_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={"validation_report": mock_val_report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        async def mock_anal_execute(*args, **kwargs):
            return AgentOutput(data={}, metadata={"analytics_report": {}}, status="success", errors=[])
        monkeypatch.setattr(BusinessAnalyticsAgent, "execute", mock_anal_execute)

        # Simulate exception during executive execution
        async def mock_exec_exception(*args, **kwargs):
            raise RuntimeError("Executive error occurred!")
        monkeypatch.setattr(ExecutiveIntelligenceAgent, "execute", mock_exec_exception)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert any("Unexpected executive node error" in err for err in final_state["errors"])

    @pytest.mark.asyncio
    async def test_agent_failed_output_clean(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock DataCleaningAgent to return status="failed"
        async def mock_clean_fail(*args, **kwargs):
            return AgentOutput(data=None, metadata={}, status="failed", errors=["Clean error log"])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_fail)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert "Clean error log" in final_state["errors"]

    @pytest.mark.asyncio
    async def test_agent_failed_output_validation(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        # Mock DataValidationAgent to return status="failed"
        async def mock_val_fail(*args, **kwargs):
            return AgentOutput(data=None, metadata={}, status="failed", errors=["Validation error log"])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_fail)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert "Validation error log" in final_state["errors"]

    @pytest.mark.asyncio
    async def test_agent_failed_output_analytics(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        mock_val_report = {"validation_summary": {"critical_errors_count": 0}}
        async def mock_val_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={"validation_report": mock_val_report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        # Mock BusinessAnalyticsAgent to return status="failed"
        async def mock_anal_fail(*args, **kwargs):
            return AgentOutput(data=None, metadata={}, status="failed", errors=["Analytics error log"])
        monkeypatch.setattr(BusinessAnalyticsAgent, "execute", mock_anal_fail)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert "Analytics error log" in final_state["errors"]

    @pytest.mark.asyncio
    async def test_agent_failed_output_executive(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        mock_val_report = {"validation_summary": {"critical_errors_count": 0}}
        async def mock_val_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={"validation_report": mock_val_report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        async def mock_anal_execute(*args, **kwargs):
            return AgentOutput(data={}, metadata={"analytics_report": {}}, status="success", errors=[])
        monkeypatch.setattr(BusinessAnalyticsAgent, "execute", mock_anal_execute)

        # Mock ExecutiveIntelligenceAgent to return status="failed"
        async def mock_exec_fail(*args, **kwargs):
            return AgentOutput(data=None, metadata={}, status="failed", errors=["Executive CBO error log"])
        monkeypatch.setattr(ExecutiveIntelligenceAgent, "execute", mock_exec_fail)

        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed"
        assert "Executive CBO error log" in final_state["errors"]

    @pytest.mark.asyncio
    async def test_analytics_node_missing_cleaned_data(self) -> None:
        from backend.workflows.business_workflow import analytics_node
        state: WorkflowState = {
            "uploaded_data": pd.DataFrame(),
            "cleaned_data": None,
            "validation_report": None,
            "analytics_report": None,
            "executive_report": None,
            "workflow_status": "started",
            "errors": [],
            "filename": "test.csv",
            "retry_count": 0,
            "current_step": "START",
            "completed_steps": [],
        }
        res = await analytics_node(state)
        assert res["workflow_status"] == "failed"
        assert "Analytics Node failed" in res["errors"][0]

    @pytest.mark.asyncio
    async def test_executive_node_missing_analytics_report(self) -> None:
        from backend.workflows.business_workflow import executive_node
        state: WorkflowState = {
            "uploaded_data": pd.DataFrame(),
            "cleaned_data": pd.DataFrame(),
            "validation_report": None,
            "analytics_report": None,
            "executive_report": None,
            "workflow_status": "started",
            "errors": [],
            "filename": "test.csv",
            "retry_count": 0,
            "current_step": "START",
            "completed_steps": [],
        }
        res = await executive_node(state)
        assert res["workflow_status"] == "failed"
        assert "Executive Node failed" in res["errors"][0]

    @pytest.mark.asyncio
    async def test_structural_validation_failure_bypasses_retry(self, raw_test_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock DataCleaningAgent to succeed
        async def mock_clean_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={}, status="success", errors=[])
        monkeypatch.setattr(DataCleaningAgent, "execute", mock_clean_execute)

        # Mock DataValidationAgent to return validation report with missing_business_concepts in failed rules
        mock_val_report = {
            "validation_summary": {
                "critical_errors_count": 1,
                "warnings_count": 0
            },
            "failed_rules": [
                {
                    "rule": "missing_business_concepts",
                    "description": "Checks if required concepts exist.",
                    "severity": "error",
                    "message": "Missing critical columns: 'date', 'product' or financial/quantity columns.",
                    "affected_records": 0
                }
            ]
        }
        async def mock_val_execute(*args, **kwargs):
            return AgentOutput(data=raw_test_df, metadata={"validation_report": mock_val_report}, status="success", errors=[])
        monkeypatch.setattr(DataValidationAgent, "execute", mock_val_execute)

        # Run business workflow
        final_state = await run_business_workflow(raw_test_df, "test_file.csv")

        # Assertions
        assert final_state["workflow_status"] == "failed_validation"
        assert final_state["retry_count"] == 0  # Retry bypassed
        assert any("lacks required business concepts" in err or "Missing critical columns" in err or "missing required columns" in err for err in final_state["errors"])
        # Workflow should not proceed to analytics or executive reports
        assert final_state["analytics_report"] is None
        assert final_state["executive_report"] is None
        assert "Business Analytics Node" not in final_state["completed_steps"]

