
interface ReaderCleaningReportProps {
  report: {
    initial_rows?: number;
    final_rows?: number;
    rows_removed?: number;
    duplicates_removed?: number;
    columns_renamed?: Record<string, string>;
    data_type_conversions?: Record<string, { from: string; to: string }>;
  };
}

export default function ReaderCleaningReport({ report }: ReaderCleaningReportProps) {
  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)' }}>
        🧼 Data Ingestion & Cleaning Log
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 'var(--space-3)', marginBottom: 'var(--space-4)' }}>
        <div style={{ background: 'var(--bg-primary)', padding: 'var(--space-3)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--glass-border)' }}>
          <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Initial Row Count</div>
          <div style={{ fontSize: 'var(--font-size-base)', fontWeight: 700 }}>{report.initial_rows?.toLocaleString() ?? 0}</div>
        </div>
        <div style={{ background: 'var(--bg-primary)', padding: 'var(--space-3)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--glass-border)' }}>
          <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Processed Rows</div>
          <div style={{ fontSize: 'var(--font-size-base)', fontWeight: 700 }}>{report.final_rows?.toLocaleString() ?? 0}</div>
        </div>
        <div style={{ background: 'var(--bg-primary)', padding: 'var(--space-3)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--glass-border)' }}>
          <div style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Duplicates Removed</div>
          <div style={{ fontSize: 'var(--font-size-base)', fontWeight: 700 }}>{report.duplicates_removed ?? 0}</div>
        </div>
      </div>

      {report.columns_renamed && Object.keys(report.columns_renamed).length > 0 && (
        <div style={{ marginTop: 'var(--space-3)' }}>
          <h4 style={{ fontSize: 'var(--font-size-xs)', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 700, letterSpacing: '0.05em', marginBottom: '8px' }}>
            Concept Standardization
          </h4>
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Original Column Header</th>
                  <th>Mapped Canonical Concept</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(report.columns_renamed).map(([orig, std]) => (
                  <tr key={orig}>
                    <td style={{ fontWeight: 600 }}>{orig}</td>
                    <td style={{ color: 'var(--accent-primary)', fontWeight: 600 }}>{std}</td>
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
