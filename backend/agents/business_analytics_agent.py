"""
Autonomous Business Intelligence Agent — Business Analytics Agent
==================================================================

Computes detailed retail business KPIs, product sales breakdowns, customer
metrics, financial profit margins, inventory value indicators, and time-series
sales trends from a validated retail dataset.

This agent runs deterministically without using AI/LLMs.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from backend.agents.base_agent import AgentInput, AgentOutput, BaseAgent

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BusinessAnalyticsReport:
    """Dataclass holding all computed retail analytics metrics.

    Attributes:
        kpis:             Key Performance Indicators (Revenue, Gross Profit, Transactions, etc.).
        charts_data:      Data formatted for rendering charts (Time series, category share).
        summary:          General dataset summary statistics.
        metrics:          Granular calculations (growth, inventory flags).
        top_lists:        Top and worst performing lists (products, customers).
        trend_data:       Period-over-period direction indicators.
    """

    kpis: dict[str, Any]
    charts_data: dict[str, Any]
    summary: dict[str, Any]
    metrics: dict[str, Any]
    top_lists: dict[str, Any]
    trend_data: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Convert the report to a dictionary format."""
        return {
            "kpis": self.kpis,
            "charts_data": self.charts_data,
            "summary": self.summary,
            "metrics": self.metrics,
            "top_lists": self.top_lists,
            "trend_data": self.trend_data,
        }


class BusinessAnalyticsAgent(BaseAgent):
    """Analytics agent that calculates deterministic retail performance metrics."""

    @property
    def name(self) -> str:
        return "BusinessAnalyticsAgent"

    async def validate_input(self, agent_input: AgentInput) -> bool:
        """Verify that input payload contains a pandas DataFrame with date/product columns."""
        if agent_input is None or not isinstance(agent_input.data, pd.DataFrame):
            logger.warning("Validation failed: input is not a pandas DataFrame")
            return False
        df = agent_input.data
        if df.empty:
            logger.warning("Validation failed: DataFrame is empty")
            return False
        # Critical columns required for basic sales computations
        if "date" not in df.columns or "product" not in df.columns:
            logger.warning("Validation failed: missing 'date' or 'product' column")
            return False
        return True

    async def execute(self, agent_input: AgentInput) -> AgentOutput:
        """Execute the deterministic calculations and return the report.

        Args:
            agent_input: Standard input envelope with a validated DataFrame.

        Returns:
            AgentOutput containing a BusinessAnalyticsReport.
        """
        if not await self.validate_input(agent_input):
            return AgentOutput(
                data=None,
                metadata={},
                status="failed",
                errors=["Input validation failed. Missing critical data or column headers."],
            )

        df = agent_input.data.copy()

        try:
            # Ensure Date column is datetime
            df["date"] = pd.to_datetime(df["date"])

            # Resolve sales values
            revenue_col = "amount" if "amount" in df.columns else ("total_amount" if "total_amount" in df.columns else None)
            price_col = "price" if "price" in df.columns else ("unit_price" if "unit_price" in df.columns else None)
            qty_col = "quantity" if "quantity" in df.columns else None

            # Fallback computations if revenue_col doesn't exist
            if not revenue_col:
                if price_col and qty_col:
                    df["amount"] = df[price_col] * df[qty_col]
                    revenue_col = "amount"
                else:
                    df["amount"] = 0.0
                    revenue_col = "amount"

            # ─────────────────────────────────────────────────────────────────
            # 1. SALES & FINANCIALS KPIs
            # ─────────────────────────────────────────────────────────────────
            total_revenue = float(df[revenue_col].sum())

            # Transactions
            if "invoice" in df.columns:
                total_transactions = int(df["invoice"].nunique())
            else:
                total_transactions = len(df)

            atv = total_revenue / total_transactions if total_transactions > 0 else 0.0

            if price_col and pd.api.types.is_numeric_dtype(df[price_col]):
                asp = float(df[price_col].mean())
            else:
                asp = 0.0

            # Profit & Cost
            total_cost = 0.0
            cost_col = "cost" if "cost" in df.columns else ("unit_cost" if "unit_cost" in df.columns else None)
            if cost_col and qty_col and pd.api.types.is_numeric_dtype(df[cost_col]) and pd.api.types.is_numeric_dtype(df[qty_col]):
                total_cost = float((df[cost_col] * df[qty_col]).sum())

            gross_profit = total_revenue - total_cost
            margin = (gross_profit / total_revenue) if total_revenue > 0 else 0.0

            kpis = {
                "total_revenue": total_revenue,
                "total_transactions": total_transactions,
                "average_transaction_value": atv,
                "average_selling_price": asp,
                "total_cost": total_cost,
                "gross_profit": gross_profit,
                "profit_margin_pct": margin * 100,
            }

            # ─────────────────────────────────────────────────────────────────
            # 2. TIME ANALYSIS
            # ─────────────────────────────────────────────────────────────────
            # Monthly Sales
            df["year_month"] = df["date"].dt.strftime("%Y-%m")
            monthly_rev = df.groupby("year_month")[revenue_col].sum()
            monthly_sales_dict = {str(k): float(v) for k, v in monthly_rev.items()}

            # Weekly Sales
            # Format: 2026-W01
            df["year_week"] = df["date"].dt.strftime("%Y-W%W")
            weekly_rev = df.groupby("year_week")[revenue_col].sum()
            weekly_sales_dict = {str(k): float(v) for k, v in weekly_rev.items()}

            # Daily Sales
            df["day_date"] = df["date"].dt.strftime("%Y-%m-%d")
            daily_rev = df.groupby("day_date")[revenue_col].sum()
            daily_sales_dict = {str(k): float(v) for k, v in daily_rev.items()}

            charts_data = {
                "monthly_sales": monthly_sales_dict,
                "weekly_sales": weekly_sales_dict,
                "daily_sales": daily_sales_dict,
            }

            # ─────────────────────────────────────────────────────────────────
            # 3. TRENDS & GROWTH
            # ─────────────────────────────────────────────────────────────────
            # Monthly Revenue Growth
            growth_pct = {}
            monthly_sorted = sorted(monthly_sales_dict.keys())
            for i in range(len(monthly_sorted)):
                m = monthly_sorted[i]
                if i == 0:
                    growth_pct[m] = 0.0
                else:
                    prev_m = monthly_sorted[i - 1]
                    prev_val = monthly_sales_dict[prev_m]
                    curr_val = monthly_sales_dict[m]
                    growth_pct[m] = float(((curr_val - prev_val) / prev_val * 100) if prev_val > 0 else 0.0)

            # Revenue Trend (Slope checking)
            trend_direction = "Flat"
            if len(daily_rev) > 1:
                # Simple linear regression slope on daily index
                y = daily_rev.values
                x = np.arange(len(y))
                slope = np.polyfit(x, y, 1)[0]
                if slope > 0.1:
                    trend_direction = "Upward"
                elif slope < -0.1:
                    trend_direction = "Downward"

            trend_data = {
                "monthly_growth": growth_pct,
                "overall_trend": trend_direction,
            }

            # ─────────────────────────────────────────────────────────────────
            # 4. PRODUCTS ANALYSIS
            # ─────────────────────────────────────────────────────────────────
            # Top / Worst Selling Products
            # Group by product
            product_group = df.groupby("product")
            product_revenue = product_group[revenue_col].sum()
            product_quantity = product_group[qty_col].sum() if qty_col in df.columns else product_group.size()

            top_products_rev = product_revenue.nlargest(10)
            worst_products_rev = product_revenue.nsmallest(10)

            product_contribution = (product_revenue / total_revenue * 100) if total_revenue > 0 else (product_revenue * 0)

            top_products_list = []
            for prod, rev in top_products_rev.items():
                qty = float(product_quantity.get(prod, 0.0))
                contrib = float(product_contribution.get(prod, 0.0))
                top_products_list.append({
                    "product": str(prod),
                    "revenue": float(rev),
                    "quantity": qty,
                    "contribution_pct": contrib,
                })

            worst_products_list = []
            for prod, rev in worst_products_rev.items():
                qty = float(product_quantity.get(prod, 0.0))
                contrib = float(product_contribution.get(prod, 0.0))
                worst_products_list.append({
                    "product": str(prod),
                    "revenue": float(rev),
                    "quantity": qty,
                    "contribution_pct": contrib,
                })

            top_lists = {
                "top_products": top_products_list,
                "worst_products": worst_products_list,
            }

            # ─────────────────────────────────────────────────────────────────
            # 5. CUSTOMERS
            # ─────────────────────────────────────────────────────────────────
            customer_count = 0
            repeat_customers = 0
            top_customers_list = []
            customer_revenue_dict = {}

            if "customer" in df.columns:
                non_null_custs = df["customer"].dropna()
                customer_count = int(non_null_custs.nunique())

                # Repeat customers: customers with >1 invoice or >1 transaction lines
                if "invoice" in df.columns:
                    cust_tx = df.groupby("customer")["invoice"].nunique()
                    repeat_customers = int((cust_tx > 1).sum())
                else:
                    cust_tx = df.groupby("customer").size()
                    repeat_customers = int((cust_tx > 1).sum())

                customer_revenue = df.groupby("customer")[revenue_col].sum()
                customer_revenue_dict = {str(k): float(v) for k, v in customer_revenue.items()}

                top_custs = customer_revenue.nlargest(10)
                for cust, rev in top_custs.items():
                    top_customers_list.append({
                        "customer": str(cust),
                        "revenue": float(rev),
                        "percentage": float((rev / total_revenue * 100) if total_revenue > 0 else 0.0),
                    })

            top_lists["top_customers"] = top_customers_list

            kpis["customer_count"] = customer_count
            kpis["repeat_customers"] = repeat_customers

            # ─────────────────────────────────────────────────────────────────
            # 6. INVENTORY
            # ─────────────────────────────────────────────────────────────────
            inventory_value = 0.0
            low_stock_items = []
            overstocked_items = []

            stock_col = "stock" if "stock" in df.columns else ("inventory" if "inventory" in df.columns else None)
            if stock_col and pd.api.types.is_numeric_dtype(df[stock_col]):
                # Inventory Value = stock * cost (fallback to price if no cost)
                inv_val_multiplier = df[cost_col] if cost_col and pd.api.types.is_numeric_dtype(df[cost_col]) else (df[price_col] if price_col else 0.0)
                inventory_value = float((df[stock_col] * inv_val_multiplier).sum())

                # Low stock (less than 10 units)
                # Overstocked (greater than 100 units)
                # Group by product
                latest_stock = df.groupby("product")[stock_col].last()
                for prod, stk in latest_stock.items():
                    val = float(stk)
                    if val < 10:
                        low_stock_items.append({"product": str(prod), "stock": val})
                    elif val > 100:
                        overstocked_items.append({"product": str(prod), "stock": val})

            inventory_metrics = {
                "inventory_value": inventory_value,
                "low_stock_count": len(low_stock_items),
                "overstocked_count": len(overstocked_items),
                "low_stock_list": low_stock_items,
                "overstocked_list": overstocked_items,
            }

            # ─────────────────────────────────────────────────────────────────
            # 7. SUMMARY
            # ─────────────────────────────────────────────────────────────────
            summary = {
                "min_date": df["date"].min().strftime("%Y-%m-%d"),
                "max_date": df["date"].max().strftime("%Y-%m-%d"),
                "days_span": int((df["date"].max() - df["date"].min()).days),
                "product_count": int(df["product"].nunique()),
            }

            report = BusinessAnalyticsReport(
                kpis=kpis,
                charts_data=charts_data,
                summary=summary,
                metrics={
                    "customer_revenue": customer_revenue_dict,
                    "inventory": inventory_metrics,
                },
                top_lists=top_lists,
                trend_data=trend_data,
            )

            logger.info("Deterministic business analytics completed successfully.")

            return AgentOutput(
                data=report.to_dict(),
                metadata={"analytics_report": report.to_dict()},
                status="success",
                errors=[],
            )

        except Exception as exc:
            logger.exception("Unexpected error inside analytics engine")
            return AgentOutput(
                data=None,
                metadata={},
                status="failed",
                errors=[f"Unexpected error during execution: {exc}"],
            )
