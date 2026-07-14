-- =============================================================================
-- SUPABASE_003_VIEWS.SQL
-- DDL Analytical Views for Business Intelligence Reports
-- =============================================================================
-- Paste this into the Supabase SQL Editor AFTER running supabase_002_lookup_data.sql
-- =============================================================================

-- ── 1. VW_DAILY_SALES ────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_daily_sales AS
SELECT
    CAST(s.sale_date AS DATE) AS sale_date,
    COUNT(DISTINCT s.sale_id) AS total_transactions,
    SUM(si.quantity) AS total_items_sold,
    SUM(si.quantity * si.unit_price) AS gross_revenue,
    SUM(si.discount) AS total_discount,
    SUM(si.gst_amount) AS total_gst_collected,
    SUM((si.quantity * si.unit_price) - si.discount + si.gst_amount) AS net_revenue,
    AVG((si.quantity * si.unit_price) - si.discount + si.gst_amount) AS avg_basket_size
FROM sales s
JOIN sale_items si ON s.sale_id = si.sale_id
GROUP BY CAST(s.sale_date AS DATE);

-- ── 2. VW_MONTHLY_SALES ──────────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_monthly_sales AS
WITH monthly_totals AS (
    SELECT
        DATE_TRUNC('month', s.sale_date) AS sale_month,
        COUNT(DISTINCT s.sale_id) AS total_transactions,
        SUM((si.quantity * si.unit_price) - si.discount + si.gst_amount) AS net_revenue
    FROM sales s
    JOIN sale_items si ON s.sale_id = si.sale_id
    GROUP BY DATE_TRUNC('month', s.sale_date)
)
SELECT
    sale_month,
    total_transactions,
    net_revenue,
    LAG(net_revenue) OVER (ORDER BY sale_month) AS prev_month_revenue,
    CASE 
        WHEN LAG(net_revenue) OVER (ORDER BY sale_month) > 0 
        THEN ROUND(((net_revenue - LAG(net_revenue) OVER (ORDER BY sale_month)) / LAG(net_revenue) OVER (ORDER BY sale_month) * 100), 2)
        ELSE NULL 
    END AS mom_growth_pct
FROM monthly_totals;

-- ── 3. VW_TOP_PRODUCTS ───────────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_top_products AS
SELECT
    p.product_id,
    p.sku,
    p.product_name,
    c.category_name,
    b.brand_name,
    SUM(si.quantity) AS total_quantity_sold,
    SUM((si.quantity * si.unit_price) - si.discount) AS gross_sales_value,
    SUM(si.gst_amount) AS gst_collected,
    SUM((si.quantity * si.unit_price) - si.discount + si.gst_amount) AS net_sales_value,
    DENSE_RANK() OVER (ORDER BY SUM((si.quantity * si.unit_price) - si.discount + si.gst_amount) DESC) AS sales_rank
FROM sale_items si
JOIN products p ON si.product_id = p.product_id
JOIN categories c ON p.category_id = c.category_id
JOIN brands b ON p.brand_id = b.brand_id
GROUP BY p.product_id, p.sku, p.product_name, c.category_name, b.brand_name;

-- ── 4. VW_CUSTOMER_SUMMARY ──────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_customer_summary AS
SELECT
    c.customer_id,
    c.customer_name,
    c.city,
    COUNT(DISTINCT s.sale_id) AS total_orders,
    SUM((si.quantity * si.unit_price) - si.discount + si.gst_amount) AS lifetime_value,
    AVG((si.quantity * si.unit_price) - si.discount + si.gst_amount) AS average_order_value,
    MAX(s.sale_date) AS last_purchase_date,
    CASE 
        WHEN SUM((si.quantity * si.unit_price) - si.discount + si.gst_amount) >= 15000 THEN '⭐ VIP'
        WHEN COUNT(DISTINCT s.sale_id) >= 5 THEN 'Repeat Customer'
        ELSE 'One-Time Customer'
    END AS customer_segment
FROM customers c
LEFT JOIN sales s ON c.customer_id = s.customer_id
LEFT JOIN sale_items si ON s.sale_id = si.sale_id
GROUP BY c.customer_id, c.customer_name, c.city;

-- ── 5. VW_INVENTORY_STATUS ───────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_inventory_status AS
SELECT
    p.product_id,
    p.sku,
    p.product_name,
    c.category_name,
    b.brand_name,
    COALESCE(i.stock_level, 0) AS current_stock,
    p.reorder_level,
    CASE 
        WHEN COALESCE(i.stock_level, 0) = 0 THEN '❌ Out of Stock'
        WHEN COALESCE(i.stock_level, 0) <= p.reorder_level THEN '⚠️ Reorder Low Stock'
        WHEN COALESCE(i.stock_level, 0) >= 120 THEN '📦 Overstocked'
        ELSE '✅ Healthy'
    END AS stock_status,
    COALESCE(i.stock_level, 0) * p.cost_price AS stock_valuation_cost,
    COALESCE(i.stock_level, 0) * p.selling_price AS stock_valuation_retail,
    i.last_restocked_at
FROM products p
JOIN categories c ON p.category_id = c.category_id
JOIN brands b ON p.brand_id = b.brand_id
LEFT JOIN inventory i ON p.product_id = i.product_id;

-- ── 6. VW_SUPPLIER_SUMMARY ───────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_supplier_summary AS
SELECT
    sup.supplier_id,
    sup.supplier_name,
    sup.city,
    COUNT(DISTINCT pur.purchase_id) AS total_orders_placed,
    COUNT(DISTINCT pur.product_id) AS distinct_products_supplied,
    SUM(pur.quantity) AS total_units_purchased,
    SUM(pur.quantity * pur.purchase_price) AS total_spend_amount
FROM suppliers sup
LEFT JOIN purchases pur ON sup.supplier_id = pur.supplier_id
GROUP BY sup.supplier_id, sup.supplier_name, sup.city;

-- ── 7. VW_PROFIT_ANALYSIS ────────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_profit_analysis AS
WITH product_sales AS (
    SELECT
        DATE_TRUNC('month', s.sale_date) AS analysis_month,
        si.product_id,
        SUM(si.quantity) AS qty_sold,
        SUM((si.quantity * si.unit_price) - si.discount) AS gross_revenue_collected
    FROM sales s
    JOIN sale_items si ON s.sale_id = si.sale_id
    GROUP BY DATE_TRUNC('month', s.sale_date), si.product_id
),
monthly_expenses AS (
    SELECT
        DATE_TRUNC('month', expense_date) AS expense_month,
        SUM(amount) AS total_operating_expenses
    FROM expenses
    GROUP BY DATE_TRUNC('month', expense_date)
)
SELECT
    ps.analysis_month,
    p.product_name,
    cat.category_name,
    ps.qty_sold,
    ps.gross_revenue_collected AS revenue,
    (ps.qty_sold * p.cost_price) AS cost_of_goods_sold,
    ps.gross_revenue_collected - (ps.qty_sold * p.cost_price) AS gross_profit,
    ROUND((ps.gross_revenue_collected - (ps.qty_sold * p.cost_price)) / NULLIF(ps.gross_revenue_collected, 0) * 100, 2) AS gross_margin_pct
FROM product_sales ps
JOIN products p ON ps.product_id = p.product_id
JOIN categories cat ON p.category_id = cat.category_id;
