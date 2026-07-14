"""
Autonomous Business Intelligence Agent — LangGraph Orchestrator Workflow
========================================================================

Orchestrates the entire multi-agent data pipeline using LangGraph:
1. Cleaning Node (DataCleaningAgent)
2. Validation Node (DataValidationAgent)
3. Decision Router (Retries cleaning once on critical errors, otherwise proceeds or ends)
4. Business Analytics Node (BusinessAnalyticsAgent)
5. Executive Intelligence Node (ExecutiveIntelligenceAgent)
"""

from __future__ import annotations

import logging
from typing import Any, Optional, TypedDict

import pandas as pd
from langgraph.graph import END, START, StateGraph

from backend.agents.base_agent import AgentInput
from backend.agents.business_analytics_agent import BusinessAnalyticsAgent
from backend.agents.data_cleaning_agent import DataCleaningAgent
from backend.agents.data_validation_agent import DataValidationAgent
from backend.agents.executive_intelligence_agent import ExecutiveIntelligenceAgent
from backend.agents.critic_agent import CriticAgent

logger = logging.getLogger(__name__)


class WorkflowState(TypedDict):
    """LangGraph State representation containing all pipeline datasets and metadata."""

    uploaded_data: pd.DataFrame
    cleaned_data: Optional[pd.DataFrame]
    cleaning_report: Optional[dict[str, Any]]
    validation_report: Optional[dict[str, Any]]
    analytics_report: Optional[dict[str, Any]]
    executive_report: Optional[dict[str, Any]]
    critic_report: Optional[dict[str, Any]]
    workflow_status: str
    errors: list[str]
    filename: str
    retry_count: int
    executive_retry_count: int
    current_step: str
    completed_steps: list[str]


async def clean_node(state: WorkflowState) -> WorkflowState:
    """Run Data Cleaning Agent node on uploaded data."""
    logger.info("Starting Cleaning Node...")
    state["current_step"] = "Cleaning Node"
    state["workflow_status"] = "cleaning"

    try:
        agent = DataCleaningAgent()
        agent_input = AgentInput(data=state["uploaded_data"], metadata={"filename": state["filename"]})
        result = await agent.execute(agent_input)

        if result.status == "success" and result.data is not None:
            state["cleaned_data"] = result.data
            state["cleaning_report"] = result.metadata.get("cleaning_report")
            state["completed_steps"] = list(state["completed_steps"]) + ["Cleaning Node"]
            logger.info("Cleaning Node completed successfully.")
        else:
            state["workflow_status"] = "failed"
            state["errors"] = list(state["errors"]) + result.errors
            logger.error("Cleaning Node execution failed: %s", result.errors)
    except Exception as exc:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + [f"Unexpected cleaning node error: {exc}"]
        logger.exception("Error in clean_node execution")

    return state


async def validation_node(state: WorkflowState) -> WorkflowState:
    """Run Data Validation Agent node on cleaned data."""
    logger.info("Starting Validation Node...")
    state["current_step"] = "Validation Node"
    state["workflow_status"] = "validating"

    if state["cleaned_data"] is None:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + ["Validation Node failed: cleaned_data is missing."]
        logger.error("Validation Node failed: cleaned_data is None.")
        return state

    try:
        agent = DataValidationAgent()
        agent_input = AgentInput(data=state["cleaned_data"], metadata={"filename": state["filename"]})
        result = await agent.execute(agent_input)

        if result.status == "success" and result.metadata is not None:
            report = result.metadata.get("validation_report", {})
            state["validation_report"] = report
            state["completed_steps"] = list(state["completed_steps"]) + ["Validation Node"]
            logger.info("Validation Node completed successfully.")

            # Evaluate critical errors here to update retry status in state
            critical_errors = report.get("validation_summary", {}).get("critical_errors_count", 0)
            if critical_errors > 0:
                # Check if any of the failures are structural (missing columns).
                # Cleaning cannot add missing columns — retrying would always produce the same
                # validation failure. Detect this early and halt immediately instead of
                # wasting a retry cycle.
                failed_rule_names = {r.get("rule") for r in report.get("failed_rules", [])}
                has_structural_failure = "missing_business_concepts" in failed_rule_names

                if has_structural_failure:
                    # Skip retry: cleaning cannot fix absent columns.
                    state["workflow_status"] = "failed_validation"
                    state["errors"] = list(state["errors"]) + [
                        "Dataset is missing required columns ('date', 'product', and a revenue/quantity column). "
                        "This file is not a retail sales dataset compatible with the BI pipeline. "
                        "Please upload a transactional sales file."
                    ]
                    logger.error(
                        "Validation halted: dataset lacks required business concepts. "
                        "Cleaning retry skipped — cleaning cannot create missing columns."
                    )
                elif state["retry_count"] < 1:
                    state["retry_count"] += 1
                    state["workflow_status"] = "retrying_cleaning"
                    state["errors"] = list(state["errors"]) + [
                        f"Critical validation errors detected: {critical_errors}. Retrying cleaning once."
                    ]
                    logger.warning("Validation failed with %d critical errors. Retry scheduled.", critical_errors)
                else:
                    state["workflow_status"] = "failed_validation"
                    state["errors"] = list(state["errors"]) + [
                        f"Critical validation errors detected: {critical_errors} after cleaning retry."
                    ]
                    logger.error("Validation failed with %d critical errors after retry. Halted.", critical_errors)
        else:
            state["workflow_status"] = "failed"
            state["errors"] = list(state["errors"]) + result.errors
            logger.error("Validation Node execution failed: %s", result.errors)
    except Exception as exc:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + [f"Unexpected validation node error: {exc}"]
        logger.exception("Error in validation_node execution")

    return state


def decide_next_node(state: WorkflowState) -> str:
    """Check validation status and decide routing."""
    logger.info("Routing decision check...")

    status = state.get("workflow_status", "")
    if status == "failed" or status == "failed_validation":
        logger.warning("Pipeline validation failed or encountered error. Routing to END.")
        return "end"

    if status == "retrying_cleaning":
        logger.warning("Routing back to clean_node for retry.")
        return "clean_node"

    logger.info("Validation checks passed. Routing to Business Analytics Node.")
    return "analytics_node"


async def analytics_node(state: WorkflowState) -> WorkflowState:
    """Run Business Analytics Agent node on validated cleaned data."""
    logger.info("Starting Business Analytics Node...")
    state["current_step"] = "Business Analytics Node"
    state["workflow_status"] = "analyzing"

    if state["cleaned_data"] is None:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + ["Analytics Node failed: cleaned_data is missing."]
        logger.error("Analytics Node failed: cleaned_data is None.")
        return state

    try:
        agent = BusinessAnalyticsAgent()
        agent_input = AgentInput(data=state["cleaned_data"], metadata={"filename": state["filename"]})
        result = await agent.execute(agent_input)

        if result.status == "success" and result.metadata is not None:
            state["analytics_report"] = result.metadata.get("analytics_report")
            state["completed_steps"] = list(state["completed_steps"]) + ["Business Analytics Node"]
            logger.info("Business Analytics Node completed successfully.")
        else:
            state["workflow_status"] = "failed"
            state["errors"] = list(state["errors"]) + result.errors
            logger.error("Business Analytics Node execution failed: %s", result.errors)
    except Exception as exc:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + [f"Unexpected analytics node error: {exc}"]
        logger.exception("Error in analytics_node execution")

    return state


async def executive_node(state: WorkflowState) -> WorkflowState:
    """Run Executive Intelligence Agent node on computed analytics data."""
    logger.info("Starting Executive Intelligence Node...")
    state["current_step"] = "Executive Intelligence Node"
    state["workflow_status"] = "advising"

    if state["analytics_report"] is None:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + ["Executive Node failed: analytics_report is missing."]
        logger.error("Executive Node failed: analytics_report is None.")
        return state

    try:
        agent = ExecutiveIntelligenceAgent()
        agent_input = AgentInput(data=state["analytics_report"], metadata={"filename": state["filename"]})
        result = await agent.execute(agent_input)

        if result.status == "success" and result.metadata is not None:
            state["executive_report"] = result.metadata.get("executive_report")
            state["completed_steps"] = list(state["completed_steps"]) + ["Executive Intelligence Node"]
            state["workflow_status"] = "advising_complete"
            logger.info("Executive Intelligence Node completed successfully.")
        else:
            state["workflow_status"] = "failed"
            state["errors"] = list(state["errors"]) + result.errors
            logger.error("Executive Intelligence Node execution failed: %s", result.errors)
    except Exception as exc:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + [f"Unexpected executive node error: {exc}"]
        logger.exception("Error in executive_node execution")

    return state


async def critic_node(state: WorkflowState) -> WorkflowState:
    """Run Critic Agent node to review executive report against analytics report."""
    logger.info("Starting Critic Node...")
    state["current_step"] = "Critic Node"
    state["workflow_status"] = "critiquing"

    if state["analytics_report"] is None or state["executive_report"] is None:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + ["Critic Node failed: analytics_report or executive_report is missing."]
        logger.error("Critic Node failed: missing reports.")
        return state

    try:
        agent = CriticAgent()
        agent_input = AgentInput(
            data={
                "analytics_report": state["analytics_report"],
                "executive_report": state["executive_report"],
            },
            metadata={"filename": state["filename"]},
        )
        result = await agent.execute(agent_input)

        if result.status == "success" and result.metadata is not None:
            report = result.metadata.get("critic_report", {})
            state["critic_report"] = report
            state["completed_steps"] = list(state["completed_steps"]) + ["Critic Node"]
            logger.info("Critic Node completed successfully.")

            approval = report.get("approval_status", "approved").strip().lower()
            if approval == "rejected":
                if state["executive_retry_count"] < 1:
                    state["executive_retry_count"] += 1
                    state["workflow_status"] = "retrying_executive"
                    state["errors"] = list(state["errors"]) + [
                        "Executive Report rejected by Critic. Retrying executive advice generation once."
                    ]
                    logger.warning("Executive report rejected by Critic. Scheduling retry count: 1.")
                else:
                    state["workflow_status"] = "success"  # Accept on second try to avoid infinite loop
                    logger.warning("Executive report rejected by Critic again. Halted retry. Proceeding.")
            else:
                state["workflow_status"] = "success"
        else:
            state["workflow_status"] = "failed"
            state["errors"] = list(state["errors"]) + result.errors
            logger.error("Critic Node execution failed: %s", result.errors)
    except Exception as exc:
        state["workflow_status"] = "failed"
        state["errors"] = list(state["errors"]) + [f"Unexpected critic node error: {exc}"]
        logger.exception("Error in critic_node execution")

    return state


def decide_critic_next_node(state: WorkflowState) -> str:
    """Check critic status and decide routing."""
    logger.info("Critic routing decision check...")

    status = state.get("workflow_status", "")
    if status == "failed":
        logger.warning("Pipeline critic failed or encountered error. Routing to END.")
        return "end"

    if status == "retrying_executive":
        logger.warning("Routing back to executive_node for rewrite.")
        return "executive_node"

    logger.info("Executive Report approved by Critic or retry limit reached. Routing to END.")
    return "end"


# ─────────────────────────────────────────────────────────────────────────────
# Graph Scaffolding Compilation
# ─────────────────────────────────────────────────────────────────────────────

workflow = StateGraph(WorkflowState)

# Add Nodes
workflow.add_node("clean_node", clean_node)
workflow.add_node("validation_node", validation_node)
workflow.add_node("analytics_node", analytics_node)
workflow.add_node("executive_node", executive_node)
workflow.add_node("critic_node", critic_node)

# Set Entry Point
workflow.add_edge(START, "clean_node")

# Standard Linear Edge
workflow.add_edge("clean_node", "validation_node")

# Conditional Router (Cleaning Retry)
workflow.add_conditional_edges(
    "validation_node",
    decide_next_node,
    {
        "clean_node": "clean_node",
        "analytics_node": "analytics_node",
        "end": END,
    },
)

# Linear flow forward
workflow.add_edge("analytics_node", "executive_node")
workflow.add_edge("executive_node", "critic_node")

# Conditional Router (Critic Rewrite Loop)
workflow.add_conditional_edges(
    "critic_node",
    decide_critic_next_node,
    {
        "executive_node": "executive_node",
        "end": END,
    },
)

# Compile LangGraph
compiled_graph = workflow.compile()


async def run_business_workflow(raw_df: pd.DataFrame, filename: str) -> dict[str, Any]:
    """Execute the complete multi-agent BI workflow on raw transactional data.

    Args:
        raw_df:   Raw DataFrame uploaded by the business owner.
        filename: Name of the uploaded file.

    Returns:
        WorkflowState dict representing the final state output.
    """
    logger.info("Initializing multi-agent business workflow execution for: %s", filename)
    initial_state: WorkflowState = {
        "uploaded_data": raw_df,
        "cleaned_data": None,
        "cleaning_report": None,
        "validation_report": None,
        "analytics_report": None,
        "executive_report": None,
        "critic_report": None,
        "workflow_status": "started",
        "errors": [],
        "filename": filename,
        "retry_count": 0,
        "executive_retry_count": 0,
        "current_step": "START",
        "completed_steps": [],
    }

    import time
    start_time = time.monotonic()
    final_state = await compiled_graph.ainvoke(initial_state)
    elapsed = round(time.monotonic() - start_time, 2)

    # Persist run results to Supabase for cross-run memory
    _persist_run_results(final_state, elapsed)

    return final_state


def _persist_run_results(state: dict[str, Any], elapsed_seconds: float) -> None:
    """Write a runs row and corresponding run_kpis rows to the database.

    This is a best-effort operation — if the database is unreachable or
    credentials are missing, it logs a warning and returns silently so
    the pipeline result is still returned to the caller.
    """
    try:
        from backend.database.connection import get_session
        from backend.models.tables import Run, RunKpi
    except ImportError:
        logger.warning("Cannot import database models — skipping run persistence.")
        return

    # Extract scores from reports
    executive_report = state.get("executive_report") or {}
    critic_report = state.get("critic_report") or {}
    analytics_report = state.get("analytics_report") or {}
    validation_report = state.get("validation_report") or {}
    cleaning_report = state.get("cleaning_report") or {}

    health_score = executive_report.get("business_health_score")
    quality_score = validation_report.get("quality_score")
    critic_approval = critic_report.get("approval_status")

    try:
        with get_session() as session:
            run = Run(
                filename=state.get("filename", "unknown"),
                workflow_status=state.get("workflow_status", "unknown"),
                business_health_score=health_score,
                quality_score=quality_score,
                critic_approval=critic_approval,
                elapsed_seconds=elapsed_seconds,
                errors=state.get("errors", []),
                analytics_report=state.get("analytics_report"),
                executive_report=state.get("executive_report"),
                critic_report=state.get("critic_report"),
                validation_report=state.get("validation_report"),
                cleaning_report=state.get("cleaning_report"),
            )
            session.add(run)
            session.flush()  # Get the run.id before inserting KPIs
            state["run_id"] = str(run.id)

            # Extract KPIs from analytics_report
            kpis = analytics_report.get("kpis", {})
            for kpi_name, kpi_value in kpis.items():
                if isinstance(kpi_value, (int, float)):
                    run_kpi = RunKpi(
                        run_id=run.id,
                        kpi_name=kpi_name,
                        kpi_value=kpi_value,
                    )
                    session.add(run_kpi)

            # session.commit() is called automatically by get_session context manager

        logger.info(
            "Persisted workflow run to database: filename=%s status=%s health=%s",
            state.get("filename"),
            state.get("workflow_status"),
            health_score,
        )
    except Exception:
        logger.warning(
            "Failed to persist run results to database (non-fatal). "
            "The pipeline result is still available in memory.",
            exc_info=True,
        )

