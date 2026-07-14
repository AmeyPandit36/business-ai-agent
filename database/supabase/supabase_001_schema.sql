-- =============================================================================
-- SUPABASE_001_SCHEMA.SQL
-- Complete DDL for Supabase Postgres: existing tables + new cross-run memory
-- =============================================================================
-- Paste this into the Supabase SQL Editor and run it FIRST.
-- Then run supabase_002_lookup_data.sql, then supabase_003_views.sql.
-- =============================================================================

-- Enable extension for UUID generation (already enabled on Supabase, but idempotent)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── 1. LOOKUP TABLES ─────────────────────────────────────────────────────────

CREATE TABLE categories (
    category_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE brands (
    brand_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    brand_name VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ── 2. CORE ENTITY TABLES ───────────────────────────────────────────────────

CREATE TABLE products (
    product_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku VARCHAR(50) UNIQUE NOT NULL,
    product_name VARCHAR(150) NOT NULL,
    category_id INT NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT,
    brand_id INT NOT NULL REFERENCES brands(brand_id) ON DELETE RESTRICT,
    cost_price NUMERIC(12, 2) NOT NULL CHECK (cost_price >= 0),
    selling_price NUMERIC(12, 2) NOT NULL CHECK (selling_price >= cost_price),
    gst_rate NUMERIC(5, 2) NOT NULL DEFAULT 18.00 CHECK (gst_rate >= 0 AND gst_rate <= 100),
    reorder_level INT NOT NULL DEFAULT 10 CHECK (reorder_level >= 0),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE customers (
    customer_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE CHECK (email IS NULL OR email ~* '^[A-Za-z0-9._%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,4}$'),
    phone VARCHAR(15) UNIQUE CHECK (phone IS NULL OR phone ~* '^\+?[0-9]{10,15}$'),
    city VARCHAR(100) DEFAULT 'Mumbai' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE employees (
    employee_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,
    phone VARCHAR(15) UNIQUE CHECK (phone IS NULL OR phone ~* '^\+?[0-9]{10,15}$'),
    salary NUMERIC(12, 2) NOT NULL CHECK (salary >= 0),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE suppliers (
    supplier_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    supplier_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) UNIQUE CHECK (phone IS NULL OR phone ~* '^\+?[0-9]{10,15}$'),
    city VARCHAR(100) DEFAULT 'Mumbai' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ── 3. OPERATIONAL & TRANSACTIONAL TABLES ───────────────────────────────────

CREATE TABLE inventory (
    inventory_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id INT UNIQUE NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    stock_level INT NOT NULL DEFAULT 0 CHECK (stock_level >= 0),
    last_restocked_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales (
    sale_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_number VARCHAR(50) UNIQUE NOT NULL,
    customer_id INT NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    employee_id INT REFERENCES employees(employee_id) ON DELETE SET NULL,
    sale_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    payment_method VARCHAR(50) NOT NULL CHECK (payment_method IN ('Cash', 'UPI', 'Card', 'NetBanking')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sale_items (
    sale_item_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sale_id INT NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0),
    gst_amount NUMERIC(12, 2) NOT NULL CHECK (gst_amount >= 0),
    discount NUMERIC(12, 2) NOT NULL DEFAULT 0.00 CHECK (discount >= 0 AND discount <= unit_price * quantity),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchases (
    purchase_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id INT NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    supplier_id INT NOT NULL REFERENCES suppliers(supplier_id) ON DELETE RESTRICT,
    quantity INT NOT NULL CHECK (quantity > 0),
    purchase_price NUMERIC(12, 2) NOT NULL CHECK (purchase_price >= 0),
    purchase_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE expenses (
    expense_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    expense_date DATE NOT NULL DEFAULT CURRENT_DATE,
    category VARCHAR(100) NOT NULL CHECK (category IN ('Rent', 'Electricity', 'Water', 'Internet', 'Salaries', 'Marketing', 'Maintenance', 'Miscellaneous')),
    amount NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ── 4. CROSS-RUN MEMORY TABLES (NEW) ───────────────────────────────────────
-- These tables enable the React frontend to display run history and KPI
-- comparison across multiple workflow executions.

CREATE TABLE runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    workflow_status TEXT NOT NULL DEFAULT 'started',
    business_health_score INT,
    quality_score NUMERIC(5, 2),
    critic_approval TEXT,
    elapsed_seconds NUMERIC(8, 2),
    errors JSONB DEFAULT '[]'::jsonb,
    analytics_report JSONB,
    executive_report JSONB,
    critic_report JSONB,
    validation_report JSONB,
    cleaning_report JSONB
);

CREATE TABLE run_kpis (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    kpi_name TEXT NOT NULL,
    kpi_value NUMERIC(18, 4),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ── 5. PERFORMANCE INDEXES ──────────────────────────────────────────────────

-- Indexes on products
CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_brand ON products(brand_id);

-- Indexes on sales
CREATE INDEX idx_sales_customer ON sales(customer_id);
CREATE INDEX idx_sales_employee ON sales(employee_id);
CREATE INDEX idx_sales_date ON sales(sale_date);

-- Indexes on sale_items
CREATE INDEX idx_sale_items_sale ON sale_items(sale_id);
CREATE INDEX idx_sale_items_product ON sale_items(product_id);

-- Indexes on purchases
CREATE INDEX idx_purchases_product ON purchases(product_id);
CREATE INDEX idx_purchases_supplier ON purchases(supplier_id);
CREATE INDEX idx_purchases_date ON purchases(purchase_date);

-- Indexes on expenses
CREATE INDEX idx_expenses_date ON expenses(expense_date);
CREATE INDEX idx_expenses_category ON expenses(category);

-- Indexes on cross-run memory tables
CREATE INDEX idx_run_kpis_run_id ON run_kpis(run_id);
CREATE INDEX idx_runs_created_at ON runs(created_at DESC);

-- ── 6. ROW-LEVEL SECURITY ───────────────────────────────────────────────────
-- Strategy:
--   • RLS is ENABLED on every table (Supabase default).
--   • Business data tables (products, customers, sales, etc.) have NO public
--     policy. The backend uses the service_role key which bypasses RLS entirely.
--     This means the anon key (used by React) cannot touch these tables at all.
--   • runs and run_kpis get a public SELECT-only policy so the React frontend
--     can read them via the anon key for the /history and /runs/:id pages.
--   • Writes to runs/run_kpis are done by the backend (service_role key),
--     which bypasses RLS, so no INSERT/UPDATE policy is needed.

-- Enable RLS on business data tables (no public policies — locked to service_role)
ALTER TABLE categories    ENABLE ROW LEVEL SECURITY;
ALTER TABLE brands        ENABLE ROW LEVEL SECURITY;
ALTER TABLE products      ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers     ENABLE ROW LEVEL SECURITY;
ALTER TABLE employees     ENABLE ROW LEVEL SECURITY;
ALTER TABLE suppliers     ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory     ENABLE ROW LEVEL SECURITY;
ALTER TABLE sales         ENABLE ROW LEVEL SECURITY;
ALTER TABLE sale_items    ENABLE ROW LEVEL SECURITY;
ALTER TABLE purchases     ENABLE ROW LEVEL SECURITY;
ALTER TABLE expenses      ENABLE ROW LEVEL SECURITY;

-- Enable RLS on cross-run memory tables WITH public read policies
ALTER TABLE runs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "public read runs" ON runs FOR SELECT USING (true);

ALTER TABLE run_kpis ENABLE ROW LEVEL SECURITY;
CREATE POLICY "public read run_kpis" ON run_kpis FOR SELECT USING (true);

-- ── 7. REALTIME ─────────────────────────────────────────────────────────────
-- Add the runs table to Supabase Realtime so the React RunDetailPage can
-- subscribe to live workflow status updates via supabase.channel().
ALTER PUBLICATION supabase_realtime ADD TABLE runs;
