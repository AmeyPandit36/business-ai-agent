"""
backend.models — SQLAlchemy ORM Models
========================================

This package contains all database table definitions matching the
Supabase PostgreSQL schema:

    Lookup:       Category, Brand
    Entity:       Product, Customer, Employee, Supplier
    Operational:  Inventory, Sale, SaleItem, Purchase, Expense
    Cross-Run:    Run, RunKpi

Models inherit from a shared declarative base defined here.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""

    pass


# Import all models so they are registered with the Base metadata
from backend.models.tables import (  # noqa: E402
    AutomationLog,
    Brand,
    Category,
    Customer,
    Employee,
    Expense,
    Inventory,
    Product,
    Purchase,
    Run,
    RunKpi,
    Sale,
    SaleItem,
    Supplier,
)

__all__ = [
    "AutomationLog",
    "Base",
    "Brand",
    "Category",
    "Customer",
    "Employee",
    "Expense",
    "Inventory",
    "Product",
    "Purchase",
    "Run",
    "RunKpi",
    "Sale",
    "SaleItem",
    "Supplier",
]

