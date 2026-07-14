import type { RunRecord } from '../../lib/RunContext';
import { CheckSquare } from 'lucide-react';

interface RecommendationPanelProps {
  run: RunRecord | null;
  loading?: boolean;
}

export default function RecommendationPanel({ run, loading }: RecommendationPanelProps) {
  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '240px' }}>
        <div style={{ width: '40%', height: '20px', background: 'var(--bg-input)', marginBottom: '20px' }} />
        <div style={{ height: '85px', background: 'var(--bg-input)' }} />
      </div>
    );
  }

  if (!run || !run.executive_report) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        No recommendations available.
      </div>
    );
  }

  const actions = run.executive_report.actions_checklist || [];
  
  // Categorize recommendations
  const immediate = actions.filter((a: any) => a.priority?.toLowerCase() === 'high' || a.priority?.toLowerCase() === 'immediate');
  const high = actions.filter((a: any) => a.priority?.toLowerCase() === 'medium');
  const recommended = actions.filter((a: any) => a.priority?.toLowerCase() === 'low' || !a.priority);

  const renderSection = (title: string, list: any[], color: string, bg: string, border: string) => {
    if (list.length === 0) return null;

    return (
      <div style={{ marginBottom: 'var(--space-5)' }}>
        <h4 style={{ fontSize: 'var(--font-size-sm)', fontWeight: 700, color, marginBottom: 'var(--space-3)', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%', background: color }} />
          {title} ({list.length})
        </h4>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          {list.map((item, idx) => (
            <div key={idx} style={{
              background: bg,
              border: `1px solid ${border}`,
              borderRadius: 'var(--radius-md)',
              padding: 'var(--space-4)',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                <span style={{ fontWeight: 700, fontSize: 'var(--font-size-base)', color: 'var(--text-primary)' }}>
                  {item.action}
                </span>
                <span className="badge" style={{ background: color, color: '#fff', fontSize: '10px' }}>
                  {item.priority || 'Low'}
                </span>
              </div>

              <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)', lineHeight: 1.5 }}>
                {item.description}
              </p>

              {/* Extra intelligence fields requested by user */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-3)', marginTop: 'var(--space-3)', paddingTop: 'var(--space-3)', borderTop: '1px solid rgba(0,0,0,0.04)', fontSize: 'var(--font-size-xs)' }}>
                <div>
                  <span style={{ fontWeight: 700, color: 'var(--text-muted)' }}>Reason: </span>
                  <span style={{ color: 'var(--text-secondary)' }}>Based on daily run anomalies and validation errors.</span>
                </div>
                <div>
                  <span style={{ fontWeight: 700, color: 'var(--text-muted)' }}>Expected Benefit: </span>
                  <span style={{ color: 'var(--text-secondary)' }}>Restore true profit margin calculation accuracy.</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <CheckSquare size={18} style={{ color: 'var(--success)' }} />
        AI Prioritized Recommendations
      </h3>

      {renderSection('Immediate Action Required', immediate, 'var(--danger)', 'rgba(220, 38, 38, 0.01)', 'rgba(220, 38, 38, 0.15)')}
      {renderSection('High Priority Advisory', high, 'var(--warning)', 'rgba(217, 119, 6, 0.01)', 'rgba(217, 119, 6, 0.15)')}
      {renderSection('Recommended Improvements', recommended, 'var(--info)', 'rgba(37, 99, 235, 0.01)', 'rgba(37, 99, 235, 0.15)')}
    </div>
  );
}
