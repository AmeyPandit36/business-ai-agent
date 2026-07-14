"""
Autonomous Business Intelligence Agent — Simulator Configuration
================================================================

Centralised simulator config variables to avoid hardcoded values.
Enables fine-tuning of footfall, events, popularity, and categories.
"""

from __future__ import annotations

# --- Random & Deterministic defaults ---
DEFAULT_RANDOM_SEED: int | None = None

# --- Store Hours & Footfall distribution ---
STORE_OPEN_HOUR = 9   # 9:00 AM
STORE_CLOSE_HOUR = 21 # 9:00 PM

# Weight distribution for customer visits per hour (9 AM to 9 PM)
# Index matches (hour - STORE_OPEN_HOUR)
HOURLY_TRAFFIC_WEIGHTS = [
    0.05,  # 09:00 - 10:00
    0.06,  # 10:00 - 11:00
    0.08,  # 11:00 - 12:00
    0.12,  # 12:00 - 13:00 (Lunch rush)
    0.14,  # 13:00 - 14:00 (Lunch rush)
    0.07,  # 14:00 - 15:00
    0.06,  # 15:00 - 16:00
    0.08,  # 16:00 - 17:00
    0.11,  # 17:00 - 18:00 (Evening rush)
    0.13,  # 18:00 - 19:00 (Evening rush)
    0.07,  # 19:00 - 20:00
    0.03,  # 20:00 - 21:00
]

# --- Base Daily Customer Visits ---
WEEKDAY_FOOTFALL_RANGE = (35, 60)
WEEKEND_FOOTFALL_RANGE = (70, 110)

# --- Conversion & Shopping Habit Parameters ---
BASE_CONVERSION_RATE = 0.58  # 58% of visitors buy something
LOYALTY_VISIT_PROBABILITY = 0.75 # Repeat loyal customers check-in probability
NEW_CUSTOMER_PROBABILITY = 0.15 # Chance of attracting a brand new customer on any day

# Customer evolution factors
LOYALTY_DECREASE_STOCKOUT = 0.05   # Stockouts decrease loyalty/return rate
LOYALTY_INCREASE_SALE = 0.02       # Successful purchases increase loyalty
MIN_LOYALTY = 0.10
MAX_LOYALTY = 0.95

# Customer lifecycle thresholds (in days since last purchase)
CUSTOMER_DORMANT_DAYS = 60    # Customer becomes dormant after 60 days without a purchase
CUSTOMER_INACTIVE_DAYS = 120  # Customer becomes inactive after 120 days without a purchase

# AOV evolution parameters
AOV_DRIFT_FACTOR = 0.03       # AOV shifts by ±3% per visit based on basket value
AOV_MIN = 100.0
AOV_MAX = 8000.0

# --- Seasonal Multipliers ---
SEASON_MULTIPLIERS = {
    "Spring": 1.0,
    "Summer": 0.9,     # Summer heat drops footfall slightly
    "Monsoon": 0.8,    # Heavy rains keep people indoors
    "Festive": 1.25,   # Pre-winter/festive season boost
}

# Seasonal product category modifiers
SEASONAL_CATEGORY_MODIFIERS = {
    "Summer": {
        "Beverages": 1.4,
        "Fruits & Vegetables": 1.15,
        "Confectionery & Sweets": 0.8
    },
    "Monsoon": {
        "Beverages": 1.1,  # tea/coffee demand
        "Fruits & Vegetables": 0.9,
        "Household & Cleaning": 1.15  # moisture cleaning
    },
    "Festive": {
        "Confectionery & Sweets": 1.8,
        "Pooja Needs": 2.2,
        "Groceries & Staples": 1.3
    },
    "Spring": {
        "Household & Cleaning": 1.25,
        "Baby Care": 1.0
    }
}

# --- Product Category Default Popularity Weights ---
CATEGORY_POPULARITY_WEIGHTS = {
    "Groceries & Staples": 1.5,
    "Dairy & Bakery": 1.4,
    "Beverages": 1.1,
    "Snacks & Packaged Foods": 1.2,
    "Personal Care & Hygiene": 0.7,
    "Household & Cleaning": 0.8,
    "Confectionery & Sweets": 0.9,
    "Baby Care": 0.5,
    "Health & Wellness": 0.4,
    "Stationery & Utilities": 0.3,
    "Electrical & Lighting": 0.2,
    "Pet Care": 0.3,
    "Fruits & Vegetables": 1.3,
    "Frozen Foods": 0.6,
    "Pooja Needs": 0.4
}

# Basket size distribution probabilities (1 to 6 items)
BASKET_SIZE_PROBS = [0.25, 0.30, 0.20, 0.13, 0.08, 0.04]

# Item quantity distribution probabilities (1, 2, 3, 4, 5+ units)
ITEM_QTY_PROBS = [0.65, 0.20, 0.08, 0.04, 0.03]

# --- Payments & Discounts ---
PAYMENT_METHOD_WEIGHTS = {
    "UPI": 0.45,
    "Cash": 0.25,
    "Card": 0.20,
    "NetBanking": 0.10
}

DISCOUNT_PROBABILITY = 0.12
DISCOUNT_RATE_CHOICES = [0.05, 0.10, 0.15]  # 5%, 10%, 15%

# --- Restocking & Lead Times ---
SUP_LEAD_TIME_MIN = 2  # Days
SUP_LEAD_TIME_MAX = 5  # Days
RESTOCK_MULTIPLIER = 5  # Reorder quantity = reorder_level * RESTOCK_MULTIPLIER

# --- Supplier Reliability ---
# Maps supplier_id % len(SUPPLIER_RELIABILITY_TIERS) → reliability tier
SUPPLIER_RELIABILITY_TIERS = [
    {"name": "Reliable",         "on_time_prob": 0.95, "max_delay_days": 1},
    {"name": "Standard",         "on_time_prob": 0.82, "max_delay_days": 2},
    {"name": "Unreliable",       "on_time_prob": 0.65, "max_delay_days": 4},
]

# --- Business State Feedback ---
# Low inventory fraction that triggers a footfall penalty
LOW_INVENTORY_THRESHOLD = 0.25      # < 25% of products at healthy stock → penalty
LOW_INVENTORY_FOOTFALL_PENALTY = 0.90  # 10% footfall reduction

# Promotion recency boost: within N days of a promo end, footfall is still boosted
PROMO_RECENCY_BOOST_DAYS = 3
PROMO_RECENCY_BOOST_MULT = 1.08

# --- Daily Occasional Business Events ---
BUSINESS_EVENTS = {
    "None": {
        "probability": 0.80,
        "traffic_mod": 1.0,
        "conv_mod": 1.0,
        "desc": "Normal business operations."
    },
    "Heavy Rain": {
        "probability": 0.08,
        "traffic_mod": 0.60,
        "conv_mod": 0.95,
        "desc": "Monsoon downpour reduces footfall."
    },
    "Power Outage": {
        "probability": 0.02,
        "traffic_mod": 0.85,
        "conv_mod": 0.70,  # billing terminals offline
        "desc": "Outage halts operations for 2 hours."
    },
    "Staff Shortage": {
        "probability": 0.04,
        "traffic_mod": 1.0,
        "conv_mod": 0.85,  # longer queues reduce conversion
        "desc": "Two cashiers absent; checkout delays."
    },
    "Competitor Promotion": {
        "probability": 0.04,
        "traffic_mod": 0.75,
        "conv_mod": 1.0,
        "desc": "Nearby supermarket runs discount festival."
    },
    "Inventory Damage": {
        "probability": 0.02,
        "traffic_mod": 1.0,
        "conv_mod": 1.0,
        "desc": "Water pipe leak in store room damages stock."
    }
}
