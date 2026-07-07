"""
Autonomous Business Intelligence Agent — FastAPI Server (n8n Integration Layer)
================================================================================

Exposes three HTTP endpoints that the n8n workflow automation platform calls:

  POST /api/health           — Liveness check
  POST /api/workflow/run     — Triggers the full multi-agent pipeline
  POST /api/report/generate  — Generates a PDF from the Executive Report
  POST /api/log/execution    — Records execution metadata to a JSON log file

Run with:
    uvicorn backend.api.server:app --host 0.0.0.0 --port 8000 --reload

Security:
    All mutating endpoints check the X-N8N-Secret header against the
    N8N_WEBHOOK_SECRET env variable. This is lightweight shared-secret auth
    suitable for a local/LAN deployment. Do NOT expose this server to the
    public internet without adding proper authentication.
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException, Request, status, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.api.schemas import (
    APIResponse,
    LogExecutionRequest,
    LogExecutionResult,
    ReportGenerateRequest,
    ReportGenerateResult,
    WorkflowRunRequest,
    WorkflowRunResult,
)
from backend.config.settings import settings
from backend.utils.logging_config import setup_logging
from backend.workflows.business_workflow import run_business_workflow
from backend.agents import ReportAgent, AgentInput

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Application Factory
# ─────────────────────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    setup_logging()
    settings.ensure_directories()

    application = FastAPI(
        title="Autonomous BI Agent — n8n Integration API",
        description=(
            "HTTP endpoints called by n8n to trigger the multi-agent "
            "business intelligence pipeline, generate PDF reports, and log execution."
        ),
        version="0.8.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Allow n8n (running on localhost or LAN) to call without CORS issues
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    return application


app = create_app()


# ─────────────────────────────────────────────────────────────────────────────
# Auth Helper
# ─────────────────────────────────────────────────────────────────────────────

def _verify_secret(request: Request) -> None:
    """Raise 403 if X-N8N-Secret header does not match configured secret.

    If N8N_WEBHOOK_SECRET is not set in .env, the check is skipped so that
    developers can test locally without configuring a secret.
    """
    expected = settings.N8N_WEBHOOK_SECRET
    if not expected:
        # Secret not configured — skip check (development mode)
        return

    provided = request.headers.get("X-N8N-Secret", "")
    if provided != expected:
        logger.warning("Rejected request: invalid X-N8N-Secret header")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing X-N8N-Secret header.",
        )


# Note: PDF generation logic is encapsulated within ReportAgent (backend/agents/report_agent.py).


# ─────────────────────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/health", response_model=APIResponse, tags=["System"])
async def health_check() -> APIResponse:
    """Liveness check — n8n calls this to confirm the Python server is up.

    No auth required. n8n's HTTP Request node can poll this on startup.
    """
    return APIResponse(
        success=True,
        data={
            "status": "ok",
            "environment": settings.APP_ENV,
            "version": "0.8.0",
            "server": "Autonomous BI Agent — n8n Integration API",
        },
    )


@app.post("/api/workflow/run", response_model=APIResponse, tags=["Pipeline"])
async def run_workflow(request: Request, file: UploadFile = File(...)) -> APIResponse:
    """Trigger the full multi-agent pipeline on an uploaded CSV/Excel file via multipart/form-data.

    The server accepts the raw file binary, parses it with Pandas, and runs the LangGraph
    multi-agent workflow:
        Cleaning → Validation → Analytics → Executive CBO → Critic

    Returns all pipeline outputs so n8n can pass them to subsequent nodes.
    """
    _verify_secret(request)
    filename = file.filename
    logger.info("n8n triggered workflow run for file: %s", filename)

    try:
        file_bytes = await file.read()
    except Exception as exc:
        logger.error("Failed to read uploaded file: %s", exc)
        return APIResponse(
            success=False,
            error=f"Failed to read file content: {exc}",
        )

    ext = Path(filename).suffix.lower()
    try:
        if ext == ".csv":
            df = pd.read_csv(io.BytesIO(file_bytes))
        elif ext in {".xlsx", ".xls"}:
            df = pd.read_excel(io.BytesIO(file_bytes))
        else:
            return APIResponse(
                success=False,
                error=f"Unsupported file type: {ext}. Accepted: .csv, .xlsx, .xls",
            )
    except Exception as exc:
        logger.error("Failed to parse uploaded file '%s': %s", filename, exc)
        return APIResponse(
            success=False,
            error=f"Failed to parse file: {exc}",
        )

    logger.info("File parsed: %d rows × %d columns", len(df), len(df.columns))

    # 2. Run the LangGraph workflow
    start_time = time.monotonic()
    try:
        final_state = await run_business_workflow(df, filename)
    except Exception as exc:
        logger.exception("Workflow execution raised an unexpected exception")
        return APIResponse(
            success=False,
            error=f"Workflow execution failed: {exc}",
        )
    elapsed = round(time.monotonic() - start_time, 2)

    workflow_status: str = final_state.get("workflow_status", "unknown")
    logger.info(
        "Workflow completed for '%s': status=%s elapsed=%.2fs",
        filename,
        workflow_status,
        elapsed,
    )

    result = WorkflowRunResult(
        filename=filename,
        workflow_status=workflow_status,
        analytics_report=final_state.get("analytics_report"),
        executive_report=final_state.get("executive_report"),
        critic_report=final_state.get("critic_report"),
        errors=final_state.get("errors", []),
        elapsed_seconds=elapsed,
    )

    return APIResponse(success=True, data=result.model_dump())


@app.post("/api/report/generate", response_model=APIResponse, tags=["Reports"])
async def generate_report(body: ReportGenerateRequest, request: Request) -> APIResponse:
    """Generate a PDF executive report and return it as base64.

    n8n extracts the executive_report from the previous 'Run Workflow' node
    and passes it here. The PDF is generated via ReportAgent, saved to reports/,
    and returned as base64 so n8n's Move Binary Data node can attach it to email.
    """
    _verify_secret(request)
    logger.info("n8n requested PDF generation for file: %s", body.filename)

    try:
        agent = ReportAgent()
        agent_input = AgentInput(
            data={
                "filename": body.filename,
                "executive_report": body.executive_report,
                "analytics_report": body.analytics_report,
            },
            metadata={"filename": body.filename},
        )
        result = await agent.execute(agent_input)
    except Exception as exc:
        logger.exception("ReportAgent execution failed: %s", exc)
        return APIResponse(
            success=False,
            error=f"ReportAgent failed: {exc}",
        )

    if result.status != "success" or not result.data:
        return APIResponse(
            success=False,
            error=f"ReportAgent failed to generate report: {result.errors}",
        )

    report_metadata = result.data
    report_filename = report_metadata["report_filename"]
    report_path = report_metadata["report_path"]

    # Read generated PDF and base64-encode it for n8n
    try:
        path_obj = Path(report_path)
        pdf_bytes = path_obj.read_bytes()
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")
        size_bytes = len(pdf_bytes)
    except Exception as exc:
        logger.error("Failed to read generated PDF '%s': %s", report_path, exc)
        return APIResponse(
            success=False,
            error=f"Failed to read generated PDF: {exc}",
        )

    logger.info("PDF generated via ReportAgent: %s (%d bytes)", report_filename, size_bytes)

    response_data = ReportGenerateResult(
        report_filename=report_filename,
        report_path=report_path,
        pdf_base64=pdf_base64,
        size_bytes=size_bytes,
    )
    return APIResponse(success=True, data=response_data.model_dump())


@app.post("/api/log/execution", response_model=APIResponse, tags=["System"])
async def log_execution(body: LogExecutionRequest, request: Request) -> APIResponse:
    """Append a structured execution log entry to backend/reports/execution_log.jsonl.

    n8n calls this as the final step of every workflow run so that execution
    history is preserved in a queryable newline-delimited JSON file.
    """
    _verify_secret(request)

    entry_id = str(uuid.uuid4())
    recorded_at = datetime.now(timezone.utc).isoformat()

    log_entry: dict[str, Any] = {
        "entry_id": entry_id,
        "recorded_at": recorded_at,
        "filename": body.filename,
        "workflow_status": body.workflow_status,
        "executive_health_score": body.executive_health_score,
        "critic_approval": body.critic_approval,
        "report_filename": body.report_filename,
        "errors": body.errors,
        "triggered_by": body.triggered_by,
    }

    log_file = settings.REPORT_DIR / "execution_log.jsonl"
    try:
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(log_entry) + "\n")
    except Exception as exc:
        logger.error("Failed to write execution log: %s", exc)
        return APIResponse(
            success=False,
            error=f"Failed to write execution log: {exc}",
        )

    logger.info("Execution log entry written: %s (status=%s)", entry_id, body.workflow_status)

    result = LogExecutionResult(
        log_file=str(log_file),
        entry_id=entry_id,
        recorded_at=recorded_at,
    )
    return APIResponse(success=True, data=result.model_dump())
