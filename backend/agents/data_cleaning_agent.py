"""
Autonomous Business Intelligence Agent — Data Cleaning Agent
==============================================================

Deterministic, business-aware data cleaning agent for retail business datasets.
Standardises column names, normalises text and numeric values, parses dates,
identifies invalid values, and generates a structured cleaning report.

This agent NEVER modifies the original DataFrame; it always works on a copy.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from backend.agents.base_agent import AgentInput, AgentOutput, BaseAgent

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Business-aware column variations mapping to canonical names
# ---------------------------------------------------------------------------
CONCEPT_VARIATIONS: dict[str, list[str]] = {
    "invoice": [
        "invoice",
        "invoiceno",
        "invoicenumber",
        "invoice_no",
        "invoice_number",
        "bill",
        "billno",
        "billnumber",
        "bill_no",
        "bill_number",
        "invoiceid",
        "billid",
        "receipt",
        "receiptno",
        "receiptnumber",
        "receipt_no",
        "receipt_number",
    ],
    "product": [
        "product",
        "productname",
        "product_name",
        "item",
        "itemname",
        "item_name",
        "goods",
        "productid",
        "itemid",
        "sku",
        "description",
    ],
    "customer": [
        "customer",
        "customername",
        "customer_name",
        "client",
        "clientname",
        "client_name",
        "buyer",
        "customerid",
        "clientid",
    ],
    "supplier": [
        "supplier",
        "suppliername",
        "supplier_name",
        "vendor",
        "vendorname",
        "vendor_name",
        "supplierid",
        "vendorid",
    ],
    "price": [
        "price",
        "unitprice",
        "unit_price",
        "rate",
        "cost",
        "unitcost",
        "unit_cost",
        "priceperunit",
        "price_per_unit",
    ],
    "quantity": [
        "quantity",
        "qty",
        "quantitysold",
        "quantity_sold",
        "qty_sold",
        "units",
        "unitssold",
        "units_sold",
        "volume",
        "items_count",
    ],
    "gst": [
        "gst",
        "tax",
        "vat",
        "gstamount",
        "gst_amount",
        "taxamount",
        "tax_amount",
        "vatamount",
        "vat_amount",
        "cgst",
        "sgst",
        "igst",
    ],
    "date": [
        "date",
        "timestamp",
        "datetime",
        "invoicedate",
        "invoice_date",
        "billdate",
        "bill_date",
        "transactiondate",
        "transaction_date",
        "createdat",
        "created_at",
        "time",
    ],
    "amount": [
        "amount",
        "totalamount",
        "total_amount",
        "total",
        "salesamount",
        "sales_amount",
        "sales",
        "linetotal",
        "line_total",
        "subtotal",
        "grandtotal",
        "grand_total",
    ],
}


def _normalize_string(val: str) -> str:
    """Normalize a string to lowercase with alphanumeric characters only."""
    return re.sub(r"[^a-z0-9]", "", val.lower())


def _to_snake_case(name: str) -> str:
    """Convert column names to standardised lowercase with underscores.

    Example: "Invoice No." -> "invoice_no"
    """
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()
    # Replace non-alphanumeric characters with underscores
    clean = re.sub(r"[^a-z0-9_]+", "_", s2)
    # Strip leading/trailing underscores and redundant multiple underscores
    return re.sub(r"_+", "_", clean).strip("_")


class DataCleaningAgent(BaseAgent):
    """Deterministic Business-Aware Retail Data Cleaning Agent.

    Standardises structure, checks column naming against common retail variants,
    cleans numeric/date data, checks business logical constraints, and outputs
    a detailed cleaning report.
    """

    @property
    def name(self) -> str:
        return "DataCleaningAgent"

    async def validate_input(self, agent_input: AgentInput) -> bool:
        """Verify that the input payload contains a pandas DataFrame."""
        if agent_input is None or not isinstance(agent_input.data, pd.DataFrame):
            logger.warning("Validation failed: input is not a pandas DataFrame")
            return False
        if agent_input.data.empty:
            logger.warning("Validation failed: input DataFrame is empty")
            return False
        return True

    async def execute(self, agent_input: AgentInput) -> AgentOutput:
        """Run the data cleaning pipeline on a copy of the input DataFrame.

        Args:
            agent_input: The AgentInput containing raw DataFrame.

        Returns:
            AgentOutput containing cleaned DataFrame and a metadata report.
        """
        if not await self.validate_input(agent_input):
            return AgentOutput(
                data=None,
                metadata={},
                status="failed",
                errors=["Input validation failed. Expected non-empty pandas DataFrame."],
            )

        try:
            df = agent_input.data.copy()
            initial_rows, initial_cols = df.shape

            # Initialise cleaning report metrics
            rows_removed = 0
            columns_removed: list[str] = []
            duplicates_removed = 0
            columns_renamed: dict[str, str] = {}
            null_values_handled: dict[str, int] = {}
            invalid_values_found: dict[str, int] = {}
            date_conversions: list[str] = []
            data_type_conversions: dict[str, dict[str, str]] = {}
            warnings: list[str] = []

            # 1. Remove completely empty rows
            empty_rows_mask = df.isna().all(axis=1)
            empty_rows_count = int(empty_rows_mask.sum())
            if empty_rows_count > 0:
                df = df[~empty_rows_mask]
                rows_removed += empty_rows_count
                logger.info("Removed %d completely empty rows", empty_rows_count)

            # 2. Remove completely empty columns
            empty_cols = [col for col in df.columns if df[col].isna().all()]
            if empty_cols:
                df = df.drop(columns=empty_cols)
                columns_removed.extend([str(c) for c in empty_cols])
                logger.info("Removed %d completely empty columns: %s", len(empty_cols), empty_cols)

            # 3. Remove duplicate rows
            duplicate_mask = df.duplicated()
            duplicate_count = int(duplicate_mask.sum())
            if duplicate_count > 0:
                df = df.drop_duplicates()
                duplicates_removed += duplicate_count
                logger.info("Removed %d duplicate rows", duplicate_count)

            # 4. Standardise & Rename Column Names (snake_case + business mapping)
            original_columns = list(df.columns)
            new_columns_map: dict[str, str] = {}

            for col in original_columns:
                snake_name = _to_snake_case(str(col))
                normalized_col = _normalize_string(str(col))

                # Business-aware variation matching
                matched_concept = None
                for concept, variations in CONCEPT_VARIATIONS.items():
                    # Check exact match or check if normalized variation matches normalized column
                    if normalized_col in variations or any(v == normalized_col for v in variations):
                        matched_concept = concept
                        break

                target_name = matched_concept if matched_concept else snake_name

                # Prevent duplicates during renaming
                temp_name = target_name
                counter = 1
                while temp_name in new_columns_map.values():
                    temp_name = f"{target_name}_{counter}"
                    counter += 1

                new_columns_map[str(col)] = temp_name

            df = df.rename(columns=new_columns_map)
            for orig, renamed in new_columns_map.items():
                if orig != renamed:
                    columns_renamed[orig] = renamed

            # 5. Trim whitespace and normalise text case for string columns
            for col in df.columns:
                if pd.api.types.is_object_dtype(df[col]):
                    # Safe check if all/most elements are strings
                    try:
                        # Trim whitespace
                        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)
                        # Normalize text case to Title Case if it's text category (e.g. products, customers, suppliers)
                        if col in ["product", "customer", "supplier"]:
                            df[col] = df[col].apply(lambda x: x.title() if isinstance(x, str) else x)
                    except Exception as exc:
                        warnings.append(f"Could not standardise text in column '{col}': {exc}")

            # 6. Convert obvious numeric columns (price, quantity, gst, amount)
            numeric_concepts = ["price", "quantity", "gst", "amount"]
            for col in df.columns:
                # Find matching concept
                matched_numeric = False
                for c in numeric_concepts:
                    if col == c or col.startswith(f"{c}_"):
                        matched_numeric = True
                        break

                if matched_numeric:
                    orig_dtype = str(df[col].dtype)
                    if not pd.api.types.is_numeric_dtype(df[col]):
                        try:
                            # Clean string values: strip currency symbols, commas, trailing percent, etc.
                            cleaned_series = df[col].astype(str).str.replace(
                                r"[^\d.-]", "", regex=True
                            )
                            converted = pd.to_numeric(cleaned_series, errors="coerce")

                            # Track conversions where conversion succeeded
                            null_count_after = int(converted.isna().sum())
                            null_count_before = int(df[col].isna().sum())

                            # Fill na values with 0.0 for numeric columns
                            converted = converted.fillna(0.0)

                            df[col] = converted
                            data_type_conversions[col] = {
                                "from": orig_dtype,
                                "to": str(df[col].dtype),
                            }

                            # Log handled nulls if any were introduced or handled
                            handled = null_count_after - null_count_before
                            if handled > 0:
                                null_values_handled[col] = handled
                                warnings.append(
                                    f"Column '{col}' contained {handled} non-numeric values that were set to 0.0"
                                )

                        except Exception as exc:
                            warnings.append(f"Failed to convert column '{col}' to numeric: {exc}")
                    else:
                        # Already numeric, but handle existing nulls
                        nulls = int(df[col].isna().sum())
                        if nulls > 0:
                            df[col] = df[col].fillna(0.0)
                            null_values_handled[col] = nulls

            # 7. Convert date columns
            for col in df.columns:
                if col == "date" or col.startswith("date_"):
                    orig_dtype = str(df[col].dtype)
                    try:
                        # Attempt to parse date
                        parsed_dates = pd.to_datetime(df[col], errors="coerce")
                        null_before = int(df[col].isna().sum())
                        null_after = int(parsed_dates.isna().sum())

                        df[col] = parsed_dates
                        date_conversions.append(col)
                        data_type_conversions[col] = {
                            "from": orig_dtype,
                            "to": str(df[col].dtype),
                        }

                        # Log invalid formats handled as nulls
                        handled = null_after - null_before
                        if handled > 0:
                            null_values_handled[col] = handled
                            warnings.append(
                                f"Column '{col}' contained {handled} unparseable date values set to NaT"
                            )

                    except Exception as exc:
                        warnings.append(f"Failed to convert column '{col}' to datetime: {exc}")

            # 8. Detect invalid business values
            for col in df.columns:
                # 8.1 Price/Amount/GST/Quantity should be non-negative
                is_numeric_concept = False
                for c in ["price", "amount", "gst", "quantity"]:
                    if col == c or col.startswith(f"{c}_"):
                        is_numeric_concept = True
                        break

                if is_numeric_concept and pd.api.types.is_numeric_dtype(df[col]):
                    negatives = int((df[col] < 0).sum())
                    if negatives > 0:
                        invalid_values_found[col] = negatives
                        warnings.append(
                            f"Column '{col}' contains {negatives} negative values."
                        )

                # 8.2 Dates should not be in the future
                if (col == "date" or col.startswith("date_")) and pd.api.types.is_datetime64_any_dtype(df[col]):
                    if getattr(df[col].dtype, "tz", None) is not None:
                        now = datetime.now(timezone.utc)
                    else:
                        now = datetime.now()
                    future_dates = int((df[col] > now).sum())
                    if future_dates > 0:
                        invalid_values_found[col] = future_dates
                        warnings.append(
                            f"Column '{col}' contains {future_dates} future-dated records."
                        )

            # Final size check
            final_rows, final_cols = df.shape

            report = {
                "initial_rows": initial_rows,
                "final_rows": final_rows,
                "rows_removed": rows_removed,
                "columns_removed": columns_removed,
                "duplicates_removed": duplicates_removed,
                "columns_renamed": columns_renamed,
                "null_values_handled": null_values_handled,
                "invalid_values_found": invalid_values_found,
                "date_conversions": date_conversions,
                "data_type_conversions": data_type_conversions,
                "warnings": warnings,
            }

            logger.info("Cleaning pipeline executed successfully on %s", agent_input.metadata.get("filename", "unknown"))

            return AgentOutput(
                data=df,
                metadata={"cleaning_report": report},
                status="success",
                errors=[],
            )

        except Exception as exc:
            logger.exception("Unexpected error inside cleaning pipeline")
            return AgentOutput(
                data=None,
                metadata={},
                status="failed",
                errors=[f"Unexpected error during execution: {exc}"],
            )
