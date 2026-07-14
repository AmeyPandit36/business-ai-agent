import { Sparkles } from 'lucide-react';

interface ReaderExecutiveSummaryProps {
  summary: string;
  confidence: number;
}

export default function ReaderExecutiveSummary({ summary, confidence }: ReaderExecutiveSummaryProps) {
  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
        <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Sparkles size={18} style={{ color: 'var(--accent-secondary)' }} />
          Executive Briefing
        </h3>
        <span style={{ fontSize: 'var(--font-size-xs)', fontWeight: 600, background: 'var(--success-bg)', color: 'var(--success)', padding: '2px 8px', borderRadius: '10px' }}>
          AI Confidence: {confidence}%
        </span>
      </div>

      <p style={{ fontSize: 'var(--font-size-base)', color: 'var(--text-secondary)', lineHeight: 1.8, whiteSpace: 'pre-wrap' }}>
        {summary}
      </p>
    </div>
  );
}
