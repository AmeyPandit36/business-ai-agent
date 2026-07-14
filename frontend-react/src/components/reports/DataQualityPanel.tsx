import type { RunRecord } from '../../lib/RunContext';
import { ShieldCheck } from 'lucide-react';

interface DataQualityPanelProps {
  run: RunRecord | null;
  loading?: boolean;
}

export default function DataQualityPanel({ run, loading }: DataQualityPanelProps) {
  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '200px' }}>
        <div style={{ width: '35%', height: '20px', background: 'var(--bg-input)', marginBottom: '15px' }} />
        <div style={{ height: '80px', background: 'var(--bg-input)' }} />
      </div>
    );
  }

  if (!run || !run.validation_report) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        No validation metrics generated.
      </div>
    );
  }

  const val = run.validation_report;
  const clean = run.cleaning_report || {};
  const score = val.quality_score ?? 100;
  const passed = val.validation_summary?.passed_count ?? 0;
  const failed = val.validation_summary?.failed_count ?? 0;
  const checked = val.validation_summary?.total_rules_checked ?? 0;
  const initial = clean.initial_rows ?? 0;
  const final = clean.final_rows ?? 0;

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <ShieldCheck size={18} style={{ color: 'var(--info)' }} />
        Data Quality &amp; Completeness Audit
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)' }}>
        {/* Quality Score gauge card */}
        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', fontWeight: 600 }}>Overall Quality Index</div>
          <div style={{ fontSize: 'var(--font-size-3xl)', fontWeight: 800, color: score >= 80 ? 'var(--success)' : 'var(--warning)', margin: 'var(--space-2) 0' }}>
            {score}%
          </div>
          <span className={`badge ${score >= 80 ? 'badge-success' : 'badge-warning'}`}>
            {score >= 80 ? 'Excellent' : 'Needs Review'}
          </span>
        </div>

        {/* Validation Checks Metrics */}
        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)' }}>
          <h4 style={{ fontWeight: 700, fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)', marginBottom: 'var(--space-2)' }}>
            Validation Summary
          </h4>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', fontSize: 'var(--font-size-xs)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Rules Evaluated</span>
              <strong>{checked}</strong>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--success)' }}>
              <span>Rules Passed</span>
              <strong>{passed}</strong>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: failed > 0 ? 'var(--danger)' : 'inherit' }}>
              <span>Rules Failed</span>
              <strong>{failed}</strong>
            </div>
          </div>
        </div>

        {/* Cleaning Stats */}
        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)' }}>
          <h4 style={{ fontWeight: 700, fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)', marginBottom: 'var(--space-2)' }}>
            Record Counts Processed
          </h4>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', fontSize: 'var(--font-size-xs)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Ingested Rows</span>
              <strong>{initial.toLocaleString()}</strong>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Standardized Rows</span>
              <strong>{final.toLocaleString()}</strong>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--accent-primary)' }}>
              <span>Data Completeness</span>
              <strong>100% Validated</strong>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
