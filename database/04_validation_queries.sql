-- =============================================================================
-- 04_VALIDATION_QUERIES.SQL
-- Quality Audits and Business Rule Verification Queries
-- =============================================================================

-- ── 1. DUPLICATE INVOICES ────────────────────────────────────────────────────
-- Find invoice numbers that are duplicated (empty or multiple records)
SELECT invoice_number, COUNT(*) AS occurrences
FROM sales
GROUP BY invoice_number
HAVING COUNT(*) > 1;

-- ── 2. FUTURE DATES ──────────────────────────────────────────────────────────
-- Find sales transactions dated in the future compared to current server timestamp
SELECT sale_id, invoice_number, sale_date, CURRENT_TIMESTAMP AS server_time
FROM sales
WHERE sale_date > CURRENT_TIMESTAMP;

-- Find purchase invoices dated in the future
SELECT purchase_id, product_id, purchase_date, CURRENT_TIMESTAMP AS server_time
FROM purchases
WHERE purchase_date > CURRENT_TIMESTAMP;

-- ── 3. NEGATIVE INVENTORY levels ─────────────────────────────────────────────
-- Highlight products with negative stock balances (should be blocked by schema constraints)
SELECT product_id, stock_level
FROM inventory
WHERE stock_level < 0;

-- ── 4. PRODUCTS NEVER SOLD ───────────────────────────────────────────────────
-- Find products that have zero record in sale_items (dead stock)
SELECT p.product_id, p.sku, p.product_name, p.selling_price
FROM products p
LEFT JOIN sale_items si ON p.product_id = si.product_id
WHERE si.sale_item_id IS NULL;

-- ── 5. PRODUCTS BELOW REORDER LEVEL ──────────────────────────────────────────
-- Highlight items that are low in stock and need replenishment
SELECT p.sku, p.product_name, i.stock_level, p.reorder_level
FROM products p
JOIN inventory i ON p.product_id = i.product_id
WHERE i.stock_level <= p.reorder_level;

-- ── 6. INVALID GST RATES ──────────────────────────────────────────────────────
-- Check for products with non-standard GST rates (not 0, 5, 12, 18, or 28 percent)
SELECT product_id, sku, product_name, gst_rate
FROM products
WHERE gst_rate NOT IN (0.00, 5.00, 12.00, 18.00, 28.00);

-- ── 7. SELLING PRICE BELOW COST PRICE ────────────────────────────────────────
-- Identify catalog entries configured to sell at a loss (selling_price < cost_price)
SELECT product_id, sku, product_name, cost_price, selling_price, (selling_price - cost_price) AS unit_loss
FROM products
WHERE selling_price < cost_price;

-- ── 8. ORPHAN SALE ITEMS ─────────────────────────────────────────────────────
-- Identify sale items references pointing to a non-existent sale header (failsafe check)
SELECT si.sale_item_id, si.sale_id, si.product_id
FROM sale_items si
LEFT JOIN sales s ON si.sale_id = s.sale_id
WHERE s.sale_id IS NULL;

-- ── 9. DUPLICATE CUSTOMERS ───────────────────────────────────────────────────
-- Find customer accounts sharing the same email or phone number
SELECT email, COUNT(*) AS duplicate_count
FROM customers
WHERE email IS NOT NULL AND email <> ''
GROUP BY email
HAVING COUNT(*) > 1;

SELECT phone, COUNT(*) AS duplicate_count
FROM customers
WHERE phone IS NOT NULL AND phone <> ''
GROUP BY phone
HAVING COUNT(*) > 1;

-- ── 10. MISSING MANDATORY VALUES ─────────────────────────────────────────────
-- Check for records violated of implied NOT NULL fields or containing blank identifiers
SELECT 'products' AS table_name, product_id, 'sku IS NULL' AS reason FROM products WHERE sku IS NULL OR TRIM(sku) = ''
UNION ALL
SELECT 'products', product_id, 'product_name IS NULL' FROM products WHERE product_name IS NULL OR TRIM(product_name) = ''
UNION ALL
SELECT 'customers', customer_id, 'customer_name IS NULL' FROM customers WHERE customer_name IS NULL OR TRIM(customer_name) = ''
UNION ALL
SELECT 'sales', sale_id, 'invoice_number IS NULL' FROM sales WHERE invoice_number IS NULL OR TRIM(invoice_number) = '';
