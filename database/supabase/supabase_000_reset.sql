-- =============================================================================
-- SUPABASE_000_RESET.SQL
-- Safe Development Reset Script for Supabase PostgreSQL
-- =============================================================================
-- WARNING: This script drops all user-created tables, views, functions, 
-- triggers, and sequences in the 'public' schema. 
-- Run this ONLY in a development environment to reset the database.
-- =============================================================================

DO $$
DECLARE
    r RECORD;
BEGIN
    -- 1. Drop all views in public schema
    FOR r IN (
        SELECT table_name 
        FROM information_schema.views 
        WHERE table_schema = 'public'
    ) LOOP
        EXECUTE 'DROP VIEW IF EXISTS public.' || quote_ident(r.table_name) || ' CASCADE;';
    END LOOP;

    -- 2. Drop all tables in public schema
    FOR r IN (
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
    ) LOOP
        EXECUTE 'DROP TABLE IF EXISTS public.' || quote_ident(r.table_name) || ' CASCADE;';
    END LOOP;

    -- 3. Drop all sequences in public schema
    FOR r IN (
        SELECT sequence_name 
        FROM information_schema.sequences 
        WHERE sequence_schema = 'public'
    ) LOOP
        EXECUTE 'DROP SEQUENCE IF EXISTS public.' || quote_ident(r.sequence_name) || ' CASCADE;';
    END LOOP;

    -- 4. Drop all user-defined routines (functions/procedures) in public schema
    FOR r IN (
        SELECT routine_name 
        FROM information_schema.routines 
        WHERE routine_schema = 'public' AND routine_type IN ('FUNCTION', 'PROCEDURE')
    ) LOOP
        EXECUTE 'DROP FUNCTION IF EXISTS public.' || quote_ident(r.routine_name) || ' CASCADE;';
    END LOOP;
END $$;
