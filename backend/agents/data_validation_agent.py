"""
Autonomous Business Intelligence Agent — Business Validation Agent
===================================================================

Deterministic, read-only data validation agent for retail business datasets.
Executes dataset-level checks and retail business logical checks (pricing,
quantity, dates, revenue, tax, inventory) after the cleaning phase.

This agent NEVER modifies the data. It produces a detailed validation report
and computes an overall data quality score.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from backend.agents.base_agent import AgentInput, AgentOutput, BaseAgent

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RuleResult:
    """Represents the outcome of a single validation rule check.

    Attributes:
        rule_name:   Identifier for the rule (e.g. "negative_price").
        description: Friendly description of the rule check.
        passed:      True if the dataset passes this rule, False otherwise.
        severity:    "error" (critical logical failure) or "warning" (suspicious anomaly).
        message:     Detail of the violation (empty if passed).
        affected_count: Number of records violating the rule.
    """

    rule_name: str
    description: str
    passed: bool
    severity: str  # "error" | "warning" | "info"
    message: str
    affected_count: int


class DataValidationAgent(BaseAgent):
    """Business validation agent enforcing retail logical rules on cleaned data."""

    @property
    def name(self) -> str:
        return "DataValidationAgent"

    async def validate_input(self, agent_input: AgentInput) -> bool:
        """Verify that the input payload contains a pandas DataFrame."""
        if agent_input is None or not isinstance(agent_input.data, pd.DataFrame):
            logger.warning("Validation failed: input is not a pandas DataFrame")
            return False
        return True

    async def execute(self, agent_input: AgentInput) -> AgentOutput:
        """Perform read-only business validation checks on the cleaned DataFrame.

        Args:
            agent_input: The AgentInput containing cleaned DataFrame.

        Returns:
            AgentOutput containing validation report in metadata.
        """
        if not await self.validate_input(agent_input):
            return AgentOutput(
                data=None,
                metadata={},
                status="failed",
                errors=["Input validation failed. Expected pandas DataFrame."],
            )

        df = agent_input.data
        rules: list[RuleResult] = []

        # --- Rule 1: Empty Dataset Check ---
        if df.empty:
            rules.append(
                RuleResult(
                    rule_name="empty_dataset",
                    description="Checks if the dataset contains any records.",
                    passed=False,
                    severity="error",
                    message="Dataset contains 0 rows.",
                    affected_count=0,
                )
            )
            # Short-circuit further checks if empty
            report = self._assemble_report(rules, df)
            return AgentOutput(
                data=df,
                metadata={"validation_report": report},
                status="success",
                errors=[],
            )
        else:
            rules.append(
                RuleResult(
                    rule_name="empty_dataset",
                    description="Checks if the dataset contains any records.",
                    passed=True,
                    severity="error",
                    message="",
                    affected_count=0,
                )
            )

        # --- Rule 2: Duplicate Columns Check ---
        has_dup_cols = len(df.columns) != len(set(df.columns))
        rules.append(
            RuleResult(
                rule_name="duplicate_columns",
                description="Checks for duplicate column headers in the schema.",
                passed=not has_dup_cols,
                severity="error",
                message="Dataset has duplicate column names." if has_dup_cols else "",
                affected_count=len(df.columns) - len(set(df.columns)) if has_dup_cols else 0,
            )
        )

        # --- Rule 3: Missing Required Business Concepts ---
        # A valid retail dataset should have at least: date, product, and total revenue or pricing/qty
        cols = set(df.columns)
        has_critical_concepts = ("date" in cols) and ("product" in cols) and (
            ("amount" in cols) or ("price" in cols and "quantity" in cols)
        )
        rules.append(
            RuleResult(
                rule_name="missing_business_concepts",
                description="Checks if required concepts (date, product, pricing/quantity/amount) exist.",
                passed=has_critical_concepts,
                severity="error",
                message="Missing critical columns: 'date', 'product' or financial/quantity columns." if not has_critical_concepts else "",
                affected_count=0,
            )
        )

        # --- Rule 4: Missing Primary Identifiers ---
        # Checks if key columns like invoice or product contain null/blank values
        primary_nulls = 0
        null_details = []
        for p_col in ["invoice", "product"]:
            if p_col in df.columns:
                nulls = int(df[p_col].isna().sum())
                if nulls > 0:
                    primary_nulls += nulls
                    null_details.append(f"'{p_col}' has {nulls} missing values")

        rules.append(
            RuleResult(
                rule_name="missing_primary_identifiers",
                description="Checks for null values in primary identifiers (invoice, product).",
                passed=primary_nulls == 0,
                severity="error",
                message="; ".join(null_details) if primary_nulls > 0 else "",
                affected_count=primary_nulls,
            )
        )

        # --- Rule 5: Duplicate Invoice Inconsistencies ---
        # Invoices should map consistently to dates and customers.
        invoice_dup_violations = 0
        if "invoice" in df.columns:
            # Check if same invoice has different customers
            if "customer" in df.columns:
                cust_grouped = df.groupby("invoice")["customer"].nunique()
                invoice_dup_violations += int((cust_grouped > 1).sum())
            # Check if same invoice has different dates
            if "date" in df.columns:
                date_grouped = df.groupby("invoice")["date"].nunique()
                invoice_dup_violations += int((date_grouped > 1).sum())

        rules.append(
            RuleResult(
                rule_name="duplicate_invoice_anomalies",
                description="Checks if the same Invoice No is linked to conflicting Customers or Dates.",
                passed=invoice_dup_violations == 0,
                severity="warning",
                message=f"Detected {invoice_dup_violations} invoice numbers with inconsistent metadata." if invoice_dup_violations > 0 else "",
                affected_count=invoice_dup_violations,
            )
        )

        # --- Rule 6: Price - Negative Price ---
        if "price" in df.columns and pd.api.types.is_numeric_dtype(df["price"]):
            neg_prices = int((df["price"] < 0).sum())
            rules.append(
                RuleResult(
                    rule_name="negative_price",
                    description="Verify there are no negative values in unit price.",
                    passed=neg_prices == 0,
                    severity="error",
                    message=f"Found {neg_prices} rows with negative unit prices." if neg_prices > 0 else "",
                    affected_count=neg_prices,
                )
            )
        else:
            rules.append(RuleResult("negative_price", "Verify there are no negative values in unit price.", True, "error", "", 0))

        # --- Rule 7: Price - Zero Selling Price ---
        if "price" in df.columns and pd.api.types.is_numeric_dtype(df["price"]):
            zero_prices = int((df["price"] == 0).sum())
            rules.append(
                RuleResult(
                    rule_name="zero_price",
                    description="Verify selling price is not zero.",
                    passed=zero_prices == 0,
                    severity="warning",
                    message=f"Found {zero_prices} rows with a selling price of 0.0." if zero_prices > 0 else "",
                    affected_count=zero_prices,
                )
            )
        else:
            rules.append(RuleResult("zero_price", "Verify selling price is not zero.", True, "warning", "", 0))

        # --- Rule 8: Price - Extremely High Values ---
        if "price" in df.columns and pd.api.types.is_numeric_dtype(df["price"]):
            high_prices = int((df["price"] > 10000).sum())
            rules.append(
                RuleResult(
                    rule_name="extremely_high_price",
                    description="Flags units priced over 10,000.",
                    passed=high_prices == 0,
                    severity="warning",
                    message=f"Detected {high_prices} items with unit prices above 10,000." if high_prices > 0 else "",
                    affected_count=high_prices,
                )
            )
        else:
            rules.append(RuleResult("extremely_high_price", "Flags units priced over 10,000.", True, "warning", "", 0))

        # --- Rule 9: Price - Cost greater than Selling Price ---
        cost_cols = [c for c in df.columns if c in ["cost", "unit_cost"]]
        price_cols = [c for c in df.columns if c in ["price", "unit_price"]]
        cost_greater = 0
        if cost_cols and price_cols:
            c_col = cost_cols[0]
            p_col = price_cols[0]
            if pd.api.types.is_numeric_dtype(df[c_col]) and pd.api.types.is_numeric_dtype(df[p_col]):
                cost_greater = int((df[c_col] > df[p_col]).sum())

        rules.append(
            RuleResult(
                rule_name="cost_exceeds_selling_price",
                description="Checks if cost price is greater than selling price.",
                passed=cost_greater == 0,
                severity="warning",
                message=f"Detected {cost_greater} items where unit cost exceeds unit selling price." if cost_greater > 0 else "",
                affected_count=cost_greater,
            )
        )

        # --- Rule 10: Quantity - Negative Quantity ---
        if "quantity" in df.columns and pd.api.types.is_numeric_dtype(df["quantity"]):
            neg_qty = int((df["quantity"] < 0).sum())
            rules.append(
                RuleResult(
                    rule_name="negative_quantity",
                    description="Verify there are no negative sold quantities.",
                    passed=neg_qty == 0,
                    severity="error",
                    message=f"Found {neg_qty} rows with negative quantities." if neg_qty > 0 else "",
                    affected_count=neg_qty,
                )
            )
        else:
            rules.append(RuleResult("negative_quantity", "Verify there are no negative sold quantities.", True, "error", "", 0))

        # --- Rule 11: Quantity - Extremely Large Quantity ---
        if "quantity" in df.columns and pd.api.types.is_numeric_dtype(df["quantity"]):
            high_qty = int((df["quantity"] > 10000).sum())
            rules.append(
                RuleResult(
                    rule_name="extremely_large_quantity",
                    description="Flags transaction lines with quantities over 10,000.",
                    passed=high_qty == 0,
                    severity="warning",
                    message=f"Detected {high_qty} transactions with quantity exceeding 10,000." if high_qty > 0 else "",
                    affected_count=high_qty,
                )
            )
        else:
            rules.append(RuleResult("extremely_large_quantity", "Flags transaction lines with quantities over 10,000.", True, "warning", "", 0))

        # --- Rule 12: Dates - Future Dates ---
        future_dates = 0
        if "date" in df.columns and pd.api.types.is_datetime64_any_dtype(df["date"]):
            if getattr(df["date"].dtype, "tz", None) is not None:
                now = datetime.now(timezone.utc)
            else:
                now = datetime.now()
            future_dates = int((df["date"] > now).sum())

        rules.append(
            RuleResult(
                rule_name="future_dates",
                description="Checks if transaction dates exist in the future.",
                passed=future_dates == 0,
                severity="error",
                message=f"Found {future_dates} transaction records with future dates." if future_dates > 0 else "",
                affected_count=future_dates,
            )
        )

        # --- Rule 13: Dates - Impossible Dates (NaT) ---
        null_dates = 0
        if "date" in df.columns:
            null_dates = int(df["date"].isna().sum())

        rules.append(
            RuleResult(
                rule_name="impossible_dates",
                description="Verify date columns do not contain unparseable date values (NaT).",
                passed=null_dates == 0,
                severity="error",
                message=f"Found {null_dates} rows with unparseable or blank dates." if null_dates > 0 else "",
                affected_count=null_dates,
            )
        )

        # --- Rule 14: Dates - Range Anomalies ---
        date_range_anomaly = False
        range_msg = ""
        if "date" in df.columns and pd.api.types.is_datetime64_any_dtype(df["date"]) and not df["date"].dropna().empty:
            min_date = df["date"].min()
            max_date = df["date"].max()
            span_days = (max_date - min_date).days
            if span_days > (365 * 10):  # More than 10 years date span
                date_range_anomaly = True
                range_msg = f"Dataset dates span more than 10 years ({span_days} days)."
            elif min_date.year < 2000:
                date_range_anomaly = True
                range_msg = f"Dataset contains old dates prior to year 2000 ({min_date.strftime('%Y-%m-%d')})."

        rules.append(
            RuleResult(
                rule_name="date_range_anomalies",
                description="Identifies suspiciously wide date ranges or very old database stamps.",
                passed=not date_range_anomaly,
                severity="warning",
                message=range_msg,
                affected_count=1 if date_range_anomaly else 0,
            )
        )

        # --- Rule 15: Revenue - Negative Revenue ---
        rev_col = "amount" if "amount" in df.columns else ("total_amount" if "total_amount" in df.columns else None)
        neg_rev = 0
        if rev_col and pd.api.types.is_numeric_dtype(df[rev_col]):
            neg_rev = int((df[rev_col] < 0).sum())

        rules.append(
            RuleResult(
                rule_name="negative_revenue",
                description="Verify there are no negative values in total revenue / amount.",
                passed=neg_rev == 0,
                severity="error",
                message=f"Found {neg_rev} rows with negative revenues." if neg_rev > 0 else "",
                affected_count=neg_rev,
            )
        )

        # --- Rule 16: Revenue - Zero Revenue Rows ---
        zero_rev = 0
        if rev_col and pd.api.types.is_numeric_dtype(df[rev_col]):
            zero_rev = int((df[rev_col] == 0).sum())

        rules.append(
            RuleResult(
                rule_name="zero_revenue",
                description="Checks if any transactions produced zero total revenue.",
                passed=zero_rev == 0,
                severity="warning",
                message=f"Found {zero_rev} rows showing 0.0 total revenue." if zero_rev > 0 else "",
                affected_count=zero_rev,
            )
        )

        # --- Rule 17: GST - Invalid Percentages ---
        invalid_gst = 0
        if "gst" in df.columns and pd.api.types.is_numeric_dtype(df["gst"]):
            # Check if GST is a percentage (e.g. > 30% is suspicious, or negative is invalid)
            invalid_gst = int(((df["gst"] < 0) | (df["gst"] > 30)).sum())

        rules.append(
            RuleResult(
                rule_name="invalid_gst_percentages",
                description="Validates that GST rates fall between 0% and 30%.",
                passed=invalid_gst == 0,
                severity="warning",
                message=f"Detected {invalid_gst} transactions with suspicious GST values." if invalid_gst > 0 else "",
                affected_count=invalid_gst,
            )
        )

        # --- Rule 18: Inventory - Negative Stock ---
        neg_stock = 0
        stock_cols = [c for c in df.columns if c in ["stock", "inventory", "stock_level", "inventory_level"]]
        if stock_cols:
            s_col = stock_cols[0]
            if pd.api.types.is_numeric_dtype(df[s_col]):
                neg_stock = int((df[s_col] < 0).sum())

        rules.append(
            RuleResult(
                rule_name="negative_stock",
                description="Identifies negative values in inventory levels.",
                passed=neg_stock == 0,
                severity="error",
                message=f"Found {neg_stock} records reporting negative inventory counts." if neg_stock > 0 else "",
                affected_count=neg_stock,
            )
        )

        # --- Rule 19: Customer - Blank Customer Names ---
        blank_cust = 0
        if "customer" in df.columns:
            # Check for nulls, blanks or empty strings
            blank_cust = int(df["customer"].isna().sum()) + int((df["customer"] == "").sum())

        rules.append(
            RuleResult(
                rule_name="blank_customer_names",
                description="Checks for blank customer identifiers in transactional registers.",
                passed=blank_cust == 0,
                severity="warning",
                message=f"Found {blank_cust} transactional rows with missing customer designations." if blank_cust > 0 else "",
                affected_count=blank_cust,
            )
        )

        # --- Rule 20: Supplier - Blank Supplier Names ---
        blank_supp = 0
        if "supplier" in df.columns:
            blank_supp = int(df["supplier"].isna().sum()) + int((df["supplier"] == "").sum())

        rules.append(
            RuleResult(
                rule_name="blank_supplier_names",
                description="Checks for missing supplier attributes in purchases.",
                passed=blank_supp == 0,
                severity="warning",
                message=f"Found {blank_supp} purchase items with missing supplier details." if blank_supp > 0 else "",
                affected_count=blank_supp,
            )
        )

        # --- Assemble Report ---
        report = self._assemble_report(rules, df)
        logger.info("Validation completed. Overall quality score: %d", report["quality_score"])

        return AgentOutput(
            data=df,
            metadata={"validation_report": report},
            status="success",
            errors=[],
        )

    def _assemble_report(self, rules: list[RuleResult], df: pd.DataFrame) -> dict[str, Any]:
        """Aggregate rule checks, compute quality score, and assemble report.

        Errors subtract 25 points, warnings subtract 10 points. Critical schema
        or structure failures subtract 50 points. Scores are clamped between 0 and 100.
        """
        errors = [r.message for r in rules if not r.passed and r.severity == "error"]
        warnings = [r.message for r in rules if not r.passed and r.severity == "warning"]

        passed_rules = [
            {"rule": r.rule_name, "description": r.description} for r in rules if r.passed
        ]
        failed_rules = [
            {
                "rule": r.rule_name,
                "description": r.description,
                "severity": r.severity,
                "message": r.message,
                "affected_records": r.affected_count,
            }
            for r in rules
            if not r.passed
        ]

        # Score calculation
        score = 100
        for r in rules:
            if not r.passed:
                if r.rule_name in ["empty_dataset", "missing_business_concepts", "missing_primary_identifiers"]:
                    score -= 50
                elif r.severity == "error":
                    score -= 25
                elif r.severity == "warning":
                    score -= 10

        score = max(0, min(100, score))

        summary = {
            "total_rules_checked": len(rules),
            "passed_count": len(passed_rules),
            "failed_count": len(failed_rules),
            "critical_errors_count": len(errors),
            "warnings_count": len(warnings),
            "row_count": len(df),
            "column_count": len(df.columns),
        }

        return {
            "quality_score": score,
            "errors": errors,
            "warnings": warnings,
            "passed_rules": passed_rules,
            "failed_rules": failed_rules,
            "validation_summary": summary,
        }
