import type { RunRecord } from '../../lib/RunContext';
import { Activity, CheckCircle2, AlertTriangle } from 'lucide-react';

interface ExecutiveSnapshotProps {
  run: RunRecord | null;
  loading?: boolean;
}

export default function ExecutiveSnapshot({ run, loading }: ExecutiveSnapshotProps) {
  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '140px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 'var(--space-4)' }}>
          {[...Array(6)].map((_, i) => (
            <div key={i} style={{ height: '50px', background: 'var(--bg-input)', borderRadius: 'var(--radius-sm)' }} />
          ))}
        </div>
      </div>
    );
  }

  if (!run) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        No active snapshot data available.
      </div>
    );
  }

  const health = run.business_health_score ?? '—';
  const confidence = run.executive_report?.confidence_score ?? 85;
  const status = run.critic_report?.approval_status === 'approved' ? 'Approved' : 'Needs Revision';
  const quality = run.quality_score ?? '—';
  const elapsed = run.elapsed_seconds ? `${run.elapsed_seconds.toFixed(1)}s` : '—';
  const rows = run.cleaning_report?.final_rows ?? '—';
  const time = new Date(run.created_at).toLocaleString();

  return (
    <div className="card" style={{ padding: 'var(--space-6)', borderLeft: '4px solid var(--accent-primary)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <Activity size={18} style={{ color: 'var(--accent-primary)' }} />
        Executive Snapshot
      </h3>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 'var(--space-4)' }}>
        <div style={{ padding: 'var(--space-3)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-sm)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>Business Health</div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--accent-primary)', marginTop: '2px' }}>
            {health} <span style={{ fontSize: 'var(--font-size-xs)', fontWeight: 400, color: 'var(--text-muted)' }}>/100</span>
          </div>
        </div>

        <div style={{ padding: 'var(--space-3)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-sm)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>AI Confidence</div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--success)', marginTop: '2px' }}>
            {confidence}%
          </div>
        </div>

        <div style={{ padding: 'var(--space-3)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-sm)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>Approval Status</div>
          <div style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '4px', marginTop: '4px', color: run.critic_report?.approval_status === 'approved' ? 'var(--success)' : 'var(--warning)' }}>
            {run.critic_report?.approval_status === 'approved' ? <CheckCircle2 size={14} /> : <AlertTriangle size={14} />}
            {status}
          </div>
        </div>

        <div style={{ padding: 'var(--space-3)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-sm)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>Quality Score</div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--info)', marginTop: '2px' }}>
            {quality}%
          </div>
        </div>

        <div style={{ padding: 'var(--space-3)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-sm)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>Execution Duration</div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '2px' }}>
            {elapsed}
          </div>
        </div>

        <div style={{ padding: 'var(--space-3)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-sm)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>Rows Processed</div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '2px' }}>
            {rows.toLocaleString()}
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 'var(--space-2)', marginTop: 'var(--space-4)', paddingTop: 'var(--space-3)', borderTop: '1px solid var(--glass-border)', fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
        <div>Generated Time: <strong style={{ color: 'var(--text-secondary)' }}>{time}</strong></div>
        <div>Pipeline Version: <code style={{ background: 'var(--bg-input)', padding: '2px 6px', borderRadius: '4px' }}>v2.0.0-prod</code></div>
      </div>
    </div>
  );
}
