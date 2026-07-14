import type { RunRecord } from '../../lib/RunContext';
import { ShieldAlert, AlertTriangle, AlertOctagon } from 'lucide-react';

interface BusinessRiskPanelProps {
  run: RunRecord | null;
  loading?: boolean;
}

export default function BusinessRiskPanel({ run, loading }: BusinessRiskPanelProps) {
  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '200px' }}>
        <div style={{ width: '45%', height: '20px', background: 'var(--bg-input)', marginBottom: '15px' }} />
        <div style={{ height: '70px', background: 'var(--bg-input)' }} />
      </div>
    );
  }

  if (!run || !run.executive_report) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        No business risk diagnostics available.
      </div>
    );
  }

  const anomalies = run.executive_report.anomalies || [];
  const warnings = run.cleaning_report?.warnings || [];

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <ShieldAlert size={18} style={{ color: 'var(--danger)' }} />
        AI Business Risk Assessment
      </h3>

      {anomalies.length === 0 && warnings.length === 0 ? (
        <div style={{ padding: 'var(--space-4)', background: 'var(--success-bg)', color: 'var(--success)', borderRadius: 'var(--radius-sm)', fontSize: 'var(--font-size-sm)', fontWeight: 600 }}>
          ✓ All parameters stable. No immediate operational anomalies or transaction risks detected.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {/* Critical Risks */}
          {anomalies.map((anom: any, idx: number) => (
            <div key={idx} style={{
              borderLeft: '4px solid var(--danger)',
              padding: 'var(--space-4)',
              background: 'var(--danger-bg)',
              borderRadius: 'var(--radius-sm)',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-2)' }}>
                <AlertOctagon size={16} style={{ color: 'var(--danger)' }} />
                <h4 style={{ fontWeight: 700, color: 'var(--danger)', fontSize: 'var(--font-size-base)' }}>
                  [{anom.category}] {anom.description}
                </h4>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
                <div>
                  <strong>Why this matters / Impact:</strong> {anom.impact}
                </div>
                <div>
                  <strong>Suggested action:</strong> {anom.recommendation}
                </div>
              </div>
            </div>
          ))}

          {/* Warnings */}
          {warnings.map((w: string, idx: number) => (
            <div key={idx} style={{
              borderLeft: '4px solid var(--warning)',
              padding: 'var(--space-4)',
              background: 'var(--warning-bg)',
              borderRadius: 'var(--radius-sm)',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-1)' }}>
                <AlertTriangle size={16} style={{ color: 'var(--warning)' }} />
                <h4 style={{ fontWeight: 700, color: 'var(--warning)', fontSize: 'var(--font-size-sm)' }}>
                  Data Standardization Warning
                </h4>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-1)', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
                <div>
                  <strong>Why this matters / Impact:</strong> Gaps or null values required auto-fill normalizations.
                </div>
                <div>
                  <strong>Suggested action:</strong> Verify clean records mapping: {w}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
