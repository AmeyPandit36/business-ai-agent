# =============================================================================
# Autonomous Business Intelligence Agent — Production Hardening Tests
# =============================================================================

from __future__ import annotations

import sys
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# ── SQLite dialect overrides for Postgres-specific column types ────────────────
# These decorators must be registered before any model import.

@compiles(JSONB, "sqlite")
def _jsonb_to_sqlite(type_, compiler, **kw):  # noqa: D401
    return "JSON"


@compiles(UUID, "sqlite")
def _uuid_to_sqlite(type_, compiler, **kw):  # noqa: D401
    return "CHAR(36)"


# ── Project root on sys.path ──────────────────────────────────────────────────
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# Now safe to import models
import backend.database.connection as connection
from backend.models import Base
from backend.models.tables import (
    Brand, Category, Customer, Employee, Expense,
    Inventory, Product, Purchase, Run, Sale, SaleItem, Supplier,
)
from backend.api.server import app
from backend.config.settings import settings

# ── Shared in-memory SQLite engine (StaticPool = single underlying connection) ─
# Using StaticPool ensures all sessions share the same in-memory database so
# that tables created in setup_test_database are visible to every subsequent
# session — including sessions created inside FastAPI route handlers during
# TestClient requests.
test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


# ── Schema + seed data (module-scoped, runs once) ─────────────────────────────
@pytest.fixture(scope="module", autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=test_engine)

    session = TestSessionLocal()
    try:
        session.add(Category(category_id=1, category_name="Beverages", description="Soft drinks"))
        session.add(Brand(brand_id=1, brand_name="BrandA"))
        session.add(Product(
            product_id=1, sku="SKU-001", product_name="Product A",
            category_id=1, brand_id=1, cost_price=10.00,
            selling_price=15.00, gst_rate=18.00, reorder_level=10,
        ))
        session.add(Employee(employee_id=1, employee_name="Employee A", role="Cashier", salary=1000.00))
        session.add(Customer(
            customer_id=1, customer_name="Customer A",
            email="cust@test.com", phone="123456", city="Mumbai",
        ))
        session.add(Supplier(supplier_id=1, supplier_name="Supplier A", phone="654321", city="Mumbai"))
        session.add(Inventory(inventory_id=1, product_id=1, stock_level=100))
        session.commit()
    finally:
        session.close()

    yield

    Base.metadata.drop_all(bind=test_engine)


# ── Per-test DB session patch ──────────────────────────────────────────────────
@pytest.fixture(autouse=True)
def patch_db_session(monkeypatch):
    """Redirect every get_session call to the shared in-memory SQLite engine."""

    @contextmanager
    def mock_get_session():
        session = TestSessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # Patch in every namespace that imports get_session directly
    monkeypatch.setattr(connection, "get_session", mock_get_session)
    monkeypatch.setattr("backend.simulator.business_simulator.get_session", mock_get_session)
    monkeypatch.setattr("backend.api.server.get_session", mock_get_session, raising=False)
    monkeypatch.setattr(connection, "check_connection", lambda: True)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Simulator Idempotency
# ─────────────────────────────────────────────────────────────────────────────

def test_simulator_idempotency():
    """Simulating the same day a second time must return already_simulated=True."""
    from backend.simulator.business_simulator import BusinessSimulator

    test_date_str = "2026-08-01"

    res1 = BusinessSimulator.run_simulation(target_date_str=test_date_str, random_seed=42)
    assert res1["already_simulated"] is False, "First run should execute simulation"
    assert res1["rows_inserted"]["sales"] > 0

    res2 = BusinessSimulator.run_simulation(target_date_str=test_date_str, random_seed=42)
    assert res2["already_simulated"] is True, "Second run must be skipped"
    assert res2["rows_inserted"]["sales"] == 0
    assert res2["total_sales_amount"] == res1["total_sales_amount"]


# ─────────────────────────────────────────────────────────────────────────────
# 2. Concurrent Idempotency
# ─────────────────────────────────────────────────────────────────────────────

def test_concurrent_idempotency():
    """Two back-to-back calls for the same date must not produce duplicates.

    True concurrent SQLite writes on a StaticPool connection are not feasible
    (single cursor limitation). Instead we verify the idempotency contract:
    the first call simulates the day; the second detects the existing data
    and returns already_simulated=True.
    """
    from backend.simulator.business_simulator import BusinessSimulator

    test_date_str = "2026-08-02"

    res1 = BusinessSimulator.run_simulation(target_date_str=test_date_str, random_seed=99)
    res2 = BusinessSimulator.run_simulation(target_date_str=test_date_str, random_seed=99)

    assert res1["already_simulated"] is False, "First call must run the simulation"
    assert res1["rows_inserted"]["sales"] > 0

    assert res2["already_simulated"] is True, "Second call must detect existing data"
    assert res2["rows_inserted"]["sales"] == 0
    assert res2["total_sales_amount"] == res1["total_sales_amount"]


# ─────────────────────────────────────────────────────────────────────────────
# 3. System Status Endpoint
# ─────────────────────────────────────────────────────────────────────────────

def test_system_status_endpoint(monkeypatch):
    """GET /api/system/status must return full structured health response."""
    # check_connection and get_supabase_client are resolved from server.py's module namespace
    monkeypatch.setattr("backend.api.server.check_connection", lambda: True)
    monkeypatch.setattr("backend.api.server.get_supabase_client", lambda: object())
    # Note: workflow status will be 'degraded' if GEMINI_API_KEY is not set in the test env.
    # That is acceptable — we only validate the response schema here.

    client = TestClient(app)
    response = client.get("/api/system/status")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    data = body["data"]

    assert data["database"]["status"] == "healthy"
    assert data["simulator"]["status"] == "healthy"
    assert data["workflow"]["status"] in ("healthy", "degraded")
    assert data["scheduler"]["status"] == "configured"
    assert "next_run" in data["scheduler"]
    assert "storage" in data
    assert data["backend_version"] == "1.0.0"
    assert data["workflow_version"] == "2.0.0"
    assert data["simulator_version"] == "1.0.0"


# ─────────────────────────────────────────────────────────────────────────────
# 4. Daily-Run Duplicate Prevention
# ─────────────────────────────────────────────────────────────────────────────

def test_daily_run_duplicate_prevention(monkeypatch):
    """POST /api/workflow/daily-run must skip the pipeline if a successful run already exists."""
    import pandas as pd
    from backend.services.daily_data_service import DailyFetchResult

    target_date_str = "2026-08-03"
    filename = f"daily_{target_date_str}"

    # Insert a successful run into the test DB
    with TestSessionLocal() as session:
        session.add(Run(
            filename=filename,
            workflow_status="success",
            business_health_score=88,
            quality_score=95.0,
            critic_approval="approved",
            elapsed_seconds=10.5,
            errors=[],
            analytics_report={"charts_data": {"daily_sales": {target_date_str: 1000.0}}},
            executive_report={"business_health_score": 88},
            critic_report={"approval_status": "approved"},
            validation_report={"quality_score": 95.0},
            cleaning_report={},
        ))
        session.commit()

    # Patch get_session in server.py's inline import namespace
    @contextmanager
    def mock_get_session():
        session = TestSessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    monkeypatch.setattr("backend.database.connection.get_session", mock_get_session)

    # Patch DailyDataService to return a mock fetch result
    mock_df = pd.DataFrame({
        "product": ["A"], "date": [target_date_str],
        "quantity": [1], "unit_price": [10.0],
        "discount": [0.0], "revenue": [10.0],
    })
    mock_fetch = DailyFetchResult(
        df=mock_df,
        target_date=date(2026, 8, 3),
        row_count=1,
        date_from=datetime(2026, 8, 3, 0, 0),
        date_to=datetime(2026, 8, 3, 23, 59),
        filename=filename,
    )
    monkeypatch.setattr("backend.api.server.DailyDataService.fetch", lambda *a, **kw: mock_fetch)

    # Track whether the pipeline was called (it should NOT be)
    called = []
    async def fake_workflow(df, fname):
        called.append(fname)
        return {}

    monkeypatch.setattr("backend.api.server.run_business_workflow", fake_workflow)

    # Bypass secret check
    object.__setattr__(settings, "N8N_WEBHOOK_SECRET", "")

    client = TestClient(app)
    response = client.post(
        "/api/workflow/daily-run",
        json={"target_date": target_date_str, "min_rows": 1},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert len(called) == 0, "Pipeline must NOT be called for a duplicate run"
    assert body["data"]["workflow_status"] == "success"
    assert body["data"]["business_health_score"] == 88


# ─────────────────────────────────────────────────────────────────────────────
# 5. Correlation ID Propagation
# ─────────────────────────────────────────────────────────────────────────────

def test_request_correlation_id_propagation():
    """Outgoing response must echo back the X-Correlation-Id sent in the request."""
    client = TestClient(app)
    corr_id = "test-correlation-abc123"
    response = client.get("/api/health", headers={"X-Correlation-Id": corr_id})
    assert response.status_code == 200
    assert response.headers.get("X-Correlation-Id") == corr_id
