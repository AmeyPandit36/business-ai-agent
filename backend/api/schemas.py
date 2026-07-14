"""
Autonomous Business Intelligence Agent — API Request / Response Schemas
========================================================================

Pydantic models used by the FastAPI server that n8n calls.
All request bodies and all response envelopes are typed here.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field


# ─────────────────────────────────────────────────────────────────────────────
# Shared Envelope
# ─────────────────────────────────────────────────────────────────────────────

class APIResponse(BaseModel):
    """Standard response envelope for every endpoint.

    Mirrors the format documented in docs/04_API_Design.md so that
    n8n can use a consistent expression ``{{ $json.data }}`` in every node.
    """

    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


# ─────────────────────────────────────────────────────────────────────────────
# /api/workflow/run
# ─────────────────────────────────────────────────────────────────────────────

class WorkflowRunRequest(BaseModel):
    """Payload n8n sends to trigger the full multi-agent pipeline.

    The CSV / Excel file is base64-encoded so that n8n's HTTP Request node
    can attach it as a JSON body field without needing multipart upload.
    """

    filename: str = Field(
        description="Original filename, e.g. 'sales_2026.csv'"
    )
    file_base64: str = Field(
        description=(
            "Base64-encoded contents of the uploaded CSV or Excel file. "
            "n8n's 'Move Binary Data' node converts the file to base64 before "
            "this HTTP request is made."
        )
    )


class WorkflowRunResult(BaseModel):
    """All pipeline outputs returned to n8n after a successful run."""

    filename: str
    workflow_status: str
    validation_report: Optional[dict[str, Any]] = None
    analytics_report: Optional[dict[str, Any]] = None
    executive_report: Optional[dict[str, Any]] = None
    critic_report: Optional[dict[str, Any]] = None
    errors: list[str] = Field(default_factory=list)
    elapsed_seconds: float = 0.0
    run_id: Optional[str] = None



# ─────────────────────────────────────────────────────────────────────────────
# /api/report/generate
# ─────────────────────────────────────────────────────────────────────────────

class ReportGenerateRequest(BaseModel):
    """Payload n8n sends to request PDF generation.

    n8n extracts executive_report from the previous HTTP node's output
    using the expression ``{{ $node['Run Workflow'].json.data.executive_report }}``.
    """

    filename: str = Field(description="Filename used as the report title.")
    executive_report: dict[str, Any] = Field(
        description="ExecutiveReport dict from the workflow run endpoint."
    )
    analytics_report: Optional[dict[str, Any]] = Field(
        default=None,
        description="Optional analytics data to include a metrics appendix.",
    )


class ReportGenerateResult(BaseModel):
    """PDF generation result returned to n8n."""

    report_filename: str
    report_path: str
    pdf_base64: str = Field(
        description=(
            "Base64-encoded PDF bytes. n8n's 'Move Binary Data' node "
            "converts this back into a binary attachment for the email node."
        )
    )
    size_bytes: int


# ─────────────────────────────────────────────────────────────────────────────
# /api/log/execution
# ─────────────────────────────────────────────────────────────────────────────

class LogExecutionRequest(BaseModel):
    """Payload n8n sends at the end of the workflow to record the run."""

    filename: str
    workflow_status: str
    executive_health_score: Optional[int] = None
    critic_approval: Optional[str] = None
    report_filename: Optional[str] = None
    errors: list[str] = Field(default_factory=list)
    triggered_by: str = Field(default="n8n_manual_trigger")


class LogExecutionResult(BaseModel):
    """Logging confirmation returned to n8n."""

    log_file: str
    entry_id: str
    recorded_at: str


# ─────────────────────────────────────────────────────────────────────────────
# /api/runs/{run_id}/chat
# ─────────────────────────────────────────────────────────────────────────────

class RunChatRequest(BaseModel):
    """Payload sent by the React UI to ask a question about a run."""

    question: str = Field(description="The question to ask Gemini about the run details.")
    history: list[dict[str, str]] = Field(
        default_factory=list,
        description="Optional chat history: [{'role': 'user', 'content': '...'}, {'role': 'model', 'content': '...'}]"
    )


class RunChatResult(BaseModel):
    """The answer returned to the React UI."""

    answer: str


# ─────────────────────────────────────────────────────────────────────────────
# /api/workflow/daily-run
# ─────────────────────────────────────────────────────────────────────────────

class DailyRunRequest(BaseModel):
    """
    Optional overrides for the autonomous daily pipeline.

    n8n sends an empty JSON body {} for the scheduled run.
    A human operator can POST with a target_date for backfill / manual reruns.
    """

    target_date: Optional[date] = Field(
        default=None,
        description=(
            "Calendar date (YYYY-MM-DD, IST) to analyse. "
            "Defaults to yesterday when omitted."
        ),
    )
    min_rows: int = Field(
        default=10,
        ge=1,
        description=(
            "Minimum number of sale-item rows required before the pipeline runs. "
            "If fewer rows exist (e.g. store was closed), the run is skipped "
            "and a clear error is returned — no partial writes."
        ),
    )


class DailyRunResult(BaseModel):
    """
    Full result returned after a completed autonomous daily run.

    Contains every output the pipeline produces so that n8n and React
    can surface the complete picture without additional queries.
    """

    run_id: Optional[str] = Field(
        default=None,
        description="UUID of the persisted Run row. Null if the pipeline was skipped.",
    )
    filename: str = Field(description="Logical filename, e.g. 'daily_2026-07-12'.")
    workflow_status: str = Field(description="Final status of the LangGraph pipeline.")
    business_health_score: Optional[int] = Field(
        default=None,
        description="0-100 executive health score produced by ExecutiveIntelligenceAgent.",
    )
    quality_score: Optional[float] = Field(
        default=None,
        description="Data quality score from DataValidationAgent.",
    )
    critic_approval: Optional[str] = Field(
        default=None,
        description="'approved' | 'rejected' from CriticAgent.",
    )
    elapsed_seconds: float = Field(
        default=0.0,
        description="Wall-clock seconds the pipeline took to complete.",
    )
    date_range: dict[str, str] = Field(
        default_factory=dict,
        description="{'from': ISO datetime, 'to': ISO datetime} of the queried window.",
    )
    row_count: int = Field(
        default=0,
        description="Number of sale-item rows fetched from Supabase.",
    )
    errors: list[str] = Field(
        default_factory=list,
        description="Accumulated pipeline error messages.",
    )
    triggered_by: str = Field(
        default="n8n_schedule",
        description="'n8n_schedule' | 'manual' — origin of the run.",
    )
    pipeline_version: str = Field(
        default="2.0.0",
        description="Sprint version tag for run-history filtering.",
    )


# ─────────────────────────────────────────────────────────────────────────────
# /api/simulator/generate-day
# ─────────────────────────────────────────────────────────────────────────────

class SimulateDayRequest(BaseModel):
    """Payload to trigger daily business simulation."""

    target_date: Optional[str] = Field(
        default=None,
        description="Calendar date (YYYY-MM-DD) to simulate. Omit to auto-advance."
    )
    random_seed: Optional[int] = Field(
        default=None,
        description="Optional seed for deterministic reproducibility."
    )


class SimulateDayResult(BaseModel):
    """Transaction and operation statistics returned by the simulator."""

    target_date: str
    random_seed: Optional[int] = None
    is_weekend: bool
    weather_condition: str
    promotion_active: bool
    is_festival: bool
    festival_name: Optional[str] = None
    active_event: str

    customer_visits: int
    converted_sales: int
    conversion_rate: float
    total_sales_amount: float
    total_sales_items: int
    average_order_value: float

    shortages_occurred: int
    reorders_triggered: int
    total_restocked_items: int
    supplier_purchases_amount: float
    expenses_count: int
    expenses_amount: float
    rows_inserted: dict[str, int]
    already_simulated: Optional[bool] = Field(
        default=False,
        description="True if this business day had already been simulated and was skipped."
    )


# ─────────────────────────────────────────────────────────────────────────────
# /api/automation/history
# ─────────────────────────────────────────────────────────────────────────────

class AutomationHistoryEntry(BaseModel):
    """A single automation execution record from the automation_logs table."""

    id: str
    triggered_at: str
    completed_at: Optional[str] = None
    simulator_status: str  # success | already_simulated | failed | skipped
    pipeline_status: str   # success | skipped | failed
    duration_seconds: Optional[float] = None
    error_summary: Optional[str] = None
    run_id: Optional[str] = None
    correlation_id: Optional[str] = None
    workflow_version: str
    trigger_source: str    # manual | n8n | api | retry


class AutomationHistoryResult(BaseModel):
    """Response body for GET /api/automation/history."""

    entries: list[AutomationHistoryEntry]
    total_returned: int
    limit: int
