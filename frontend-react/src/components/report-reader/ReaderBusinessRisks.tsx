import { ShieldAlert, AlertCircle } from 'lucide-react';

interface RiskItem {
  category: string;
  description: string;
  impact: string;
  recommendation: string;
}

interface ReaderBusinessRisksProps {
  anomalies: RiskItem[];
}

export default function ReaderBusinessRisks({ anomalies }: ReaderBusinessRisksProps) {
  if (anomalies.length === 0) return null;

  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <ShieldAlert size={18} style={{ color: 'var(--danger)' }} />
        Critical Risks & Anomalies Detected
      </h3>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
        {anomalies.map((anom, idx) => (
          <div key={idx} style={{ borderLeft: '4px solid var(--danger)', padding: 'var(--space-4)', background: 'var(--danger-bg)', borderRadius: 'var(--radius-sm)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-2)' }}>
              <AlertCircle size={16} style={{ color: 'var(--danger)' }} />
              <h4 style={{ fontWeight: 700, color: 'var(--danger)', fontSize: 'var(--font-size-base)' }}>
                [{anom.category}] {anom.description}
              </h4>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-1)', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
              <div><strong>Business Impact:</strong> {anom.impact}</div>
              <div><strong>Suggested Revision Action:</strong> {anom.recommendation}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
