"""
Autonomous Business Intelligence Agent — Business Simulator Orchestrator
========================================================================

Central engine coordinating customer generation, sales, inventory deductions,
supplier purchases, and store expenses under a single database transaction.
Writes audit logs to data/generated/simulation_logs/ for reporting.

Business State Feedback Loop:
    Before generating each day, the simulator evaluates:
    - Current inventory health (low-stock fraction)
    - Days since last promotion
    - Recent supplier delays
    These signals influence footfall and customer behaviour.
"""

from __future__ import annotations

import json
import logging
import random
from datetime import date, datetime, timedelta, timezone, time
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from backend.database.connection import get_session
from backend.models.tables import Sale, Product, Expense, Purchase
from backend.config.settings import settings

from backend.simulator.business_calendar import BusinessCalendar
from backend.simulator.customer_generator import CustomerGenerator
from backend.simulator.sales_generator import SalesGenerator
from backend.simulator.inventory_generator import InventoryGenerator
from backend.simulator.supplier_generator import SupplierGenerator
from backend.simulator.expense_generator import ExpenseGenerator
import backend.simulator.simulation_config as config

logger = logging.getLogger(__name__)


class BusinessSimulator:
    """Decoupled transaction simulation engine for generating realistic store activity."""

    @staticmethod
    def resolve_target_date(session: Session, target_date_str: Optional[str] = None) -> date:
        """
        Resolves the calendar date to simulate.
        If target_date_str is omitted, queries max(sale_date) + 1 day.
        """
        if target_date_str:
            try:
                return datetime.strptime(target_date_str, "%Y-%m-%d").date()
            except ValueError as e:
                raise ValueError(
                    f"Invalid target_date format: {target_date_str}. Must be YYYY-MM-DD."
                ) from e

        stmt        = select(func.max(Sale.sale_date))
        max_sale_dt = session.scalar(stmt)

        if max_sale_dt:
            if isinstance(max_sale_dt, datetime):
                return max_sale_dt.date() + timedelta(days=1)
            elif isinstance(max_sale_dt, date):
                return max_sale_dt + timedelta(days=1)

        return date.today() - timedelta(days=1)

    @classmethod
    def run_simulation(
        cls,
        target_date_str: Optional[str] = None,
        random_seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Executes one full business day of simulation within an atomic transaction.
        Commits on success; rolls back entirely on any failure.
        Allows idempotency: checks DB first to see if target_date has already been simulated.
        """
        if random_seed is not None:
            random.seed(random_seed)
            logger.info("[Simulator] Initialised with random_seed=%d", random_seed)

        audit_log_data = None
        result_dict = None
        target_date = None

        with get_session() as session:
            # Step 1: Resolve target date
            target_date = cls.resolve_target_date(session, target_date_str)
            logger.info("[Simulator] Simulating day: %s", target_date)

            # Query database to see if business data already exists for the requested target_date
            dt_start = datetime.combine(target_date, time.min)
            dt_end = datetime.combine(target_date, time.max)

            has_sales = session.scalar(
                select(Sale.sale_id)
                .where(Sale.sale_date >= dt_start)
                .where(Sale.sale_date <= dt_end)
                .limit(1)
            ) is not None

            has_expenses = session.scalar(
                select(Expense.expense_id)
                .where(Expense.expense_date == target_date)
                .limit(1)
            ) is not None

            if has_sales or has_expenses:
                logger.info("[Simulator] Target date %s has already been simulated (found sales/expenses in DB). Skipping execution.", target_date)

                # Check if JSON audit log exists to load detailed stats
                log_dir  = settings.PROJECT_ROOT / "data" / "generated" / "simulation_logs"
                log_path = log_dir / f"daily_sim_log_{target_date.isoformat()}.json"
                if log_path.exists():
                    try:
                        with open(log_path, "r") as f:
                            log_data = json.load(f)
                        calendar = log_data.get("calendar", {})
                        traffic = log_data.get("traffic", {})
                        financial = log_data.get("financial_summary", {})
                        business_state_log = log_data.get("business_state", {})

                        return {
                            "target_date":      target_date.isoformat(),
                            "random_seed":      log_data.get("random_seed"),
                            "is_weekend":       calendar.get("is_weekend", False),
                            "weather_condition": log_data.get("weather", "Sunny"),
                            "promotion_active": calendar.get("is_promo_active", False),
                            "is_festival":      calendar.get("is_festival", False),
                            "festival_name":    calendar.get("festival_name"),
                            "active_event":     log_data.get("active_event", "Normal Day"),

                            "customer_visits":  traffic.get("customer_visits", 0),
                            "converted_sales":  traffic.get("converted_sales", 0),
                            "conversion_rate":  traffic.get("conversion_rate", 0.0),
                            "total_sales_amount":  financial.get("sales_total", 0.0),
                            "total_sales_items":   financial.get("sales_items_sold", 0),
                            "average_order_value": financial.get("average_order_value", 0.0),

                            "shortages_occurred":     financial.get("shortages_count", 0),
                            "reorders_triggered":     len(log_data.get("supplier_reorders_placed", [])),
                            "delayed_reorders":       financial.get("delayed_reorders", 0),
                            "total_restocked_items":  sum(r.get("quantity", 0) for r in log_data.get("restocks_arrived", [])),
                            "supplier_purchases_amount": financial.get("supplier_reorders_total", 0.0),
                            "expenses_count":  len(log_data.get("expenses_logged", [])),
                            "expenses_amount": financial.get("expenses_total", 0.0),
                            "rows_inserted": {
                                "sales":     0,
                                "sale_items": 0,
                                "purchases": 0,
                                "expenses": 0,
                            },
                            "business_state": {
                                "low_inventory_fraction": business_state_log.get("low_inventory_fraction", 0.0),
                                "days_since_last_promo":  business_state_log.get("days_since_last_promo", 0),
                            },
                            "already_simulated": True,
                        }
                    except Exception as exc:
                        logger.warning("Failed to load audit log for target_date=%s: %s. Reconstructing from database.", target_date, exc)

                # Reconstruct stats from database queries
                sales_query = session.scalars(
                    select(Sale)
                    .where(Sale.sale_date >= dt_start)
                    .where(Sale.sale_date <= dt_end)
                ).all()

                total_sales_count = len(sales_query)
                total_sales_items = 0
                total_sales_amt = 0.0

                for s in sales_query:
                    for item in s.items:
                        qty = item.quantity
                        total_sales_items += qty
                        total_sales_amt += float((item.unit_price * qty) - item.discount)

                total_sales_amt = round(total_sales_amt, 2)
                average_order_value = (
                    round(total_sales_amt / total_sales_count, 2)
                    if total_sales_count > 0 else 0.0
                )

                purchases_query = session.scalars(
                    select(Purchase)
                    .where(Purchase.purchase_date >= dt_start)
                    .where(Purchase.purchase_date <= dt_end)
                ).all()
                total_reorder_amt = sum(float(p.quantity * p.purchase_price) for p in purchases_query)

                expenses_query = session.scalars(
                    select(Expense)
                    .where(Expense.expense_date == target_date)
                ).all()
                total_expenses_amt = sum(float(e.amount) for e in expenses_query)

                return {
                    "target_date":      target_date.isoformat(),
                    "random_seed":      random_seed,
                    "is_weekend":       target_date.weekday() in (5, 6),
                    "weather_condition": "Sunny",
                    "promotion_active": False,
                    "is_festival":      False,
                    "festival_name":    None,
                    "active_event":     "Normal Day",

                    "customer_visits":  int(total_sales_count / 0.5) if total_sales_count > 0 else 0,
                    "converted_sales":  total_sales_count,
                    "conversion_rate":  0.5 if total_sales_count > 0 else 0.0,
                    "total_sales_amount":  total_sales_amt,
                    "total_sales_items":   total_sales_items,
                    "average_order_value": average_order_value,

                    "shortages_occurred":     0,
                    "reorders_triggered":     len(purchases_query),
                    "delayed_reorders":       0,
                    "total_restocked_items":  0,
                    "supplier_purchases_amount": total_reorder_amt,
                    "expenses_count":  len(expenses_query),
                    "expenses_amount": total_expenses_amt,
                    "rows_inserted": {
                        "sales":     0,
                        "sale_items": 0,
                        "purchases": 0,
                        "expenses": 0,
                    },
                    "business_state": {
                        "low_inventory_fraction": 0.0,
                        "days_since_last_promo":  0,
                    },
                    "already_simulated": True,
                }

            # Step 2: Load inventory + apply lead-time restocking
            current_stock, restocks_arrived = InventoryGenerator.load_and_restock_inventory(
                session, target_date
            )

            # Step 3: Compute business state BEFORE today's transactions
            business_state = InventoryGenerator.get_business_state(
                session, target_date, current_stock
            )
            logger.info(
                "[Simulator] Business state: low_inv=%.1f%% days_since_promo=%d",
                business_state["low_inventory_fraction"] * 100,
                business_state["days_since_last_promo"],
            )

            # Step 4: Calendar context
            calendar_context = BusinessCalendar.get_day_context(target_date)
            season = calendar_context["season"]

            # Step 5: Weather and random event
            weather_probs = [0.40, 0.60] if season == "Monsoon" else [0.12, 0.88]
            weather       = random.choices(["Rainy", "Sunny"], weights=weather_probs)[0]

            events      = list(config.BUSINESS_EVENTS.keys())
            event_probs = [config.BUSINESS_EVENTS[e]["probability"] for e in events]
            active_event = random.choices(events, weights=event_probs)[0]

            logger.info(
                "[Simulator] Context: Season=%s Weather=%s Event=%s Promo=%s Festival=%s",
                season,
                weather,
                active_event,
                calendar_context["is_promo_active"],
                calendar_context["festival_name"] or "None",
            )

            # Step 6: Customer footfall (with business state feedback)
            total_visits = CustomerGenerator.calculate_footfall(
                target_date, calendar_context, weather, active_event, business_state
            )

            # Competitor promotion: additional traffic cut
            if active_event == "Competitor Promotion":
                total_visits = int(
                    total_visits * config.BUSINESS_EVENTS["Competitor Promotion"]["traffic_mod"]
                )

            visiting_customers = CustomerGenerator.get_or_create_customers(
                session, total_visits, calendar_context["is_promo_active"], target_date
            )

            # Step 7: Generate Sales Transactions
            sales_inserted, sale_item_logs, sales_stats = SalesGenerator.generate_sales_for_day(
                session,
                target_date,
                visiting_customers,
                calendar_context,
                active_event,
                current_stock,
            )

            # Step 8: Supplier reorders for depleted stock
            reorders_placed = SupplierGenerator.check_and_reorder(
                session, target_date, current_stock
            )

            # Step 9: Operating expenses
            expenses_inserted = ExpenseGenerator.generate_expenses_for_day(
                session, target_date, active_event
            )

            # Step 10: Persist inventory
            InventoryGenerator.persist_inventory_levels(session, current_stock)

            # Step 11: Compile stats and build audit log payload
            total_sales_count  = len(sales_inserted)
            total_sales_amt    = sales_stats["total_sales_amount"]
            total_sales_items  = sales_stats["total_sales_items"]
            total_expenses_amt = sum(float(e.amount) for e in expenses_inserted)
            total_reorder_amt  = sum(float(r["total_cost"]) for r in reorders_placed)

            # Count delayed supplier orders
            delayed_reorders = sum(1 for r in reorders_placed if r.get("is_delayed", False))

            audit_log_data = {
                "simulation_date": target_date.isoformat(),
                "random_seed":     random_seed,
                "calendar": {
                    "season":          season,
                    "is_weekend":      target_date.weekday() in (5, 6),
                    "is_festival":     calendar_context["is_festival"],
                    "festival_name":   calendar_context["festival_name"],
                    "is_promo_active": calendar_context["is_promo_active"],
                    "is_anniversary":  calendar_context["is_anniversary"],
                },
                "weather":          weather,
                "active_event":     active_event,
                "business_state": {
                    "low_inventory_fraction": round(business_state["low_inventory_fraction"], 3),
                    "low_inventory_count":    business_state["low_inventory_count"],
                    "days_since_last_promo":  business_state["days_since_last_promo"],
                },
                "traffic": {
                    "customer_visits":     total_visits,
                    "converted_sales":     total_sales_count,
                    "conversion_rate":     round(total_sales_count / total_visits, 3) if total_visits > 0 else 0.0,
                    "new_customers_created": sum(
                        1 for c in visiting_customers if c.customer_id is None
                    ),
                },
                "financial_summary": {
                    "sales_total":             total_sales_amt,
                    "sales_items_sold":        total_sales_items,
                    "average_order_value":     sales_stats["average_order_value"],
                    "shortages_count":         sales_stats["shortages_occurred"],
                    "expenses_total":          total_expenses_amt,
                    "supplier_reorders_total": total_reorder_amt,
                    "delayed_reorders":        delayed_reorders,
                },
                "restocks_arrived":          restocks_arrived,
                "supplier_reorders_placed":  reorders_placed,
                "expenses_logged": [
                    {"category": e.category, "amount": float(e.amount), "desc": e.description}
                    for e in expenses_inserted
                ],
                "transaction_items": sale_item_logs,
            }

            result_dict = {
                "target_date":      target_date.isoformat(),
                "random_seed":      random_seed,
                "is_weekend":       target_date.weekday() in (5, 6),
                "weather_condition": weather,
                "promotion_active": calendar_context["is_promo_active"],
                "is_festival":      calendar_context["is_festival"],
                "festival_name":    calendar_context["festival_name"],
                "active_event":     active_event,

                "customer_visits":  total_visits,
                "converted_sales":  total_sales_count,
                "conversion_rate":  round(total_sales_count / total_visits, 3) if total_visits > 0 else 0.0,
                "total_sales_amount":  total_sales_amt,
                "total_sales_items":   total_sales_items,
                "average_order_value": sales_stats["average_order_value"],

                "shortages_occurred":     sales_stats["shortages_occurred"],
                "reorders_triggered":     len(reorders_placed),
                "delayed_reorders":       delayed_reorders,
                "total_restocked_items":  sum(r["quantity"] for r in restocks_arrived),
                "supplier_purchases_amount": total_reorder_amt,
                "expenses_count":  len(expenses_inserted),
                "expenses_amount": total_expenses_amt,
                "rows_inserted": {
                    "sales":     total_sales_count,
                    "sale_items": len(sale_item_logs),
                    "purchases": len(reorders_placed),
                    "expenses":  len(expenses_inserted),
                },
                "business_state": {
                    "low_inventory_fraction": round(business_state["low_inventory_fraction"], 3),
                    "days_since_last_promo":  business_state["days_since_last_promo"],
                },
                "already_simulated": False,
            }

        # Write audit log to file only after successful database commit
        if audit_log_data and target_date:
            try:
                log_dir  = settings.PROJECT_ROOT / "data" / "generated" / "simulation_logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                log_path = log_dir / f"daily_sim_log_{target_date.isoformat()}.json"

                with open(log_path, "w") as f:
                    json.dump(audit_log_data, f, indent=2)

                logger.info(
                    "[Simulator] Successful run! Audit log written to: %s. date=%s sales=%d revenue=%.2f expenses=%.2f",
                    log_path.relative_to(settings.PROJECT_ROOT),
                    target_date,
                    total_sales_count,
                    total_sales_amt,
                    total_expenses_amt,
                )
            except Exception as exc:
                logger.warning("[Simulator] Transaction committed, but writing audit log failed: %s", exc)

        return result_dict
