"""
Autonomous Business Intelligence Agent — Sales Generator
========================================================

Generates hourly sales transaction records (sales and sale_items)
based on product weights, customer preferences, lifecycle stage,
and stock constraints.
"""

from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Dict, Any, List, Tuple, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.tables import Product, Category, Employee, Sale, SaleItem
from backend.simulator.customer_generator import CustomerGenerator
import backend.simulator.simulation_config as config


class SalesGenerator:
    """Simulates realistic point-of-sale transactions and invoice lines."""

    @staticmethod
    def get_product_popularity_weights(products: List[Product]) -> Dict[int, float]:
        """
        Assigns deterministic popularity weights based on category and product ID.
        """
        weights = {}
        for p in products:
            cat_name    = p.category.category_name
            cat_weight  = config.CATEGORY_POPULARITY_WEIGHTS.get(cat_name, 1.0)
            # Sub-category variation: make certain products more popular
            product_factor = 1.0 + ((p.product_id % 5) * 0.3)
            # Staple (low-price) products get higher volume
            price_factor = 1.0
            if float(p.selling_price) < 100.0:
                price_factor = 1.5
            elif float(p.selling_price) > 500.0:
                price_factor = 0.6
            weights[p.product_id] = cat_weight * product_factor * price_factor
        return weights

    @classmethod
    def generate_sales_for_day(
        cls,
        session: Session,
        target_date: date,
        visiting_customers: list[Any],
        calendar_context: Dict[str, Any],
        active_event: str,
        current_stock: Dict[int, int]
    ) -> Tuple[List[Sale], List[Dict[str, Any]], Dict[str, Any]]:
        """
        Simulates individual transactions for the day.

        Improvements over v1:
        - Basket size is adjusted by customer lifecycle basket_bias.
        - Product selection weights are driven by seeded RNG (reproducible).
        - Discount and GST are always randomized per item.
        - Shortages realistically reduce basket, not revenue.
        """
        products  = list(session.scalars(select(Product).join(Category)).all())
        employees = list(session.scalars(select(Employee)).all())

        if not products:
            raise ValueError("No products found in the database. Cannot run sales simulation.")

        base_weights  = cls.get_product_popularity_weights(products)
        employee_ids  = [e.employee_id for e in employees] if employees else [None]

        sales_to_insert    = []
        sale_items_details = []

        stats = {
            "converted_sales":   0,
            "total_sales_amount": 0.0,
            "total_sales_items":  0,
            "shortages_occurred": 0,
            "items_sold":         0,
        }

        invoice_seq = 1

        for customer in visiting_customers:
            # 1. Fetch persistent habits (includes lifecycle, basket_bias)
            habit = CustomerGenerator.get_customer_habit(
                session, customer.customer_id, target_date
            )

            # 2. Conversion probability gate
            conversion_prob = habit["loyalty"]
            event_info = config.BUSINESS_EVENTS.get(active_event, {})
            if "conv_mod" in event_info:
                conversion_prob *= event_info["conv_mod"]

            if random.random() > conversion_prob:
                continue  # Visitor leaves without buying

            # 3. Create Sale Header
            stats["converted_sales"] += 1
            invoice_number = f"INV-{target_date.strftime('%Y%m%d')}-{invoice_seq:04d}"
            invoice_seq += 1

            # Simulate transaction hour using hourly traffic weights
            hours_range  = list(range(config.STORE_OPEN_HOUR, config.STORE_CLOSE_HOUR))
            chosen_hour  = random.choices(hours_range, weights=config.HOURLY_TRAFFIC_WEIGHTS)[0]

            # Power Outage: no billing 2–4 PM, shift to evening
            if active_event == "Power Outage" and chosen_hour in (14, 15):
                chosen_hour = random.choice([17, 18, 19, 20])

            sale_time     = time(chosen_hour, random.randint(0, 59), random.randint(0, 59))
            sale_datetime = datetime.combine(target_date, sale_time).replace(tzinfo=timezone.utc)

            # Payment method: 70% use stored preference, 30% random
            if random.random() < 0.70:
                payment_method = habit["payment_preference"]
            else:
                pm_methods = list(config.PAYMENT_METHOD_WEIGHTS.keys())
                pm_weights = list(config.PAYMENT_METHOD_WEIGHTS.values())
                payment_method = random.choices(pm_methods, weights=pm_weights)[0]

            sale_obj = Sale(
                invoice_number=invoice_number,
                customer_id=customer.customer_id,
                employee_id=random.choice(employee_ids),
                sale_date=sale_datetime,
                payment_method=payment_method
            )
            session.add(sale_obj)
            session.flush()  # gets sale_id

            # 4. Generate Sale Items
            # Basket size adjusted by lifecycle bias
            sizes       = list(range(1, 7))
            basket_size = random.choices(sizes, weights=config.BASKET_SIZE_PROBS)[0]
            bias        = habit.get("basket_bias", 0)
            basket_size = max(1, min(6, basket_size + bias))

            # Product weights: base + customer preference + seasonal modifier
            pref_category     = habit["preferred_category"]
            seasonal_modifiers = calendar_context.get("category_modifiers", {})

            adjusted_products = []
            adjusted_weights  = []

            for p in products:
                weight = base_weights[p.product_id]
                if p.category.category_name == pref_category:
                    weight *= 2.5
                if p.category.category_name in seasonal_modifiers:
                    weight *= seasonal_modifiers[p.category.category_name]
                adjusted_products.append(p)
                adjusted_weights.append(weight)

            # Select unique items weighted
            basket_size    = min(basket_size, len(adjusted_products))
            selected_products = []
            selected_ids      = set()

            while len(selected_products) < basket_size:
                p_choice = random.choices(adjusted_products, weights=adjusted_weights)[0]
                if p_choice.product_id not in selected_ids:
                    selected_ids.add(p_choice.product_id)
                    selected_products.append(p_choice)

            invoice_total = 0.0

            for product in selected_products:
                pid = product.product_id

                # Check inventory stock
                available_stock = current_stock.get(pid, 0)
                if available_stock <= 0:
                    stats["shortages_occurred"] += 1
                    continue

                # Choose quantity — lifecycle-biased customers may buy more
                qtys = list(range(1, 6))
                qty  = random.choices(qtys, weights=config.ITEM_QTY_PROBS)[0]

                # Cap to available stock
                if qty > available_stock:
                    stats["shortages_occurred"] += 1
                    qty = available_stock

                # Deduct local stock
                current_stock[pid] -= qty
                stats["items_sold"] += qty

                unit_price = float(product.selling_price)

                # Promotional discount — always computed via seeded RNG
                discount = 0.0
                if calendar_context.get("is_promo_active", False) or random.random() < config.DISCOUNT_PROBABILITY:
                    disc_rate = random.choice(config.DISCOUNT_RATE_CHOICES)
                    discount  = round(unit_price * qty * disc_rate, 2)

                # GST Calculation
                gst_rate      = float(product.gst_rate)
                taxable_amount = (unit_price * qty) - discount
                gst_amount     = round(taxable_amount * (gst_rate / 100.0), 2)
                item_total     = taxable_amount

                item_obj = SaleItem(
                    sale_id=sale_obj.sale_id,
                    product_id=pid,
                    quantity=qty,
                    unit_price=Decimal(str(unit_price)),
                    gst_amount=Decimal(str(gst_amount)),
                    discount=Decimal(str(discount))
                )
                session.add(item_obj)
                invoice_total          += item_total
                stats["total_sales_items"] += qty

                sale_items_details.append({
                    "invoice":    invoice_number,
                    "sku":        product.sku,
                    "product":    product.product_name,
                    "quantity":   qty,
                    "unit_price": unit_price,
                    "discount":   discount,
                    "gst":        gst_amount,
                    "item_total": item_total,
                    "lifecycle":  habit["lifecycle"],
                })

            stats["total_sales_amount"] += invoice_total
            sales_to_insert.append(sale_obj)

        stats["total_sales_amount"] = round(stats["total_sales_amount"], 2)
        stats["average_order_value"] = (
            round(stats["total_sales_amount"] / stats["converted_sales"], 2)
            if stats["converted_sales"] > 0 else 0.0
        )

        return sales_to_insert, sale_items_details, stats
