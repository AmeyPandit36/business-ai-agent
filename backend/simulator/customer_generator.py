"""
Autonomous Business Intelligence Agent — Customer Generator
===========================================================

Generates daily footfall and manages persistent customer habits and profiles.
Evolves customer preferences based on their actual database sales history.

Customer Lifecycle Stages:
    - New:      0 purchases
    - Regular:  1–5 purchases
    - Loyal:    6–15 purchases, last purchase < 30 days ago
    - Dormant:  > CUSTOMER_DORMANT_DAYS days since last purchase
    - Inactive: > CUSTOMER_INACTIVE_DAYS days since last purchase
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session

from backend.models.tables import Customer, Sale, SaleItem, Product, Category
import backend.simulator.simulation_config as config

# Static lists for generating new customer profiles (Indian retail context)
FIRST_NAMES = [
    "Rajesh", "Amit", "Sanjay", "Ravi", "Anil", "Sunil", "Vijay", "Deepak", "Manoj", "Ramesh",
    "Suresh", "Vikram", "Ajay", "Arun", "Sandeep", "Alok", "Prakash", "Karan", "Rahul", "Gaurav",
    "Priya", "Sunita", "Anjali", "Kiran", "Neha", "Pooja", "Aarti", "Jyoti", "Meena", "Ritu",
    "Deepika", "Kavita", "Suman", "Shweta", "Preeti", "Monika", "Rekha", "Divya", "Swati", "Rashmi"
]

LAST_NAMES = [
    "Kumar", "Sharma", "Singh", "Gupta", "Patel", "Shah", "Mehta", "Joshi", "Verma", "Sen",
    "Das", "Nair", "Reddy", "Rao", "Choudhury", "Bose", "Mishra", "Pandey", "Dwivedi", "Trivedi",
    "Kulkarni", "Deshmukh", "Jadhav", "Shinde", "Patil", "Saxena", "Roy", "Bannerjee", "Yadav", "Prasad"
]

INDIAN_CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Kolkata", "Chennai",
    "Hyderabad", "Pune", "Ahmedabad", "Jaipur", "Lucknow"
]


def _get_lifecycle_stage(visit_count: int, days_since_last: Optional[int]) -> str:
    """Determine a customer's lifecycle stage from their purchase history."""
    if visit_count == 0:
        return "New"
    if days_since_last is None:
        return "New"
    if days_since_last > config.CUSTOMER_INACTIVE_DAYS:
        return "Inactive"
    if days_since_last > config.CUSTOMER_DORMANT_DAYS:
        return "Dormant"
    if visit_count >= 6 and days_since_last <= 30:
        return "Loyal"
    return "Regular"


class CustomerGenerator:
    """Simulates daily customer volume and determines shopping profiles."""

    @staticmethod
    def calculate_footfall(
        dt: date,
        calendar_context: Dict[str, Any],
        weather: str,
        active_event: str,
        business_state: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Calculate total customer traffic (visits) for the day.
        Incorporates calendar, weather, events, and business state feedback.
        """
        is_weekend = dt.weekday() in (5, 6)  # Saturday, Sunday

        # Base traffic range
        if is_weekend:
            base_min, base_max = config.WEEKEND_FOOTFALL_RANGE
        else:
            base_min, base_max = config.WEEKDAY_FOOTFALL_RANGE

        base_traffic = random.randint(base_min, base_max)

        # Apply calendar multipliers
        season_mult       = calendar_context.get("season_mult", 1.0)
        festival_mult     = calendar_context.get("festival_mult", 1.0)
        anniversary_mult  = calendar_context.get("anniversary_mult", 1.0)
        promo_mult        = calendar_context.get("promo_mult", 1.0)

        # Weather modifier
        weather_mult = 0.75 if weather == "Rainy" else 1.0

        # Event modifier
        event_info = config.BUSINESS_EVENTS.get(active_event, {})
        event_mult = event_info.get("traffic_mod", 1.0)

        # Business state feedback: low inventory → customers sense empty shelves
        state_mult = 1.0
        if business_state:
            if business_state.get("low_inventory_fraction", 0) > config.LOW_INVENTORY_THRESHOLD:
                state_mult *= config.LOW_INVENTORY_FOOTFALL_PENALTY

            # Recency boost from a recent promotion that just ended
            days_since_promo = business_state.get("days_since_last_promo", 999)
            if 0 < days_since_promo <= config.PROMO_RECENCY_BOOST_DAYS:
                state_mult *= config.PROMO_RECENCY_BOOST_MULT

        traffic = int(
            base_traffic
            * season_mult
            * festival_mult
            * anniversary_mult
            * promo_mult
            * weather_mult
            * event_mult
            * state_mult
        )
        return max(5, traffic)

    @staticmethod
    def get_or_create_customers(
        session: Session,
        total_visits: int,
        promotion_active: bool,
        target_date: Optional[date] = None
    ) -> List[Customer]:
        """
        Selects a list of customers visiting today.
        - Active/loyal customers are more likely to return.
        - Dormant customers are less likely to return.
        - Promotions increase repeat customer proportion.
        """
        # Fetch existing customers from DB
        existing_customers = list(session.scalars(select(Customer)).all())
        visiting_customers = []

        # Partition by lifecycle stage if we have a target_date for recency
        if target_date and existing_customers:
            active_pool = []
            dormant_pool = []
            inactive_pool = []

            # We do a lightweight classification using the DB query below
            for cust in existing_customers:
                # Simple heuristic: we won't query each here — use customer_id hash
                # Full recency is done in get_customer_habit which is called during sales
                # For selection, use a deterministic tier based on customer_id
                tier = cust.customer_id % 10
                if tier < 6:          # 60 % → "active"
                    active_pool.append(cust)
                elif tier < 9:        # 30% → "dormant"
                    dormant_pool.append(cust)
                else:                 # 10% → "inactive"
                    inactive_pool.append(cust)
        else:
            active_pool = existing_customers
            dormant_pool = []
            inactive_pool = []

        # Determine return rates
        repeat_rate = config.LOYALTY_VISIT_PROBABILITY
        if promotion_active:
            repeat_rate = min(0.92, repeat_rate + 0.15)

        for _ in range(total_visits):
            if existing_customers and random.random() < repeat_rate:
                # Weight toward active customers; dormant/inactive can still visit
                pool_roll = random.random()
                if inactive_pool and pool_roll < 0.03:
                    cust = random.choice(inactive_pool)
                elif dormant_pool and pool_roll < 0.15:
                    cust = random.choice(dormant_pool)
                elif active_pool:
                    cust = random.choice(active_pool)
                else:
                    cust = random.choice(existing_customers)
                visiting_customers.append(cust)
            else:
                # Generate new customer
                name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
                phone = f"+91{random.randint(6000000000, 9999999999)}"
                email_clean = "".join(c for c in name.lower() if c.isalnum())
                email = f"{email_clean}{random.randint(10, 9999)}@example.com"
                city = random.choice(INDIAN_CITIES)

                # Check uniqueness constraints
                stmt_check = select(Customer).where(
                    (Customer.email == email) | (Customer.phone == phone)
                )
                existing_c = session.scalar(stmt_check)

                if existing_c:
                    visiting_customers.append(existing_c)
                    existing_customers.append(existing_c)
                    active_pool.append(existing_c)
                else:
                    new_cust = Customer(
                        customer_name=name,
                        email=email,
                        phone=phone,
                        city=city
                    )
                    session.add(new_cust)
                    session.flush()  # assigns customer_id inside transaction

                    visiting_customers.append(new_cust)
                    existing_customers.append(new_cust)
                    active_pool.append(new_cust)

        return visiting_customers

    @staticmethod
    def get_customer_habit(
        session: Session,
        customer_id: int,
        target_date: Optional[date] = None
    ) -> Dict[str, Any]:
        """
        Queries customer transaction history to build a persistent, evolving profile.

        Customer Evolution:
        - Loyalty / conversion probability increases with purchase count.
        - Dormant/inactive customers have reduced conversion probability.
        - AOV drifts based on their actual average item spend.
        - Preferred category is determined from most-purchased category.
        - Lifecycle stage gates upsell probability and basket size bias.
        """
        default_categories = list(config.CATEGORY_POPULARITY_WEIGHTS.keys())
        default_preferred_category = random.choice(default_categories)
        default_payment = random.choice(list(config.PAYMENT_METHOD_WEIGHTS.keys()))
        default_aov = 500.0
        default_loyalty = config.BASE_CONVERSION_RATE

        # Query visit count and average item-level spend
        query = select(
            func.count(func.distinct(Sale.sale_id)),
            func.avg(SaleItem.quantity * SaleItem.unit_price - SaleItem.discount),
            func.max(Sale.sale_date)
        ).select_from(Sale).join(
            SaleItem, SaleItem.sale_id == Sale.sale_id
        ).where(Sale.customer_id == customer_id)

        res = session.execute(query).first()
        visit_count   = int(res[0]) if res and res[0] is not None else 0
        avg_spent     = float(res[1]) if res and res[1] is not None else default_aov
        last_sale_dt  = res[2] if res and res[2] is not None else None

        # Calculate days since last purchase
        days_since_last: Optional[int] = None
        if last_sale_dt:
            ref_date = target_date or date.today()
            if isinstance(last_sale_dt, datetime):
                days_since_last = (ref_date - last_sale_dt.date()).days
            elif isinstance(last_sale_dt, date):
                days_since_last = (ref_date - last_sale_dt).days

        # Determine lifecycle stage
        lifecycle = _get_lifecycle_stage(visit_count, days_since_last)

        preferred_cat = default_preferred_category
        pref_payment  = default_payment

        if visit_count > 0:
            # Most-purchased category
            cat_query = (
                select(Category.category_name, func.count(SaleItem.sale_item_id))
                .select_from(SaleItem)
                .join(Sale, Sale.sale_id == SaleItem.sale_id)
                .join(Product, Product.product_id == SaleItem.product_id)
                .join(Category, Category.category_id == Product.category_id)
                .where(Sale.customer_id == customer_id)
                .group_by(Category.category_name)
                .order_by(func.count(SaleItem.sale_item_id).desc())
                .limit(1)
            )
            cat_res = session.execute(cat_query).first()
            if cat_res:
                preferred_cat = cat_res[0]

            # Most-used payment method
            pay_query = (
                select(Sale.payment_method, func.count(Sale.sale_id))
                .where(Sale.customer_id == customer_id)
                .group_by(Sale.payment_method)
                .order_by(func.count(Sale.sale_id).desc())
                .limit(1)
            )
            pay_res = session.execute(pay_query).first()
            if pay_res:
                pref_payment = pay_res[0]

        # --- Loyalty / conversion probability with lifecycle modifiers ---
        base_loyalty = min(
            config.MAX_LOYALTY,
            config.MIN_LOYALTY + (visit_count * config.LOYALTY_INCREASE_SALE)
        )

        lifecycle_loyalty_mod = {
            "New":      0.90,
            "Regular":  1.00,
            "Loyal":    1.10,
            "Dormant":  0.70,   # haven't visited in a while
            "Inactive": 0.45,   # very unlikely to convert
        }
        loyalty = min(
            config.MAX_LOYALTY,
            base_loyalty * lifecycle_loyalty_mod.get(lifecycle, 1.0)
        )

        # --- AOV drift: clamp within realistic range ---
        avg_spent = max(config.AOV_MIN, min(config.AOV_MAX, avg_spent))

        # --- Basket size bias based on lifecycle ---
        basket_bias = {
            "New":      -1,   # smaller baskets for new customers
            "Regular":   0,
            "Loyal":    +1,   # loyal customers buy more
            "Dormant":  -1,
            "Inactive": -2,
        }.get(lifecycle, 0)

        return {
            "loyalty":            loyalty,
            "preferred_category": preferred_cat,
            "avg_spent":          avg_spent,
            "payment_preference": pref_payment,
            "visit_count":        visit_count,
            "lifecycle":          lifecycle,
            "days_since_last":    days_since_last,
            "basket_bias":        basket_bias,
        }
