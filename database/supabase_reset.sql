-- =============================================================================
-- DEVELOPMENT DATABASE RESET SCRIPT
-- =============================================================================
-- WARNING: This will drop ALL user-created tables, views, functions, sequences, 
-- and triggers in the 'public' schema of your Supabase Postgres database.
-- Run this script ONLY in a local or development environment.
-- =============================================================================

-- ── 1. DROP ALL VIEWS ────────────────────────────────────────────────────────
DO $$ 
DECLARE
    r RECORD;
BEGIN
    FOR r IN (
        SELECT table_name 
        FROM information_schema.views 
        WHERE table_schema = 'public'
    ) LOOP
        EXECUTE 'DROP VIEW IF EXISTS public.' || quote_ident(r.table_name) || ' CASCADE;';
    END LOOP;
END $$;

-- ── 2. DROP ALL TABLES ───────────────────────────────────────────────────────
DO $$ 
DECLARE
    r RECORD;
BEGIN
    FOR r IN (
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
          AND table_type = 'BASE TABLE'
    ) LOOP
        EXECUTE 'DROP TABLE IF EXISTS public.' || quote_ident(r.table_name) || ' CASCADE;';
    END LOOP;
END $$;

-- ── 3. DROP ALL FUNCTIONS ────────────────────────────────────────────────────
DO $$ 
DECLARE
    r RECORD;
BEGIN
    FOR r IN (
        SELECT routine_name 
        FROM information_schema.routines 
        WHERE routine_schema = 'public'
    ) LOOP
        EXECUTE 'DROP FUNCTION IF EXISTS public.' || quote_ident(r.routine_name) || ' CASCADE;';
    END LOOP;
END $$;

-- ── 4. DROP ALL SEQUENCES ────────────────────────────────────────────────────
DO $$ 
DECLARE
    r RECORD;
BEGIN
    FOR r IN (
        SELECT sequence_name 
        FROM information_schema.sequences 
        WHERE sequence_schema = 'public'
    ) LOOP
        EXECUTE 'DROP SEQUENCE IF EXISTS public.' || quote_ident(r.sequence_name) || ' CASCADE;';
    END LOOP;
END $$;

-- ── 5. DROP CUSTOM PUBLICATIONS IF EXISTS ────────────────────────────────────
-- Remove runs table from replication publication if the table was dropped
DROP POLICY IF EXISTS "public read runs" ON public.runs;
DROP POLICY IF EXISTS "public read run_kpis" ON public.run_kpis;

COMMIT;
