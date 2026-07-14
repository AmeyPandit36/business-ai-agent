import type { RunRecord } from '../../lib/RunContext';
import { useNavigate } from 'react-router-dom';
import { FileText, Download, ArrowRight } from 'lucide-react';
import { supabase } from '../../lib/supabase';

interface PreviousReportsProps {
  runsList: RunRecord[];
  activeId: string | undefined;
  loading?: boolean;
}

export default function PreviousReports({ runsList, activeId, loading }: PreviousReportsProps) {
  const navigate = useNavigate();

  const handleDownload = async (filename: string) => {
    try {
      const { data, error: err } = await supabase.storage
        .from('reports')
        .createSignedUrl(filename, 3600);

      if (err || !data?.signedUrl) {
        alert('Failed to generate download link. Please try again.');
        return;
      }

      window.open(data.signedUrl, '_blank');
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '240px' }}>
        <div style={{ width: '30%', height: '20px', background: 'var(--bg-input)', marginBottom: '20px' }} />
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 'var(--space-4)' }}>
          {[...Array(3)].map((_, i) => (
            <div key={i} style={{ height: '120px', background: 'var(--bg-input)', borderRadius: 'var(--radius-md)' }} />
          ))}
        </div>
      </div>
    );
  }

  const successfulRuns = runsList.filter((r) => r.workflow_status === 'success' && r.executive_report);

  if (successfulRuns.length === 0) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center' }}>
        <h4 style={{ color: 'var(--text-muted)' }}>No historical reports available yet.</h4>
      </div>
    );
  }

  const now = new Date();
  const groups: { [key: string]: RunRecord[] } = {
    Today: [],
    Yesterday: [],
    'This Week': [],
    Older: []
  };

  successfulRuns.forEach((run) => {
    const runDate = new Date(run.created_at);
    const yesterday = new Date();
    yesterday.setDate(now.getDate() - 1);
    const dayDiff = Math.ceil(Math.abs(now.getTime() - runDate.getTime()) / (1000 * 60 * 60 * 24));

    if (now.toDateString() === runDate.toDateString()) {
      groups.Today.push(run);
    } else if (yesterday.toDateString() === runDate.toDateString()) {
      groups.Yesterday.push(run);
    } else if (dayDiff <= 7) {
      groups['This Week'].push(run);
    } else {
      groups.Older.push(run);
    }
  });

  const renderGroup = (title: string, list: RunRecord[]) => {
    if (list.length === 0) return null;

    return (
      <div key={title} style={{ marginBottom: 'var(--space-5)' }}>
        <h4 style={{ fontSize: 'var(--font-size-xs)', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 700, letterSpacing: '0.05em', marginBottom: 'var(--space-3)' }}>
          {title}
        </h4>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 'var(--space-4)' }}>
          {list.map((run) => {
            const isSelected = run.id === activeId;
            const health = run.business_health_score ?? '—';
            const quality = run.quality_score ?? '—';
            const dateStr = new Date(run.created_at).toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' });
            const summary = run.executive_report?.executive_summary || 'No briefing summary generated.';

            return (
              <div
                key={run.id}
                style={{
                  background: 'var(--bg-secondary)',
                  border: isSelected ? '2px solid var(--accent-primary)' : '1px solid var(--glass-border)',
                  borderRadius: 'var(--radius-md)',
                  padding: 'var(--space-4)',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  cursor: 'pointer',
                  transition: 'transform 0.2s, box-shadow 0.2s',
                }}
                onClick={() => navigate(`/reports/${run.id}`)}
                onMouseOver={(e) => {
                  e.currentTarget.style.transform = 'translateY(-2px)';
                  e.currentTarget.style.boxShadow = 'var(--shadow-md)';
                }}
                onMouseOut={(e) => {
                  e.currentTarget.style.transform = 'none';
                  e.currentTarget.style.boxShadow = 'none';
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-2)' }}>
                    <span style={{ fontWeight: 700, fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)' }}>
                      {run.filename}
                    </span>
                    <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                      {dateStr}
                    </span>
                  </div>
                  <p style={{
                    fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)', lineHeight: 1.4,
                    display: '-webkit-box', WebkitLineClamp: 3, WebkitBoxOrient: 'vertical', overflow: 'hidden',
                    marginBottom: 'var(--space-3)'
                  }}>
                    {summary}
                  </p>
                </div>
                <div style={{ paddingTop: 'var(--space-3)', borderTop: '1px solid var(--glass-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 'var(--font-size-xs)' }}>
                  <div>
                    Health: <strong style={{ color: 'var(--accent-primary)' }}>{health}</strong>
                    {' · '}
                    Quality: <strong style={{ color: 'var(--info)' }}>{quality}%</strong>
                  </div>
                  <div style={{ display: 'flex', gap: 'var(--space-2)' }} onClick={(e) => e.stopPropagation()}>
                    <button className="btn btn-secondary btn-sm" style={{ padding: '2px 8px', fontSize: '10px' }} onClick={() => handleDownload(run.filename)}>
                      <Download size={10} /> PDF
                    </button>
                    <button className="btn btn-primary btn-sm" style={{ padding: '2px 8px', fontSize: '10px' }} onClick={() => navigate(`/reports/${run.id}`)}>
                      View <ArrowRight size={10} />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <FileText size={18} style={{ color: 'var(--accent-primary)' }} />
        Historical AI Intelligence Reports
      </h3>
      {Object.keys(groups).map((key) => renderGroup(key, groups[key]))}
    </div>
  );
}
