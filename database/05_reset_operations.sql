-- =============================================================================
-- 05_RESET_OPERATIONS.SQL
-- Reset Database Tables, Sequences, and Truncate Scripts
-- =============================================================================

-- ── 1. CLEAN RESET (TRUNCATE ALL TABLES WITH SEQUENCES RESET) ─────────────────
-- Truncates data in correct dependency order (child tables first, or using CASCADE)
-- Resets auto-increment identity sequence columns back to 1.

TRUNCATE TABLE 
    sale_items,
    sales,
    purchases,
    inventory,
    expenses,
    products,
    customers,
    employees,
    suppliers,
    brands,
    categories
RESTART IDENTITY CASCADE;

-- ── 2. DROP ALL DATABASE VIEWS ────────────────────────────────────────────────
DROP VIEW IF EXISTS vw_profit_analysis;
DROP VIEW IF EXISTS vw_supplier_summary;
DROP VIEW IF EXISTS vw_inventory_status;
DROP VIEW IF EXISTS vw_customer_summary;
DROP VIEW IF EXISTS vw_top_products;
DROP VIEW IF EXISTS vw_monthly_sales;
DROP VIEW IF EXISTS vw_daily_sales;

-- ── 3. DROP ALL DATABASE TABLES ──────────────────────────────────────────────
DROP TABLE IF EXISTS expenses;
DROP TABLE IF EXISTS purchases;
DROP TABLE IF EXISTS sale_items;
DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS suppliers;
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS brands;
DROP TABLE IF EXISTS categories;


SELECT COUNT(*) FROM customers;
