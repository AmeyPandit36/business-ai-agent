"""
backend.services.daily_data_service
=====================================
Supabase → DataFrame bridge for the autonomous daily pipeline.

Queries yesterday's (or any target date's) sales data from Supabase using
a single SQL JOIN and returns a flat pandas DataFrame that is structurally
identical to what a cleaned CSV upload would produce — so the existing
LangGraph pipeline accepts it with zero modifications.

Column mapping (matches DataCleaningAgent CONCEPT_VARIATIONS):
    invoice       ← sales.invoice_number
    date          ← sales.sale_date  (truncated to date)
    customer      ← customers.customer_name
    employee      ← employees.employee_name  (NULL-safe)
    payment_method← sales.payment_method
    product       ← products.product_name
    sku           ← products.sku
    category      ← categories.category_name
    brand         ← brands.brand_name
    quantity      ← sale_items.quantity
    unit_price    ← sale_items.unit_price
    discount      ← sale_items.discount
    gst_amount    ← sale_items.gst_amount
    revenue       ← (quantity * unit_price) - discount  (computed)
    cost_price    ← products.cost_price
    gross_profit  ← revenue - (quantity * cost_price)  (computed)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Optional

import pandas as pd
from sqlalchemy import text

from backend.database.connection import get_session

logger = logging.getLogger(__name__)

# ── Timezone (IST = UTC+5:30) ─────────────────────────────────────────────────
_IST_OFFSET = timedelta(hours=5, minutes=30)


@dataclass(frozen=True)
class DailyFetchResult:
    """Result of a daily data fetch operation."""

    df: pd.DataFrame
    target_date: date
    row_count: int
    date_from: datetime  # UTC start of target day in IST
    date_to: datetime  # UTC end of target day in IST
    filename: str


class DailyDataServiceError(Exception):
    """Raised when the daily data fetch fails."""


class DailyDataService:
    """
    Queries Supabase for all sales records on a given calendar date
    and assembles a flat DataFrame compatible with the LangGraph pipeline.
    """

    # ── SQL ───────────────────────────────────────────────────────────────────
    # Single query with explicit LEFT JOIN on employees (employee_id is nullable).
    # Using text() for full psycopg2 compatibility; parameters are bound safely.
    _QUERY = text(
        """
        SELECT
            s.invoice_number                                           AS invoice,
            CAST(s.sale_date AT TIME ZONE 'Asia/Kolkata' AS DATE)      AS date,
            s.payment_method                                           AS payment_method,
            c.customer_name                                            AS customer,
            COALESCE(e.employee_name, 'Unknown')                       AS employee,
            p.product_name                                             AS product,
            p.sku                                                      AS sku,
            cat.category_name                                          AS category,
            b.brand_name                                               AS brand,
            si.quantity                                                AS quantity,
            CAST(si.unit_price      AS FLOAT)                          AS unit_price,
            CAST(si.discount        AS FLOAT)                          AS discount,
            CAST(si.gst_amount      AS FLOAT)                          AS gst_amount,
            CAST(p.cost_price       AS FLOAT)                          AS cost_price,
            CAST(
                (si.quantity * si.unit_price) - si.discount
                AS FLOAT
            )                                                          AS revenue,
            CAST(
                (si.quantity * si.unit_price) - si.discount
                - (si.quantity * p.cost_price)
                AS FLOAT
            )                                                          AS gross_profit
        FROM  sales       s
        JOIN  sale_items  si  ON si.sale_id    = s.sale_id
        JOIN  products    p   ON p.product_id  = si.product_id
        JOIN  categories  cat ON cat.category_id = p.category_id
        JOIN  brands      b   ON b.brand_id    = p.brand_id
        JOIN  customers   c   ON c.customer_id = s.customer_id
        LEFT  JOIN employees e ON e.employee_id = s.employee_id
        WHERE CAST(s.sale_date AT TIME ZONE 'Asia/Kolkata' AS DATE) = :target_date
        ORDER BY s.sale_date, s.invoice_number
        """
    )

    # ─────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _resolve_target_date(target_date: Optional[date]) -> date:
        """Return target_date, defaulting to yesterday in IST if not provided."""
        if target_date is not None:
            return target_date
        now_ist = datetime.now(timezone.utc) + _IST_OFFSET
        return (now_ist - timedelta(days=1)).date()

    @classmethod
    def fetch(cls, target_date: Optional[date] = None) -> DailyFetchResult:
        """
        Fetch all sales for target_date from Supabase and return a DailyFetchResult.

        Args:
            target_date: Calendar date to query. Defaults to yesterday (IST).

        Returns:
            DailyFetchResult with a flat DataFrame and metadata.

        Raises:
            DailyDataServiceError: If the database query fails.
        """
        resolved_date = cls._resolve_target_date(target_date)
        filename = f"daily_{resolved_date.isoformat()}"

        # IST window boundaries for logging
        ist_start = datetime(
            resolved_date.year, resolved_date.month, resolved_date.day,
            0, 0, 0, tzinfo=timezone.utc
        ) - _IST_OFFSET
        ist_end = datetime(
            resolved_date.year, resolved_date.month, resolved_date.day,
            23, 59, 59, tzinfo=timezone.utc
        ) - _IST_OFFSET

        logger.info(
            "[DailyDataService] Fetching sales for date=%s (IST window: %s → %s)",
            resolved_date,
            ist_start.isoformat(),
            ist_end.isoformat(),
        )

        try:
            with get_session() as session:
                result = session.execute(
                    cls._QUERY, {"target_date": resolved_date}
                )
                rows = result.fetchall()
                columns = list(result.keys())
        except Exception as exc:
            raise DailyDataServiceError(
                f"Database query failed for date={resolved_date}: {exc}"
            ) from exc

        df = pd.DataFrame(rows, columns=columns)

        logger.info(
            "[DailyDataService] Fetched %d rows for %s",
            len(df),
            resolved_date,
        )

        return DailyFetchResult(
            df=df,
            target_date=resolved_date,
            row_count=len(df),
            date_from=ist_start,
            date_to=ist_end,
            filename=filename,
        )
