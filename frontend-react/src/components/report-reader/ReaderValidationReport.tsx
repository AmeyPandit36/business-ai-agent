import { ShieldCheck } from 'lucide-react';

interface FailedRule {
  rule: string;
  description: string;
  severity: string;
  affected_records: number;
}

interface ReaderValidationReportProps {
  report: {
    quality_score?: number;
    validation_summary?: {
      total_rules_checked?: number;
      passed_count?: number;
      failed_count?: number;
    };
    failed_rules?: FailedRule[];
  };
}

export default function ReaderValidationReport({ report }: ReaderValidationReportProps) {
  const failed = report.failed_rules || [];

  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <ShieldCheck size={18} style={{ color: 'var(--info)' }} />
        🛡️ Business Rules Validation Report
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', textAlign: 'center', background: 'var(--bg-primary)' }}>
          <div style={{ fontSize: '10px', color: 'var(--text-muted)', fontWeight: 600 }}>Validation Index</div>
          <div style={{ fontSize: 'var(--font-size-3xl)', fontWeight: 800, color: 'var(--accent-primary)', margin: '4px 0' }}>
            {report.quality_score ?? 100}%
          </div>
        </div>

        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-secondary)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: 'var(--font-size-xs)' }}>
            <span>Evaluated Rules</span><strong>{report.validation_summary?.total_rules_checked ?? 0}</strong>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: 'var(--font-size-xs)', color: 'var(--success)' }}>
            <span>Rules Passed</span><strong>{report.validation_summary?.passed_count ?? 0}</strong>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--font-size-xs)', color: failed.length > 0 ? 'var(--danger)' : 'inherit' }}>
            <span>Rules Failed</span><strong>{report.validation_summary?.failed_count ?? 0}</strong>
          </div>
        </div>
      </div>

      {failed.length > 0 && (
        <div>
          <h4 style={{ fontSize: 'var(--font-size-xs)', textTransform: 'uppercase', color: 'var(--danger)', fontWeight: 700, letterSpacing: '0.05em', marginBottom: '8px' }}>
            Failed Rules Log
          </h4>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Rule</th>
                  <th>Description</th>
                  <th>Severity</th>
                  <th style={{ textAlign: 'right' }}>Affected Rows</th>
                </tr>
              </thead>
              <tbody>
                {failed.map((rule, idx) => (
                  <tr key={idx}>
                    <td style={{ fontWeight: 600 }}>{rule.rule}</td>
                    <td>{rule.description}</td>
                    <td>
                      <span className={`badge ${rule.severity.toLowerCase() === 'error' ? 'badge-danger' : 'badge-warning'}`}>
                        {rule.severity}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right', fontWeight: 600 }}>{rule.affected_records.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
