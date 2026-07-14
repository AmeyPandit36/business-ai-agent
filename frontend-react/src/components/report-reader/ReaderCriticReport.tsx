import { ShieldCheck, AlertTriangle } from 'lucide-react';

interface ReaderCriticReportProps {
  report: {
    approval_status?: string;
    confidence_score?: number;
    report_reliability_pct?: number;
    criticism?: string;
    recommendations?: string[];
  };
}

export default function ReaderCriticReport({ report }: ReaderCriticReportProps) {
  const approval = report.approval_status === 'approved';
  const confidence = report.confidence_score ?? report.report_reliability_pct ?? 90;
  const recommendations = report.recommendations || [];

  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)' }}>
        Critic Agent Quality Audit
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', display: 'flex', alignItems: 'center', gap: '12px', background: 'var(--bg-secondary)' }}>
          <div style={{
            width: 36, height: 36, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
            background: approval ? 'var(--success-bg)' : 'var(--warning-bg)',
            color: approval ? 'var(--success)' : 'var(--warning)'
          }}>
            {approval ? <ShieldCheck size={20} /> : <AlertTriangle size={20} />}
          </div>
          <div>
            <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Audit Verdict</div>
            <div style={{ fontWeight: 800, fontSize: 'var(--font-size-base)' }}>
              {approval ? 'Approved' : 'Needs Revision'}
            </div>
          </div>
        </div>

        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-secondary)' }}>
          <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Audit Reliability Score</div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--accent-primary)', marginTop: '4px' }}>
            {confidence}%
          </div>
        </div>
      </div>

      {report.criticism && (
        <div style={{ background: 'var(--bg-primary)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', marginBottom: 'var(--space-4)' }}>
          <h4 style={{ fontWeight: 700, fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)', marginBottom: '8px' }}>
            Consultant Critique Statement
          </h4>
          <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
            {report.criticism}
          </p>
        </div>
      )}

      {recommendations.length > 0 && (
        <div>
          <h4 style={{ fontSize: 'var(--font-size-xs)', textTransform: 'uppercase', color: 'var(--accent-primary)', fontWeight: 700, letterSpacing: '0.05em', marginBottom: '8px' }}>
            Recommendations to Revise Plan
          </h4>
          <ul style={{ paddingLeft: 'var(--space-4)', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
            {recommendations.map((rec, idx) => (
              <li key={idx} style={{ marginBottom: '4px' }}>{rec}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
