import type { RunRecord } from '../../lib/RunContext';
import { Sparkles, Trophy, AlertTriangle, TrendingUp } from 'lucide-react';

interface ExecutiveReportHeroProps {
  run: RunRecord | null;
  loading?: boolean;
}

export default function ExecutiveReportHero({ run, loading }: ExecutiveReportHeroProps) {
  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '220px' }}>
        <div style={{ width: '30%', height: '20px', background: 'var(--bg-input)', marginBottom: '15px' }} />
        <div style={{ width: '100%', height: '80px', background: 'var(--bg-input)', marginBottom: '15px' }} />
        <div style={{ width: '60%', height: '20px', background: 'var(--bg-input)' }} />
      </div>
    );
  }

  if (!run || !run.executive_report) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        No executive briefing available for this run.
      </div>
    );
  }

  const exec = run.executive_report;
  const summary = exec.executive_summary || 'No briefing summary generated.';
  const topRec = exec.tomorrow_actions?.[0] || exec.priority_actions?.[0] || exec.top_opportunities?.[0] || 'Implement regular data tracking.';
  const wins = exec.top_opportunities || [];
  const risks = exec.top_risks || [];

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-4)' }}>
        <Sparkles size={20} style={{ color: 'var(--accent-secondary)' }} />
        <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800 }}>CEO Morning Briefing</h2>
      </div>

      <div style={{ background: 'rgba(124, 58, 237, 0.03)', borderLeft: '4px solid var(--accent-secondary)', padding: 'var(--space-4)', borderRadius: 'var(--radius-sm)', marginBottom: 'var(--space-5)' }}>
        <h4 style={{ fontWeight: 700, fontSize: 'var(--font-size-base)', color: 'var(--accent-secondary)', marginBottom: 'var(--space-2)' }}>
          Executive Summary
        </h4>
        <p style={{ lineHeight: 1.7, color: 'var(--text-secondary)', fontSize: 'var(--font-size-base)' }}>
          {summary}
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-5)' }}>
        {/* Wins Column */}
        {wins.length > 0 && (
          <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)' }}>
            <h4 style={{ fontWeight: 700, fontSize: 'var(--font-size-sm)', display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--success)', marginBottom: 'var(--space-3)' }}>
              <Trophy size={16} /> Key Wins & Opportunities
            </h4>
            <ul style={{ paddingLeft: 'var(--space-4)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
              {wins.slice(0, 3).map((win: string, idx: number) => (
                <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{win}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Risks Column */}
        {risks.length > 0 && (
          <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)' }}>
            <h4 style={{ fontWeight: 700, fontSize: 'var(--font-size-sm)', display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--danger)', marginBottom: 'var(--space-3)' }}>
              <AlertTriangle size={16} /> Critical Business Risks
            </h4>
            <ul style={{ paddingLeft: 'var(--space-4)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
              {risks.slice(0, 3).map((risk: string, idx: number) => (
                <li key={idx} style={{ marginBottom: 'var(--space-2)', color: 'var(--text-secondary)' }}>{risk}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {topRec && (
        <div style={{ marginTop: 'var(--space-5)', borderTop: '1px solid var(--glass-border)', paddingTop: 'var(--space-4)' }}>
          <div style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start', background: 'var(--info-bg)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-sm)' }}>
            <TrendingUp size={18} style={{ color: 'var(--info)', marginTop: '2px', flexShrink: 0 }} />
            <div>
              <span style={{ fontSize: 'var(--font-size-xs)', textTransform: 'uppercase', fontWeight: 700, color: 'var(--info)', letterSpacing: '0.05em' }}>
                Top Recommendation
              </span>
              <p style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, color: 'var(--text-primary)', marginTop: '2px' }}>
                {topRec}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
