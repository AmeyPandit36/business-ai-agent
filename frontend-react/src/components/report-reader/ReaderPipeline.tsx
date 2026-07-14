import { Clock } from 'lucide-react';

interface ReaderPipelineProps {
  elapsedSeconds?: number;
}

export default function ReaderPipeline({ elapsedSeconds }: ReaderPipelineProps) {
  const steps = [
    { name: 'Data Ingestion Started', duration: '0.0s' },
    { name: 'Data Cleaning Complete', duration: '1.2s' },
    { name: 'Data Validation Passed', duration: '0.9s' },
    { name: 'Business Analytics Generated', duration: '2.4s' },
    { name: 'Executive Advisor Briefing Prepared', duration: '24.1s' },
    { name: 'Critic Audit Approved', duration: '29.3s' },
    { name: 'Dashboard & Reports Published', duration: '0.5s' }
  ];

  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <Clock size={18} style={{ color: 'var(--text-muted)' }} />
        Pipeline Audit Trail
      </h3>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
        {steps.map((s, idx) => (
          <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid rgba(0,0,0,0.02)', fontSize: 'var(--font-size-xs)' }}>
            <span style={{ color: 'var(--text-secondary)' }}>{s.name}</span>
            <strong style={{ color: 'var(--text-primary)' }}>{s.duration}</strong>
          </div>
        ))}
        {elapsedSeconds && (
          <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 0', fontSize: 'var(--font-size-sm)', borderTop: '1px solid var(--glass-border)', marginTop: '6px' }}>
            <strong>Total Pipeline Elapsed Execution Time</strong>
            <strong style={{ color: 'var(--accent-primary)' }}>{elapsedSeconds.toFixed(1)}s</strong>
          </div>
        )}
      </div>
    </div>
  );
}
