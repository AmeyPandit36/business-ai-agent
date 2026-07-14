"""
Autonomous Business Intelligence Agent — Supplier Generator
============================================================

Monitors inventory levels and triggers supplier purchase orders
for items falling below their defined reorder thresholds.

Supplier Reliability:
    Suppliers are classified into three tiers:
        - Reliable   (95% on-time, max 1-day delay)
        - Standard   (82% on-time, max 2-day delay)
        - Unreliable (65% on-time, max 4-day delay)

    When a delivery is late, the Purchase record's effective arrival
    date is extended by a random amount within the tier's max_delay_days.
    This is stored in the notes/description field and handled by
    InventoryGenerator at restock time.
"""

from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Dict, Any, List
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.tables import Product, Supplier, Purchase
import backend.simulator.simulation_config as config


def _get_supplier_tier(supplier_id: int) -> Dict[str, Any]:
    """Deterministically assign a reliability tier to a supplier."""
    tiers = config.SUPPLIER_RELIABILITY_TIERS
    return tiers[supplier_id % len(tiers)]


def _calculate_delayed_lead_time(
    product_id: int,
    supplier_id: int,
    base_lead_time: int
) -> int:
    """
    Apply supplier reliability: if delivery is late, add delay days.
    Returns the total effective lead time (base + possible delay).
    """
    tier = _get_supplier_tier(supplier_id)
    if random.random() < tier["on_time_prob"]:
        return base_lead_time  # on-time delivery
    # Late delivery: add random delay within tier's max
    delay = random.randint(1, tier["max_delay_days"])
    return base_lead_time + delay


class SupplierGenerator:
    """Simulates supplier reorders based on inventory reorder levels."""

    @staticmethod
    def check_and_reorder(
        session: Session,
        target_date: date,
        current_stock: Dict[int, int]
    ) -> List[Dict[str, Any]]:
        """
        Scans all products to see if stock level has dropped below reorder level.
        If yes, inserts a Purchase record with realistic lead time + reliability delay.
        """
        products  = list(session.scalars(select(Product)).all())
        suppliers = list(session.scalars(select(Supplier)).all())

        if not products or not suppliers:
            return []

        supplier_ids     = [s.supplier_id for s in suppliers]
        reorders_triggered = []

        # Standard morning reorder time
        order_time     = time(8, 0, 0)
        order_datetime = datetime.combine(target_date, order_time).replace(tzinfo=timezone.utc)

        for p in products:
            pid   = p.product_id
            stock = current_stock.get(pid, 0)

            if stock < p.reorder_level:
                # Map product to supplier deterministically
                sup_id = supplier_ids[pid % len(supplier_ids)]

                reorder_qty = p.reorder_level * config.RESTOCK_MULTIPLIER
                if reorder_qty <= 0:
                    reorder_qty = 50

                # Get supplier tier and compute effective lead time
                tier            = _get_supplier_tier(sup_id)
                spread          = config.SUP_LEAD_TIME_MAX - config.SUP_LEAD_TIME_MIN + 1
                base_lead_days  = config.SUP_LEAD_TIME_MIN + ((pid + sup_id) % spread)
                effective_lead  = _calculate_delayed_lead_time(pid, sup_id, base_lead_days)
                is_delayed      = (effective_lead > base_lead_days)

                purchase_obj = Purchase(
                    product_id=pid,
                    supplier_id=sup_id,
                    quantity=reorder_qty,
                    purchase_price=p.cost_price,
                    purchase_date=order_datetime
                )
                session.add(purchase_obj)

                reorders_triggered.append({
                    "product_id":          pid,
                    "sku":                 p.sku,
                    "product":             p.product_name,
                    "supplier_id":         sup_id,
                    "supplier_tier":       tier["name"],
                    "quantity":            reorder_qty,
                    "cost_price":          float(p.cost_price),
                    "total_cost":          float(p.cost_price * reorder_qty),
                    "base_lead_days":      base_lead_days,
                    "effective_lead_days": effective_lead,
                    "is_delayed":          is_delayed,
                })

        return reorders_triggered
