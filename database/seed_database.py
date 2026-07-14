#!/usr/bin/env python3
"""
seed_database.py
================================================================================
Database Seeding Script for Autonomous BI Agent.
Generates realistic Indian retail transactional records and seeds them into 
PostgreSQL database via high-performance batch insert operations.

Requirements:
    - psycopg2
    - backend.config.settings (loads DATABASE_URL from .env)

Execution:
    python database/seed_database.py
"""

from __future__ import annotations

import logging
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Resolve project root and load settings
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import psycopg2
import psycopg2.extras
from backend.config.settings import settings

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("db_seeder")

# ─────────────────────────────────────────────────────────────────────────────
# Static Reference Generators
# ─────────────────────────────────────────────────────────────────────────────

INDIAN_CITIES = ["Mumbai", "Delhi", "Bangalore", "Kolkata", "Chennai", "Hyderabad", "Pune", "Ahmedabad", "Jaipur", "Lucknow"]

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

ROLES = [
    ("Store Manager", 45000),
    ("Assistant Manager", 30000),
    ("Senior Billing Cashier", 22000),
    ("Billing Cashier", 18000),
    ("Inventory Supervisor", 20000),
    ("Store Helper", 14000),
    ("Delivery Executive", 16000)
]

PRODUCT_TEMPLATES = {
    "Groceries & Staples": [
        ("Premium Basmati Rice", 90.00, 140.00, 5.00),
        ("Sharbati Atta 10kg", 380.00, 490.00, 0.00),
        ("Refined Sunflower Oil 1L", 110.00, 160.00, 5.00),
        ("Mustard Oil 1L", 130.00, 185.00, 5.00),
        ("Toor Dal (Pigeon Peas) 1kg", 120.00, 175.00, 0.00),
        ("Kabuli Chana 1kg", 110.00, 160.00, 0.00),
        ("lodized Table Salt 1kg", 18.00, 28.00, 0.00),
        ("Turmeric Powder 200g", 35.00, 60.00, 5.00),
        ("Red Chilli Powder 200g", 45.00, 75.00, 5.00),
        ("Garam Masala 100g", 40.00, 68.00, 5.00),
        ("Pure Cow Ghee 1L", 520.00, 690.00, 12.00)
    ],
    "Dairy & Bakery": [
        ("Full Cream Milk 1L", 54.00, 66.00, 0.00),
        ("Salted Butter 500g", 210.00, 275.00, 12.00),
        ("Fresh Curd 400g", 28.00, 42.00, 0.00),
        ("Fresh Curd 200g", 16.00, 25.00, 0.00),
        ("Fresh Curd 1kg", 75.00, 110.00, 0.00),
        ("Paneer (Cottage Cheese) 200g", 65.00, 95.00, 0.00),
        ("Paneer (Cottage Cheese) 500g", 155.00, 220.00, 0.00),
        ("Processed Cheese Slices 200g", 110.00, 165.00, 12.00),
        ("Sliced Sandwich Bread 400g", 25.00, 45.00, 0.00),
        ("Milk Rusk Premium 300g", 42.00, 65.00, 18.00)
    ],
    "Beverages": [
        ("Assam CTC Tea 1kg", 240.00, 360.00, 5.00),
        ("Instant Coffee Gold 100g", 180.00, 290.00, 18.00),
        ("Green Tea Honey Lemon 25tb", 110.00, 175.00, 5.00),
        ("Natural Mineral Water 1L", 10.00, 20.00, 18.00),
        ("Cola Carbonated Soft Drink 500ml", 22.00, 40.00, 28.00),
        ("Cola Carbonated Soft Drink 2L", 60.00, 95.00, 28.00),
        ("Mango Fruit Juice 1L", 55.00, 85.00, 12.00),
        ("Orange Fruit Juice 1L", 55.00, 85.00, 12.00)
    ],
    "Snacks & Packaged Foods": [
        ("Marie Gold Biscuits 250g", 20.00, 35.00, 18.00),
        ("Premium Chocolate Chip Cookies", 35.00, 60.00, 18.00),
        ("Classic Potato Chips Masala", 12.00, 20.00, 18.00),
        ("Haldirams Aloo Bhujia 150g", 22.00, 35.00, 18.00),
        ("Moong Dal Namkeen 150g", 24.00, 38.00, 18.00),
        ("Instant Masala Noodles 4-Pack", 42.00, 60.00, 18.00),
        ("Tomato Ketchup Bottle 1kg", 80.00, 135.00, 12.00),
        ("Eggless Mayonnaise 500g", 90.00, 150.00, 12.00)
    ],
    "Personal Care & Hygiene": [
        ("Beauty Soap Sandalwood 125g", 24.00, 40.00, 18.00),
        ("Antiseptic Liquid Handwash 250ml", 60.00, 99.00, 18.00),
        ("Anti-Dandruff Shampoo 180ml", 85.00, 145.00, 18.00),
        ("Total Protection Toothpaste 150g", 55.00, 95.00, 18.00),
        ("Herbal Hair Oil 200ml", 65.00, 110.00, 18.00),
        ("Shaving Foam Sensitive 200g", 120.00, 199.00, 18.00),
        ("Sandalwood Talcum Powder 100g", 45.00, 75.00, 18.00)
    ],
    "Household & Cleaning": [
        ("Dishwash Detergent Bar 250g", 12.00, 20.00, 18.00),
        ("Dishwash Liquid Gel 250ml", 35.00, 55.00, 18.00),
        ("Floor Cleaner Jasmine 1L", 70.00, 115.00, 18.00),
        ("Surf Powder Active 1kg", 90.00, 140.00, 18.00),
        ("Disinfectant Toilet Cleaner 500ml", 52.00, 89.00, 18.00),
        ("Garbage Bags Medium 30pcs", 45.00, 75.00, 18.00)
    ],
    "Confectionery & Sweets": [
        ("Dairy Milk Silk Chocolate 60g", 45.00, 80.00, 18.00),
        ("Traditional Kaju Katli 250g", 180.00, 275.00, 5.00),
        ("Traditional Kaju Katli 500g", 350.00, 540.00, 5.00),
        ("Assorted Chocolates Pack", 90.00, 150.00, 18.00),
        ("Menthol Hard Candy Bottle", 30.00, 50.00, 18.00)
    ],
    "Baby Care": [
        ("Diapers Pants Medium 32pcs", 280.00, 449.00, 18.00),
        ("Baby Care Wipes 80 Sheets", 65.00, 115.00, 18.00),
        ("No Tears Baby Shampoo 200ml", 95.00, 160.00, 18.00),
        ("Baby Nourishing Lotion 200ml", 85.00, 140.00, 18.00)
    ],
    "Health & Wellness": [
        ("Pure Forest Honey 250g", 75.00, 125.00, 5.00),
        ("Digestive Isabgol Husk 100g", 65.00, 105.00, 5.00),
        ("Herbal Cough Syrup 100ml", 42.00, 70.00, 12.00),
        ("Antiseptic Cream 25g", 25.00, 45.00, 12.00)
    ],
    "Stationery & Utilities": [
        ("Notebook 172 Pages", 22.00, 40.00, 12.00),
        ("Reynolds Fine Carbure Ball Pen", 6.00, 10.00, 12.00),
        ("Permanent Marker Black", 12.00, 20.00, 12.00),
        ("Adhesive Synthetic Glue 100ml", 18.00, 30.00, 12.00)
    ],
    "Electrical & Lighting": [
        ("Syska Bright LED Bulb 9W", 45.00, 89.00, 18.00),
        ("Alkaline AA Batteries 4-Pack", 65.00, 120.00, 18.00),
        ("Syska LED Bulb 12W", 65.00, 119.00, 18.00),
        ("Alkaline AAA Batteries 4-Pack", 65.00, 120.00, 18.00)
    ],
    "Pet Care": [
        ("Dry Dog Food Chicken 1.2kg", 220.00, 360.00, 18.00),
        ("Premium Cat Litter Sand 5L", 180.00, 290.00, 18.00),
        ("Wet Dog Food Gravy 100g", 20.00, 35.00, 18.00)
    ],
    "Fruits & Vegetables": [
        ("Fresh Onions 1kg", 22.00, 35.00, 0.00),
        ("Fresh Potatoes 1kg", 18.00, 28.00, 0.00),
        ("Fresh Tomatoes 1kg", 24.00, 40.00, 0.00),
        ("Fresh Tomatoes 500g", 12.00, 20.00, 0.00),
        ("Banana Robusta 1 Dozen", 35.00, 55.00, 0.00)
    ],
    "Frozen Foods": [
        ("Frozen Green Peas 500g", 45.00, 75.00, 5.00),
        ("Frozen French Fries 450g", 65.00, 110.00, 12.00),
        ("Vanilla Ice Cream Tub 1L", 80.00, 140.00, 18.00),
        ("Chocolate Ice Cream Tub 1L", 95.00, 160.00, 18.00)
    ],
    "Pooja Needs": [
        ("Sandalwood Agarbatti Pack", 30.00, 60.00, 5.00),
        ("Camphor Tablets Container", 22.00, 45.00, 18.00),
        ("Premium Cotton Wicks Pack", 15.00, 30.00, 5.00)
    ]
}

# ─────────────────────────────────────────────────────────────────────────────
# Helper Generators
# ─────────────────────────────────────────────────────────────────────────────

def generate_indian_name() -> str:
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

def generate_phone() -> str:
    return f"+91{random.randint(6000000000, 9999999999)}"

def generate_email(name: str) -> str:
    name_clean = "".join(c for c in name.lower() if c.isalnum())
    return f"{name_clean}{random.randint(10, 999)}@example.com"

# ─────────────────────────────────────────────────────────────────────────────
# Main Database Seeder
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    db_url = settings.DATABASE_URL
    if not db_url:
        logger.error("DATABASE_URL environment variable is empty. Add connection url to .env.")
        sys.exit(1)

    # Clean the DSN for psycopg2 compatibility
    if db_url.startswith("postgresql+psycopg2://"):
        db_url = db_url.replace("postgresql+psycopg2://", "postgresql://", 1)

    # Log database host (obscuring password)
    db_host = db_url.split("@")[-1] if "@" in db_url else db_url
    logger.info(f"Connecting to database at {db_host}...")
    try:
        conn = psycopg2.connect(db_url)
        conn.autocommit = False  # Explicit transactional control
        cur = conn.cursor()
    except Exception as exc:
        logger.error("Failed to connect to database: %s", exc)
        sys.exit(1)

    try:
        # Clean operational/transactional tables for seeder idempotency
        logger.info("Cleaning existing operational table data for a fresh seed...")
        cur.execute("TRUNCATE TABLE sale_items, sales, purchases, inventory, expenses, products, customers, employees, suppliers RESTART IDENTITY CASCADE;")

        # 1. Fetch Lookup Mappings (Categories and Brands loaded by 02_lookup_data.sql)
        cur.execute("SELECT category_id, category_name FROM categories;")
        cat_map = {name: cid for cid, name in cur.fetchall()}
        
        cur.execute("SELECT brand_id, brand_name FROM brands;")
        brand_map = {name: bid for bid, name in cur.fetchall()}

        if not cat_map or not brand_map:
            logger.error("Lookup data empty. Please run '02_lookup_data.sql' before running seeder.")
            sys.exit(1)

        # 2. Seed Employees (~40 employees)
        logger.info("Generating employee roster...")
        employees_data = []
        used_employee_phones = set()
        for i in range(1, 41):
            role_info = random.choice(ROLES)
            name = generate_indian_name()
            while True:
                phone = generate_phone()
                if phone not in used_employee_phones:
                    used_employee_phones.add(phone)
                    break
            employees_data.append((name, role_info[0], phone, role_info[1]))

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO employees (employee_name, role, phone, salary) VALUES %s",
            employees_data
        )
        cur.execute("SELECT employee_id FROM employees;")
        employee_ids = [row[0] for row in cur.fetchall()]

        # 3. Seed Suppliers (~80 suppliers)
        logger.info("Generating suppliers registry...")
        suppliers_data = []
        used_supplier_phones = set()
        for i in range(1, 81):
            sup_name = f"{random.choice(FIRST_NAMES)} {random.choice(['Trading Co.', 'Enterprises', 'Distributors', 'Foods', 'Logistics'])}"
            while True:
                phone = generate_phone()
                if phone not in used_supplier_phones:
                    used_supplier_phones.add(phone)
                    break
            suppliers_data.append((sup_name, phone, random.choice(INDIAN_CITIES)))

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO suppliers (supplier_name, phone, city) VALUES %s",
            suppliers_data
        )
        cur.execute("SELECT supplier_id FROM suppliers;")
        supplier_ids = [row[0] for row in cur.fetchall()]

        # 4. Seed Products (~500 products)
        logger.info("Generating product catalogue...")
        products_data = []
        sku_counter = 1001
        
        # Pull categories, brands lists
        cat_names = list(PRODUCT_TEMPLATES.keys())
        brand_names = list(brand_map.keys())

        # Keep track of generated products to match inventory
        while len(products_data) < 500:
            cat_selected = random.choice(cat_names)
            cat_id = cat_map[cat_selected]
            # Select random item template from this category
            tpl = random.choice(PRODUCT_TEMPLATES[cat_selected])
            
            # Map a brand or unbranded
            brand_selected = random.choice(brand_names) if random.random() > 0.15 else "Local Retail/Unbranded"
            brand_id = brand_map[brand_selected]

            p_name = f"{brand_selected} {tpl[0]}"
            sku = f"SKU-{sku_counter}"
            cost_price = tpl[1]
            selling_price = tpl[2]
            gst_rate = tpl[3]
            
            # Check constraint safety
            cost_price = round(cost_price * random.uniform(0.9, 1.1), 2)
            selling_price = round(selling_price * random.uniform(0.95, 1.15), 2)
            if selling_price < cost_price:
                selling_price = cost_price + round(cost_price * 0.2, 2)
                
            reorder_level = random.choice([5, 10, 15, 20])
            products_data.append((sku, p_name, cat_id, brand_id, cost_price, selling_price, gst_rate, reorder_level))
            sku_counter += 1

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO products (sku, product_name, category_id, brand_id, cost_price, selling_price, gst_rate, reorder_level) VALUES %s",
            products_data
        )
        cur.execute("SELECT product_id, cost_price, selling_price, gst_rate FROM products;")
        products_ref = [
            (row[0], float(row[1]), float(row[2]), float(row[3]))
            for row in cur.fetchall()
        ]
        product_ids = [p[0] for p in products_ref]

        # 5. Seed Customers (~2000 customers)
        logger.info("Generating customer directory...")
        customers_data = []
        used_customer_emails = set()
        used_customer_phones = set()
        for i in range(1, 2001):
            name = generate_indian_name()
            
            email = None
            if random.random() > 0.3:
                while True:
                    email = generate_email(name)
                    if email not in used_customer_emails:
                        used_customer_emails.add(email)
                        break
            
            phone = None
            if random.random() > 0.1:
                while True:
                    phone = generate_phone()
                    if phone not in used_customer_phones:
                        used_customer_phones.add(phone)
                        break
                        
            customers_data.append((name, email, phone, random.choice(INDIAN_CITIES)))

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO customers (customer_name, email, phone, city) VALUES %s",
            customers_data
        )
        cur.execute("SELECT customer_id FROM customers;")
        customer_ids = [row[0] for row in cur.fetchall()]

        # 6. Seed Inventory (for every product)
        logger.info("Initialising store inventory...")
        inventory_data = []
        for pid in product_ids:
            # Random initial stock level
            stock = random.randint(0, 200)
            inventory_data.append((pid, stock))

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO inventory (product_id, stock_level) VALUES %s",
            inventory_data
        )

        # 7. Seed Purchases (~12000 purchases)
        # Distributed over the last 18 months
        logger.info("Generating supplier purchases logs...")
        purchases_data = []
        base_date = datetime.now(timezone.utc) - timedelta(days=540)
        for i in range(1, 12001):
            pid, cost, sell, gst = random.choice(products_ref)
            sid = random.choice(supplier_ids)
            qty = random.randint(10, 100)
            p_date = base_date + timedelta(seconds=random.randint(0, 540 * 86400))
            purchases_data.append((pid, sid, qty, cost, p_date))

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO purchases (product_id, supplier_id, quantity, purchase_price, purchase_date) VALUES %s",
            purchases_data
        )

        # 8. Seed Sales & Sale Items (~25,000 sales, ~70,000 sale_items)
        logger.info("Generating transactional sales log (~25,000 headers)...")
        sales_header_data = []
        
        # Daily distribution, heavier sales on weekends
        sales_dates = []
        total_days = 450
        sales_base = datetime.now(timezone.utc) - timedelta(days=total_days)
        
        for d in range(total_days):
            date_focus = sales_base + timedelta(days=d)
            is_weekend = date_focus.weekday() in (5, 6) # Sat, Sun
            
            # Weekend has double transactions
            num_txs = random.randint(60, 100) if is_weekend else random.randint(30, 55)
            
            # Anomaly setup: add some low sales drops (closed store replica)
            if d in (42, 115, 210, 318):  # specific mock closed days
                num_txs = random.randint(2, 6)
            
            for _ in range(num_txs):
                time_offset = date_focus + timedelta(hours=random.randint(9, 21), minutes=random.randint(0, 59))
                sales_dates.append(time_offset)

        # Truncate dates list to exactly 25,000 entries
        random.shuffle(sales_dates)
        sales_dates = sorted(sales_dates[:25000])

        for idx, s_date in enumerate(sales_dates, 1):
            inv_num = f"INV-{s_date.strftime('%Y%m%d')}-{idx:04d}"
            cid = random.choice(customer_ids)
            eid = random.choice(employee_ids)
            pm = random.choice(["UPI", "UPI", "Cash", "Cash", "Card", "NetBanking"])  # Weighted to UPI/Cash
            sales_header_data.append((inv_num, cid, eid, s_date, pm))

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO sales (invoice_number, customer_id, employee_id, sale_date, payment_method) VALUES %s",
            sales_header_data
        )
        cur.execute("SELECT sale_id FROM sales ORDER BY sale_id;")
        sale_ids = [row[0] for row in cur.fetchall()]

        # Generate Sale Items (~70,000 rows, avg ~2.8 items per invoice)
        logger.info("Generating transaction lines (~70,000 items)...")
        sale_items_data = []
        for sid in sale_ids:
            # Basket size distribution: 1 to 5 items
            basket_size = random.choice([1, 1, 2, 2, 2, 3, 3, 4, 5])
            
            # Prevent duplicate products in the same invoice
            selected_p_refs = random.sample(products_ref, basket_size)
            for p_ref in selected_p_refs:
                pid, cost, sell, gst = p_ref
                qty = random.choice([1, 1, 1, 2, 2, 3, 5])
                
                # Check for GST amount calculation
                unit_price = sell
                # Apply random discount occasionally
                disc = 0.00
                if random.random() > 0.85:
                    disc = round(unit_price * qty * random.choice([0.05, 0.10, 0.15]), 2)
                    
                gst_amount = round(((unit_price * qty) - disc) * (gst / 100.0), 2)
                sale_items_data.append((sid, pid, qty, unit_price, gst_amount, disc))

        # Perform fast batch insertion for items
        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, gst_amount, discount) VALUES %s",
            sale_items_data
        )

        # 9. Seed Expenses (~15 months of static operating expenses)
        logger.info("Generating operational store expenses...")
        expenses_data = []
        exp_base = datetime.now().date() - timedelta(days=450)
        
        # Monthly operating costs
        for m in range(16):
            month_date = exp_base + timedelta(days=m*30)
            # Salaries: 40 employees at regular payroll
            expenses_data.append((month_date, "Salaries", 185000.00, f"Payroll for Month {m+1}"))
            # Rent
            expenses_data.append((month_date, "Rent", 3500.00, "Commercial lease rent"))
            # Electricity
            expenses_data.append((month_date, "Electricity", random.randint(12000, 18000), "Electricity bill"))
            # Internet/Water
            expenses_data.append((month_date, "Internet", 2500.00, "Broadband connection"))
            expenses_data.append((month_date, "Water", 1200.00, "Water utility charges"))
            # Marketing & Misc
            if random.random() > 0.5:
                expenses_data.append((month_date, "Marketing", random.randint(5000, 15000), "Local flyer printing and banners"))
            expenses_data.append((month_date, "Miscellaneous", random.randint(2000, 6000), "Pooja supplies and cleaning consumables"))

        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO expenses (expense_date, category, amount, description) VALUES %s",
            expenses_data
        )

        # Commit transaction
        logger.info("Commiting transaction to PostgreSQL...")
        conn.commit()
        logger.info("✅ Seeding successfully completed! Seeder populated 100k+ total rows.")

    except Exception as exc:
        conn.rollback()
        logger.exception("❌ Seeding failed. Transaction rolled back: %s", exc)
        sys.exit(1)
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    main()
