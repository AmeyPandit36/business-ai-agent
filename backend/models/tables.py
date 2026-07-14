"""
backend.models.tables — SQLAlchemy ORM Table Definitions
==========================================================

Complete ORM model definitions matching the Supabase PostgreSQL schema.
All models use SQLAlchemy 2.0 ``mapped_column()`` syntax.

Tables:
    Lookup:       Category, Brand
    Entity:       Product, Customer, Employee, Supplier
    Operational:  Inventory, Sale, SaleItem, Purchase, Expense
    Cross-Run:    Run, RunKpi
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from backend.models import Base


# ── 1. LOOKUP TABLES ─────────────────────────────────────────────────────────


class Category(Base):
    """Product category lookup table."""

    __tablename__ = "categories"

    category_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    category_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Brand(Base):
    """Product brand lookup table."""

    __tablename__ = "brands"

    brand_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    brand_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    products: Mapped[list["Product"]] = relationship(back_populates="brand")


# ── 2. CORE ENTITY TABLES ───────────────────────────────────────────────────


class Product(Base):
    """Product master table."""

    __tablename__ = "products"

    product_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    sku: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    product_name: Mapped[str] = mapped_column(String(150), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.category_id", ondelete="RESTRICT"), nullable=False
    )
    brand_id: Mapped[int] = mapped_column(
        ForeignKey("brands.brand_id", ondelete="RESTRICT"), nullable=False
    )
    cost_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    selling_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    gst_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("18.00")
    )
    reorder_level: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    category: Mapped["Category"] = relationship(back_populates="products")
    brand: Mapped["Brand"] = relationship(back_populates="products")
    inventory: Mapped[Optional["Inventory"]] = relationship(back_populates="product")
    sale_items: Mapped[list["SaleItem"]] = relationship(back_populates="product")
    purchases: Mapped[list["Purchase"]] = relationship(back_populates="product")


class Customer(Base):
    """Customer entity table."""

    __tablename__ = "customers"

    customer_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    customer_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(100), unique=True, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(15), unique=True, nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, default="Mumbai")
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    sales: Mapped[list["Sale"]] = relationship(back_populates="customer")


class Employee(Base):
    """Employee entity table."""

    __tablename__ = "employees"

    employee_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    employee_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(15), unique=True, nullable=True)
    salary: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    sales: Mapped[list["Sale"]] = relationship(back_populates="employee")


class Supplier(Base):
    """Supplier entity table."""

    __tablename__ = "suppliers"

    supplier_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    supplier_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(15), unique=True, nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, default="Mumbai")
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    purchases: Mapped[list["Purchase"]] = relationship(back_populates="supplier")


# ── 3. OPERATIONAL & TRANSACTIONAL TABLES ────────────────────────────────────


class Inventory(Base):
    """Inventory stock levels per product."""

    __tablename__ = "inventory"

    inventory_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", ondelete="CASCADE"),
        unique=True, nullable=False,
    )
    stock_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_restocked_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    product: Mapped["Product"] = relationship(back_populates="inventory")


class Sale(Base):
    """Sales transaction header."""

    __tablename__ = "sales"

    sale_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    invoice_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id", ondelete="RESTRICT"), nullable=False
    )
    employee_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("employees.employee_id", ondelete="SET NULL"), nullable=True
    )
    sale_date: Mapped[datetime] = mapped_column(
        nullable=False, default=func.now(), server_default=func.now()
    )
    payment_method: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    customer: Mapped["Customer"] = relationship(back_populates="sales")
    employee: Mapped[Optional["Employee"]] = relationship(back_populates="sales")
    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale", cascade="all, delete-orphan"
    )


class SaleItem(Base):
    """Individual line items within a sale."""

    __tablename__ = "sale_items"

    sale_item_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    sale_id: Mapped[int] = mapped_column(
        ForeignKey("sales.sale_id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    gst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    sale: Mapped["Sale"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(back_populates="sale_items")


class Purchase(Base):
    """Purchase order from suppliers."""

    __tablename__ = "purchases"

    purchase_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id", ondelete="RESTRICT"), nullable=False
    )
    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.supplier_id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    purchase_date: Mapped[datetime] = mapped_column(
        nullable=False, default=func.now(), server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    product: Mapped["Product"] = relationship(back_populates="purchases")
    supplier: Mapped["Supplier"] = relationship(back_populates="purchases")


class Expense(Base):
    """Operating expenses."""

    __tablename__ = "expenses"

    expense_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )


# ── 4. CROSS-RUN MEMORY TABLES ──────────────────────────────────────────────


class Run(Base):
    """Records each workflow execution for cross-run comparison."""

    __tablename__ = "runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )
    workflow_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="started"
    )
    business_health_score: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    quality_score: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    critic_approval: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    elapsed_seconds: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(8, 2), nullable=True
    )
    errors: Mapped[Optional[Any]] = mapped_column(
        JSONB, nullable=True, default=list
    )
    analytics_report: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    executive_report: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    critic_report: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    validation_report: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    cleaning_report: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)

    # Relationships
    kpis: Mapped[list["RunKpi"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class RunKpi(Base):
    """Individual KPI values associated with a workflow run."""

    __tablename__ = "run_kpis"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    kpi_name: Mapped[str] = mapped_column(Text, nullable=False)
    kpi_value: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(18, 4), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now()
    )

    # Relationships
    run: Mapped["Run"] = relationship(back_populates="kpis")


# ── 5. OPERATIONAL MONITORING TABLES ────────────────────────────────────────


class AutomationLog(Base):
    """Records every automated workflow execution for operational monitoring.

    Written by the daily-run endpoint after each execution (success or failure).
    Used exclusively for operations monitoring — not exposed to end users.
    """

    __tablename__ = "automation_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    triggered_at: Mapped[datetime] = mapped_column(
        default=func.now(), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    simulator_status: Mapped[str] = mapped_column(
        Text, nullable=False  # success | already_simulated | failed | skipped
    )
    pipeline_status: Mapped[str] = mapped_column(
        Text, nullable=False  # success | skipped | failed
    )
    duration_seconds: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 3), nullable=True
    )
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    correlation_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    workflow_version: Mapped[str] = mapped_column(Text, nullable=False, default="2.0.0")
    trigger_source: Mapped[str] = mapped_column(
        Text, nullable=False, default="api"  # manual | n8n | api | retry
    )
