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
from typing import Any, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Request, status, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.api.schemas import (
    APIResponse,
    AutomationHistoryEntry,
    AutomationHistoryResult,
    DailyRunRequest,
    DailyRunResult,
    LogExecutionRequest,
    LogExecutionResult,
    ReportGenerateRequest,
    ReportGenerateResult,
    WorkflowRunRequest,
    WorkflowRunResult,
    RunChatRequest,
    RunChatResult,
    SimulateDayRequest,
    SimulateDayResult,
)
from sqlalchemy import func

from backend.config.settings import settings
from backend.database.connection import check_connection, get_session, get_supabase_client
from backend.models.tables import AutomationLog, Run, Sale
from backend.utils.logging_config import setup_logging
from backend.workflows.business_workflow import run_business_workflow
from backend.agents import ReportAgent, AgentInput
from backend.services.daily_data_service import DailyDataService, DailyDataServiceError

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
# Middleware
# ─────────────────────────────────────────────────────────────────────────────
from backend.utils.logging_config import correlation_id_var

@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    # Retrieve correlation ID from header or generate new UUID
    corr_id = request.headers.get("X-Correlation-Id", request.headers.get("x-correlation-id"))
    if not corr_id:
        corr_id = str(uuid.uuid4())
    
    token = correlation_id_var.set(corr_id)
    start_time = time.monotonic()
    
    # Log incoming request summary
    logger.info(
        "Incoming HTTP Request: method=%s path=%s query_params=%s client=%s",
        request.method,
        request.url.path,
        str(request.query_params),
        request.client.host if request.client else "unknown"
    )
    
    try:
        response = await call_next(request)
        duration = round(time.monotonic() - start_time, 4)
        response.headers["X-Correlation-Id"] = corr_id
        
        # Log outgoing response summary
        logger.info(
            "Outgoing HTTP Response: method=%s path=%s status=%d duration=%.4fs",
            request.method,
            request.url.path,
            response.status_code,
            duration
        )
        return response
    except Exception as exc:
        duration = round(time.monotonic() - start_time, 4)
        logger.error(
            "HTTP Request Error: method=%s path=%s error=%s duration=%.4fs",
            request.method,
            request.url.path,
            str(exc),
            duration,
            exc_info=True
        )
        raise
    finally:
        correlation_id_var.reset(token)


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


@app.get("/api/system/status", response_model=APIResponse, tags=["System"])
async def system_status() -> APIResponse:
    """Detailed health and status check endpoint for production monitoring."""
    from datetime import time, timedelta

    db_healthy = check_connection()
    db_status = "healthy" if db_healthy else "unhealthy"

    last_business_day = None
    last_run_iso = None
    
    if db_healthy:
        try:
            with get_session() as session:
                # Query last business day simulated
                max_dt = session.query(func.max(Sale.sale_date)).scalar()
                if max_dt:
                    last_business_day = max_dt.date().isoformat()
                
                # Query last run timestamp
                last_run_row = session.query(Run).order_by(Run.created_at.desc()).first()
                if last_run_row:
                    last_run_iso = last_run_row.created_at.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
        except Exception as exc:
            logger.warning("Failed to query DB status details: %s", exc)

    sim_status = "healthy" if db_healthy else "degraded"
    workflow_healthy = db_healthy and bool(settings.GEMINI_API_KEY)
    workflow_status_val = "healthy" if workflow_healthy else "degraded"
    
    supabase_client = get_supabase_client()
    storage_status = "healthy" if supabase_client is not None else "degraded"

    # Scheduler (Scheduled daily @ 06:00 IST)
    ist_tz = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist_tz)
    scheduled_today = datetime.combine(now_ist.date(), time(6, 0), tzinfo=ist_tz)
    if now_ist >= scheduled_today:
        next_run = scheduled_today + timedelta(days=1)
    else:
        next_run = scheduled_today
    
    status_data = {
        "database": {
            "status": db_status
        },
        "simulator": {
            "status": sim_status,
            "last_business_day": last_business_day
        },
        "workflow": {
            "status": workflow_status_val,
            "last_run": last_run_iso
        },
        "scheduler": {
            "status": "configured",
            "next_run": next_run.isoformat()
        },
        "storage": {
            "status": storage_status
        },
        "backend_version": "1.0.0",
        "workflow_version": "2.0.0",
        "simulator_version": "1.0.0"
    }

    return APIResponse(
        success=True,
        data=status_data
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
        validation_report=final_state.get("validation_report"),
        analytics_report=final_state.get("analytics_report"),
        executive_report=final_state.get("executive_report"),
        critic_report=final_state.get("critic_report"),
        errors=final_state.get("errors", []),
        elapsed_seconds=elapsed,
        run_id=final_state.get("run_id"),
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


@app.post("/api/runs/{run_id}/chat", response_model=APIResponse, tags=["AI"])
async def run_chat(run_id: str, body: RunChatRequest, request: Request) -> APIResponse:
    """RAG chat endpoint that lets users query the multi-agent reports of a specific run."""
    # React uses anon key or direct fetches without auth header by default if direct fetch.
    # To be safe, verify n8n secret only if header is present, or allow public requests if APP_ENV is development
    if settings.N8N_WEBHOOK_SECRET and request.headers.get("X-N8N-Secret"):
        _verify_secret(request)

    try:
        from backend.database.connection import get_session
        from backend.models.tables import Run
    except ImportError as e:
        return APIResponse(success=False, error=f"Database libraries not available: {e}")

    # 1. Fetch run record from database
    try:
        run_uuid = uuid.UUID(run_id)
    except ValueError:
        return APIResponse(success=False, error=f"Invalid UUID run ID: {run_id}")

    try:
        with get_session() as session:
            run = session.query(Run).filter(Run.id == run_uuid).first()
            if not run:
                return APIResponse(success=False, error=f"Run not found: {run_id}")
            
            # Serialize the context of all reports
            reports_context = {
                "filename": run.filename,
                "cleaning_report": run.cleaning_report or {},
                "validation_report": run.validation_report or {},
                "analytics_report": run.analytics_report or {},
                "executive_report": run.executive_report or {},
                "critic_report": run.critic_report or {},
            }
    except Exception as e:
        logger.exception("Failed to query run record")
        return APIResponse(success=False, error=f"Database query failed: {e}")

    # 2. Call Gemini model via genai client
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        return APIResponse(success=False, error="GEMINI_API_KEY is not configured on the backend server.")

    # Modern GenAI SDK client
    from google import genai
    context_str = json.dumps(reports_context, indent=2)
    system_prompt = (
        "You are a friendly business advisor helping a small shop owner understand their numbers.\n"
        "You have been given the following reports that were already generated by our analysis system.\n"
        "Answer the user's question using ONLY the provided report context. Do NOT make up numbers or analyze the raw CSV file.\n"
        "If the answer cannot be found in the reports, answer exactly: 'I cannot find that information in your current reports. Please run the analysis again with a more complete dataset.'\n"
        "Keep your answers short (2-4 sentences). Use plain English and specific numbers from the reports.\n\n"
        f"[REPORT DETAILS]:\n{context_str}"
    )

    contents = [system_prompt]
    # Reconstruct history if provided
    for msg in body.history:
        role = "User: " if msg.get("role") == "user" else "Advisor: "
        contents.append(f"{role}{msg.get('content', '')}")
    contents.append(f"User: {body.question}")

    try:
        client = genai.Client(api_key=api_key)
        # Using the same model name as in Streamlit UI ask_my_data endpoint
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents="\n".join(contents),
        )
        answer = response.text.strip()
    except Exception as exc:
        logger.exception("Gemini API call failed")
        return APIResponse(success=False, error=f"Gemini API failure: {exc}")

    return APIResponse(success=True, data=RunChatResult(answer=answer).model_dump())


# ─────────────────────────────────────────────────────────────────────────────
# /api/workflow/daily-run  (Sprint 2 — Autonomous Daily Automation)
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/api/workflow/daily-run", response_model=APIResponse, tags=["Automation"])
async def daily_run(body: DailyRunRequest, request: Request) -> APIResponse:
    """
    Autonomous daily pipeline — the single entry point for scheduled execution.

    Flow:
        1. Resolve target date (default: yesterday IST).
        2. Query Supabase → yesterday's sales as a flat DataFrame.
        3. Guard: skip if row_count < min_rows.
        4. Run the full LangGraph pipeline (reuses existing workflow unchanged).
        5. Persist Run + RunKpis to Supabase (handled inside business_workflow).
        6. Return structured DailyRunResult.

    n8n sends:   POST /api/workflow/daily-run   body: {}
    Manual run:  POST /api/workflow/daily-run   body: {"target_date": "2026-07-12"}
    """
    _verify_secret(request)

    # ── 1. Structured run-start log ───────────────────────────────────────────
    pipeline_version = "2.0.0"
    triggered_by = "n8n_schedule" if not body.target_date else "manual"
    started_at = datetime.now(timezone.utc)

    logger.info(
        "[DailyRun] ====== AUTONOMOUS DAILY RUN STARTED ====== "
        "triggered_by=%s pipeline_version=%s",
        triggered_by,
        pipeline_version,
    )

    # ── 2. Fetch data from Supabase ───────────────────────────────────────────
    try:
        fetch_result = DailyDataService.fetch(target_date=body.target_date)
    except DailyDataServiceError as exc:
        logger.error("[DailyRun] Data fetch failed: %s", exc)
        return APIResponse(
            success=False,
            error=f"Failed to fetch sales data from Supabase: {exc}",
        )

    target_date = fetch_result.target_date
    filename = fetch_result.filename
    row_count = fetch_result.row_count
    date_range = {
        "from": fetch_result.date_from.isoformat(),
        "to": fetch_result.date_to.isoformat(),
    }

    logger.info(
        "[DailyRun] date=%s rows=%d filename=%s",
        target_date,
        row_count,
        filename,
    )

    # ── 2.5 Check for duplicate successful runs (idempotency) ─────────────────
    target_date_str = target_date.isoformat()
    existing_run = None
    try:
        with get_session() as session:
            # Query all successful runs to check both filename and business date from report
            runs = session.query(Run).filter(Run.workflow_status == "success").all()
            for r in runs:
                # 1. Compatibility check
                if r.filename == filename:
                    existing_run = r
                    break
                # 2. Business date check in analytics_report -> charts_data -> daily_sales
                if r.analytics_report and isinstance(r.analytics_report, dict):
                    charts = r.analytics_report.get("charts_data", {})
                    daily_sales = charts.get("daily_sales", {})
                    if target_date_str in daily_sales:
                        existing_run = r
                        break
    except Exception as exc:
        logger.warning("[DailyRun] Failed to query existing runs for duplicate check: %s", exc)

    if existing_run:
        logger.info(
            "[DailyRun] Successful run already exists for business date %s (run_id=%s, filename=%s). Skipping workflow execution.",
            target_date_str,
            existing_run.id,
            existing_run.filename,
        )
        result = DailyRunResult(
            run_id=str(existing_run.id),
            filename=existing_run.filename,
            workflow_status=existing_run.workflow_status,
            business_health_score=existing_run.business_health_score,
            quality_score=float(existing_run.quality_score) if existing_run.quality_score is not None else None,
            critic_approval=existing_run.critic_approval,
            elapsed_seconds=float(existing_run.elapsed_seconds) if existing_run.elapsed_seconds is not None else 0.0,
            date_range=date_range,
            row_count=row_count,
            errors=[],
            triggered_by=triggered_by,
            pipeline_version=pipeline_version,
        )
        return APIResponse(success=True, data=result.model_dump())

    # ── 3. Min-rows guard (no partial writes) ─────────────────────────────────
    if row_count < body.min_rows:
        msg = (
            f"No sufficient sales data for {target_date}: "
            f"found {row_count} rows, minimum required is {body.min_rows}. "
            "Pipeline skipped — no data written."
        )
        logger.warning("[DailyRun] %s", msg)
        return APIResponse(success=False, error=msg)

    # ── 4. Run LangGraph pipeline (unchanged — reused as-is) ─────────────────
    start_time = time.monotonic()
    try:
        final_state = await run_business_workflow(fetch_result.df, filename)
    except Exception as exc:
        elapsed = round(time.monotonic() - start_time, 2)
        logger.exception(
            "[DailyRun] Pipeline raised unexpected exception after %.2fs: %s",
            elapsed,
            exc,
        )
        return APIResponse(
            success=False,
            error=f"Pipeline execution failed: {exc}",
        )

    elapsed = round(time.monotonic() - start_time, 2)
    completed_at = datetime.now(timezone.utc)

    # ── 5. Extract outputs ────────────────────────────────────────────────────
    workflow_status = final_state.get("workflow_status", "unknown")
    run_id = final_state.get("run_id")  # set by _persist_run_results inside workflow
    executive_report = final_state.get("executive_report") or {}
    critic_report = final_state.get("critic_report") or {}
    validation_report = final_state.get("validation_report") or {}
    errors = final_state.get("errors", [])

    business_health_score = executive_report.get("business_health_score")
    quality_score = validation_report.get("quality_score")
    critic_approval = critic_report.get("approval_status")

    # ── 6. Structured completion log ──────────────────────────────────────────
    logger.info(
        "[DailyRun] ====== AUTONOMOUS DAILY RUN COMPLETED ====== "
        "run_id=%s date=%s status=%s health=%s quality=%s "
        "critic=%s rows=%d elapsed=%.2fs started=%s completed=%s "
        "errors=%d pipeline_version=%s triggered_by=%s",
        run_id,
        target_date,
        workflow_status,
        business_health_score,
        quality_score,
        critic_approval,
        row_count,
        elapsed,
        started_at.isoformat(),
        completed_at.isoformat(),
        len(errors),
        pipeline_version,
        triggered_by,
    )

    if errors:
        logger.warning("[DailyRun] Pipeline errors: %s", errors)

    # ── 7. Return structured result ───────────────────────────────────────────
    result = DailyRunResult(
        run_id=run_id,
        filename=filename,
        workflow_status=workflow_status,
        business_health_score=business_health_score,
        quality_score=float(quality_score) if quality_score is not None else None,
        critic_approval=critic_approval,
        elapsed_seconds=elapsed,
        date_range=date_range,
        row_count=row_count,
        errors=errors,
        triggered_by=triggered_by,
        pipeline_version=pipeline_version,
    )

    # ── 8. Write operational automation log ───────────────────────────────────
    from backend.utils.logging_config import correlation_id_var
    _corr_id = correlation_id_var.get("-")
    _err_summary = "; ".join(str(e) for e in errors[:3]) if errors else None
    try:
        with get_session() as _log_session:
            _log_entry = AutomationLog(
                triggered_at=started_at,
                completed_at=completed_at,
                simulator_status="skipped",   # simulator not called in this path
                pipeline_status=workflow_status if workflow_status in ("success", "failed") else "failed",
                duration_seconds=round(elapsed, 3),
                error_summary=_err_summary,
                run_id=uuid.UUID(run_id) if run_id else None,
                correlation_id=_corr_id,
                workflow_version=pipeline_version,
                trigger_source=triggered_by if triggered_by in ("manual", "n8n", "api", "retry") else "api",
            )
            _log_session.add(_log_entry)
    except Exception as _log_exc:
        logger.warning("[DailyRun] Failed to write automation_log: %s", _log_exc)

    return APIResponse(success=True, data=result.model_dump())


# ─────────────────────────────────────────────────────────────────────────────
# /api/simulator/generate-day  (Sprint 3 — POS Simulator)
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/api/simulator/generate-day", response_model=APIResponse, tags=["Simulator"])
async def generate_day(body: SimulateDayRequest, request: Request) -> APIResponse:
    """
    Simulates a full retail business day:
        - Decoupled from automated triggers, run manually.
        - Generates footfall, sales transactions, supplier restocking, daily/monthly expenses.
        - Writes detailed daily audit logs to data/generated/simulation_logs/.
        - Entire run is wrapped in an atomic rollbackable transaction.
    """
    # Mutating endpoint secret verification
    _verify_secret(request)

    try:
        from backend.simulator.business_simulator import BusinessSimulator
        
        # Execute business day simulation
        sim_stats = BusinessSimulator.run_simulation(
            target_date_str=body.target_date,
            random_seed=body.random_seed
        )
        
        # Validate return using Pydantic schema
        validated_result = SimulateDayResult(**sim_stats)
        
        return APIResponse(
            success=True,
            data=validated_result.model_dump()
        )
        
    except Exception as exc:
        logger.exception("[Simulator API] Daily simulation run failed")
        return APIResponse(
            success=False,
            error=f"Simulation run failed: {exc}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# /api/automation/history  (Operational Monitoring)
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/automation/history", response_model=APIResponse, tags=["System"])
async def automation_history(
    limit: int = 30,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> APIResponse:
    """Retrieve recent automation execution history for operational monitoring.

    Query parameters:
      - limit: Maximum entries to return (default 30, max 200).
      - status: Filter by pipeline_status (success | skipped | failed).
      - from_date: ISO date string lower bound for triggered_at (YYYY-MM-DD).
      - to_date: ISO date string upper bound for triggered_at (YYYY-MM-DD).
    """
    from backend.models.tables import AutomationLog as _AutomationLog
    from sqlalchemy import desc as _desc

    limit = min(max(1, limit), 200)

    try:
        with get_session() as session:
            query = session.query(_AutomationLog)

            # --- Optional filters (designed for easy extension) ---
            if status:
                query = query.filter(_AutomationLog.pipeline_status == status)
            if from_date:
                try:
                    _from = datetime.fromisoformat(from_date).replace(tzinfo=timezone.utc)
                    query = query.filter(_AutomationLog.triggered_at >= _from)
                except ValueError:
                    return APIResponse(success=False, error=f"Invalid from_date: {from_date}. Use YYYY-MM-DD.")
            if to_date:
                try:
                    _to = datetime.fromisoformat(to_date).replace(tzinfo=timezone.utc)
                    query = query.filter(_AutomationLog.triggered_at <= _to)
                except ValueError:
                    return APIResponse(success=False, error=f"Invalid to_date: {to_date}. Use YYYY-MM-DD.")

            rows = query.order_by(_desc(_AutomationLog.triggered_at)).limit(limit).all()

        entries = [
            AutomationHistoryEntry(
                id=str(r.id),
                triggered_at=r.triggered_at.isoformat() if r.triggered_at else "",
                completed_at=r.completed_at.isoformat() if r.completed_at else None,
                simulator_status=r.simulator_status,
                pipeline_status=r.pipeline_status,
                duration_seconds=float(r.duration_seconds) if r.duration_seconds is not None else None,
                error_summary=r.error_summary,
                run_id=str(r.run_id) if r.run_id else None,
                correlation_id=r.correlation_id,
                workflow_version=r.workflow_version,
                trigger_source=r.trigger_source,
            )
            for r in rows
        ]

        result = AutomationHistoryResult(
            entries=entries,
            total_returned=len(entries),
            limit=limit,
        )
        return APIResponse(success=True, data=result.model_dump())

    except Exception as exc:
        logger.exception("[AutomationHistory] Query failed")
        return APIResponse(success=False, error=f"Failed to retrieve automation history: {exc}")
