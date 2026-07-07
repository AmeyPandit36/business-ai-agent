"""
Autonomous Business Intelligence Agent — API Request / Response Schemas
========================================================================

Pydantic models used by the FastAPI server that n8n calls.
All request bodies and all response envelopes are typed here.
"""

from __future__ import annotations

from datetime import datetime, timezone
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
    analytics_report: Optional[dict[str, Any]] = None
    executive_report: Optional[dict[str, Any]] = None
    critic_report: Optional[dict[str, Any]] = None
    errors: list[str] = Field(default_factory=list)
    elapsed_seconds: float = 0.0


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
