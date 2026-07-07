"""
test_api_server — Unit tests for the FastAPI n8n integration server.
======================================================================

Tests cover:
    - GET /api/health
    - POST /api/workflow/run
    - POST /api/report/generate
    - POST /api/log/execution
    - X-N8N-Secret authentication validation
"""

from __future__ import annotations

import base64
import sys
from pathlib import Path
from typing import Any

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pytest
from fastapi.testclient import TestClient
from contextlib import contextmanager

from backend.api.server import app
from backend.config.settings import settings
from backend.agents.base_agent import AgentOutput
from backend.workflows.business_workflow import run_business_workflow


@contextmanager
def patch_webhook_secret(value: str):
    """Context manager to temporarily override the frozen settings N8N_WEBHOOK_SECRET."""
    original = settings.N8N_WEBHOOK_SECRET
    object.__setattr__(settings, "N8N_WEBHOOK_SECRET", value)
    try:
        yield
    finally:
        object.__setattr__(settings, "N8N_WEBHOOK_SECRET", original)


@pytest.fixture
def client() -> TestClient:
    """Fixture returning a FastAPI test client."""
    return TestClient(app)


def test_health_endpoint(client: TestClient) -> None:
    """Verify health endpoint is accessible without authentication."""
    response = client.get("/api/health")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["success"] is True
    assert json_data["data"]["status"] == "ok"


def test_unauthorized_endpoints(client: TestClient) -> None:
    """Verify that protected endpoints enforce basic webhook secret headers."""
    # Force a token check
    with patch_webhook_secret("super_secret_token"):
        # Workflow Endpoint
        res_wf = client.post("/api/workflow/run", files={"file": ("test.csv", b"contents")})
        assert res_wf.status_code == 403

        # Generate Report Endpoint
        res_gen = client.post("/api/report/generate", json={"filename": "test.csv", "executive_report": {}})
        assert res_gen.status_code == 403

        # Log Execution Endpoint
        res_log = client.post("/api/log/execution", json={"filename": "test.csv", "workflow_status": "success"})
        assert res_log.status_code == 403


@pytest.mark.asyncio
async def test_run_workflow_endpoint(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify workflow execution endpoint logic."""
    with patch_webhook_secret("test_secret"):
        # Mock business workflow run
        async def mock_run_business_workflow(df, filename):
            return {
                "workflow_status": "success",
                "analytics_report": {"kpis": {"total_revenue": 100.0}},
                "executive_report": {"business_health_score": 90},
                "critic_report": {"approval_status": "approved"},
                "errors": [],
            }

        monkeypatch.setattr("backend.api.server.run_business_workflow", mock_run_business_workflow)

        # Encode mock CSV
        file_content = "InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,CustomerID,Country\n1,A,Item,1,2026-01-01,10.0,12345,UK\n"
        b64_content = base64.b64encode(file_content.encode("utf-8")).decode("utf-8")

        headers = {"X-N8N-Secret": "test_secret"}
        response = client.post(
            "/api/workflow/run",
            files={"file": ("test.csv", file_content.encode("utf-8"))},
            headers=headers,
        )

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["success"] is True
        assert json_data["data"]["workflow_status"] == "success"
        assert json_data["data"]["executive_report"]["business_health_score"] == 90


@pytest.mark.asyncio
async def test_generate_report_endpoint(client: TestClient) -> None:
    """Verify report PDF generator endpoint returns base64 string."""
    with patch_webhook_secret("test_secret"):
        headers = {"X-N8N-Secret": "test_secret"}
        response = client.post(
            "/api/report/generate",
            json={
                "filename": "test.csv",
                "executive_report": {"business_health_score": 85, "confidence_score": 90},
                "analytics_report": {"kpis": {"total_revenue": 100.0}},
            },
            headers=headers,
        )

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["success"] is True
        assert "pdf_base64" in json_data["data"]
        assert json_data["data"]["size_bytes"] > 0

        # Clean up generated test PDF from settings.REPORT_DIR
        generated_path = Path(json_data["data"]["report_path"])
        if generated_path.exists():
            generated_path.unlink()


def test_log_execution_endpoint(client: TestClient) -> None:
    """Verify log execution endpoint registers structured entry."""
    with patch_webhook_secret("test_secret"):
        headers = {"X-N8N-Secret": "test_secret"}
        response = client.post(
            "/api/log/execution",
            json={
                "filename": "test.csv",
                "workflow_status": "success",
                "executive_health_score": 85,
                "critic_approval": "approved",
                "report_filename": "test_report.pdf",
                "errors": [],
            },
            headers=headers,
        )

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["success"] is True
        assert "entry_id" in json_data["data"]

        # Clean up test log entries from settings.REPORT_DIR
        log_file = Path(json_data["data"]["log_file"])
        if log_file.exists():
            log_file.unlink()
