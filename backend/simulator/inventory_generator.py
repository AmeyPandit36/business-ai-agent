"""
Autonomous Business Intelligence Agent — Inventory Generator
=============================================================

Handles current stock level queries, applies sales decrements,
processes lead-time restocking deliveries (with supplier reliability
delays), and updates database inventory.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Dict, Any, List, Tuple
from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from backend.models.tables import Inventory, Purchase, Product
import backend.simulator.simulation_config as config


class InventoryGenerator:
    """Manages store stock levels and matches deliveries arriving today."""

    @staticmethod
    def get_lead_time(product_id: int, supplier_id: int) -> int:
        """
        Deterministic base lead time (days) for a product-supplier pair.
        Supplier reliability delays are applied stochastically at order time
        and stored implicitly (effective_lead_days tracked in reorders list).
        """
        spread = config.SUP_LEAD_TIME_MAX - config.SUP_LEAD_TIME_MIN + 1
        offset = (product_id + supplier_id) % spread
        return config.SUP_LEAD_TIME_MIN + offset

    @staticmethod
    def get_supplier_tier(supplier_id: int) -> Dict[str, Any]:
        """Return the reliability tier for a supplier."""
        tiers = config.SUPPLIER_RELIABILITY_TIERS
        return tiers[supplier_id % len(tiers)]

    @classmethod
    def load_and_restock_inventory(
        cls,
        session: Session,
        target_date: date
    ) -> Tuple[Dict[int, int], List[Dict[str, Any]]]:
        """
        Loads current stock levels and adds supplier orders whose
        effective lead-time expires today.

        Supplier reliability: each purchase has a deterministic base lead time,
        but the tier's on_time_prob can extend it by delay_days. We compute the
        expected arrival window using the same seed-deterministic logic and check
        whether it falls on today.

        Returns:
            Tuple of:
                - Dict mapping product_id to updated stock_level
                - List of arrival details for audit logs
        """
        # 1. Fetch current database inventory
        db_inventory  = list(session.scalars(select(Inventory)).all())
        current_stock = {inv.product_id: inv.stock_level for inv in db_inventory}

        # Ensure every product has an inventory entry
        products = list(session.scalars(select(Product)).all())
        for p in products:
            if p.product_id not in current_stock:
                new_inv = Inventory(
                    product_id=p.product_id,
                    stock_level=100  # Default initial stock
                )
                session.add(new_inv)
                current_stock[p.product_id] = 100
        session.flush()

        arrivals_logged = []

        # 2. Query purchases within max possible arrival window
        # (base_lead_max + max_possible_delay)
        max_total_lead = config.SUP_LEAD_TIME_MAX + max(
            t["max_delay_days"] for t in config.SUPPLIER_RELIABILITY_TIERS
        )
        start_date = target_date - timedelta(days=max_total_lead + 1)

        stmt = select(Purchase).where(
            and_(
                Purchase.purchase_date >= start_date,
                Purchase.purchase_date < target_date
            )
        )
        recent_purchases = list(session.scalars(stmt).all())

        for p in recent_purchases:
            order_date  = p.purchase_date.date()
            base_lead   = cls.get_lead_time(p.product_id, p.supplier_id)

            # Determine effective arrival: use supplier tier reliability
            tier = cls.get_supplier_tier(p.supplier_id)
            # Derive a deterministic "delay" for this specific purchase
            # using purchase_id as a stable hash-like seed
            deterministic_roll = (p.purchase_id * 6271 + p.product_id * 31) % 1000 / 1000.0
            if deterministic_roll < tier["on_time_prob"]:
                effective_lead = base_lead
            else:
                # Delayed: compute delay deterministically
                delay = 1 + ((p.purchase_id + p.supplier_id) % tier["max_delay_days"])
                effective_lead = base_lead + delay

            arrival_date = order_date + timedelta(days=effective_lead)

            if arrival_date == target_date:
                # Order arrives today — add to stock
                current_stock[p.product_id] = current_stock.get(p.product_id, 0) + p.quantity
                arrivals_logged.append({
                    "product_id":   p.product_id,
                    "purchase_id":  p.purchase_id,
                    "quantity":     p.quantity,
                    "lead_days":    effective_lead,
                    "ordered_on":   order_date.isoformat(),
                    "supplier_tier": tier["name"],
                })

                # Update restocked timestamp
                stmt_inv = select(Inventory).where(Inventory.product_id == p.product_id)
                inv_obj  = session.scalar(stmt_inv)
                if inv_obj:
                    inv_obj.last_restocked_at = p.purchase_date

        return current_stock, arrivals_logged

    @staticmethod
    def get_business_state(
        session: Session,
        target_date: date,
        current_stock: Dict[int, int]
    ) -> Dict[str, Any]:
        """
        Compute business state metrics for the previous day to feed
        into the footfall and behaviour generators.

        Checks:
        - What fraction of products have critically low stock?
        - How many days since the last promotion?
        - Were there any supplier delays in the recent window?
        """
        products = list(session.scalars(select(Product)).all())

        # Low-inventory fraction: count products below reorder_level
        low_count = sum(
            1 for p in products
            if current_stock.get(p.product_id, 0) < p.reorder_level
        )
        low_inv_fraction = low_count / len(products) if products else 0.0

        # Days since last promo (promo is days 1–7 of any month in our calendar)
        # Find how many days ago the last promo period ended
        day_of_month = target_date.day
        if 1 <= day_of_month <= 7:
            days_since_last_promo = 0  # currently in promo
        else:
            # Last promo ended on the 7th of this month or last month
            this_month_end = date(target_date.year, target_date.month, 7)
            if target_date > this_month_end:
                days_since_last_promo = (target_date - this_month_end).days
            else:
                # Before the 7th but promo hasn't started yet (shouldn't happen above)
                days_since_last_promo = 999

        return {
            "low_inventory_fraction":  low_inv_fraction,
            "low_inventory_count":     low_count,
            "days_since_last_promo":   days_since_last_promo,
        }

    @staticmethod
    def persist_inventory_levels(
        session: Session,
        current_stock: Dict[int, int]
    ) -> None:
        """Saves final updated inventory stock levels back to the database."""
        for pid, level in current_stock.items():
            stmt    = select(Inventory).where(Inventory.product_id == pid)
            inv_obj = session.scalar(stmt)
            if inv_obj:
                inv_obj.stock_level = level
        session.flush()
