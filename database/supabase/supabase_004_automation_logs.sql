-- =============================================================================
-- Migration: supabase_004_automation_logs.sql
-- Autonomous Business Intelligence Agent — Operational Monitoring Table
-- =============================================================================
-- Run this in Supabase Dashboard → SQL Editor to create the automation_logs table.
-- This table records every automated workflow execution for operational monitoring.
-- =============================================================================

CREATE TABLE IF NOT EXISTS automation_logs (
    id              UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    triggered_at    TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ,
    simulator_status TEXT           NOT NULL CHECK (simulator_status IN ('success','already_simulated','failed','skipped')),
    pipeline_status  TEXT           NOT NULL CHECK (pipeline_status IN ('success','skipped','failed')),
    duration_seconds NUMERIC(10,3),
    error_summary   TEXT,
    run_id          UUID            REFERENCES runs(id) ON DELETE SET NULL,
    correlation_id  TEXT,
    workflow_version TEXT           NOT NULL DEFAULT '2.0.0',
    trigger_source  TEXT           NOT NULL DEFAULT 'api'
                                   CHECK (trigger_source IN ('manual','n8n','api','retry'))
);

-- Index for efficient monitoring queries
CREATE INDEX IF NOT EXISTS idx_automation_logs_triggered_at
    ON automation_logs (triggered_at DESC);

CREATE INDEX IF NOT EXISTS idx_automation_logs_simulator_status
    ON automation_logs (simulator_status);

CREATE INDEX IF NOT EXISTS idx_automation_logs_pipeline_status
    ON automation_logs (pipeline_status);

CREATE INDEX IF NOT EXISTS idx_automation_logs_run_id
    ON automation_logs (run_id)
    WHERE run_id IS NOT NULL;

-- Row Level Security: service role has full access; anon key can read only
ALTER TABLE automation_logs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "automation_logs_read_all" ON automation_logs
    FOR SELECT TO anon USING (true);

CREATE POLICY "automation_logs_insert_service" ON automation_logs
    FOR INSERT TO service_role WITH CHECK (true);

CREATE POLICY "automation_logs_update_service" ON automation_logs
    FOR UPDATE TO service_role USING (true);

COMMENT ON TABLE automation_logs IS
    'Operational monitoring: records each automated BI pipeline execution. '
    'Written by the FastAPI daily-run endpoint. Not exposed to end users.';
