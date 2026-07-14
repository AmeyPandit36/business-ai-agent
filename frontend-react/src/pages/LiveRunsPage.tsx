import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, ArrowRight, Play } from 'lucide-react';
import { supabase } from '../lib/supabase';
import RunStatusBadge from '../components/RunStatusBadge';

interface RunRow {
  id: string;
  filename: string;
  created_at: string;
  workflow_status: string;
  elapsed_seconds: number | null;
}

export default function LiveRunsPage() {
  const [activeRuns, setActiveRuns] = useState<RunRow[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchActiveRuns = async () => {
    // Active runs have statuses that are not finished
    const activeStatuses = ['started', 'cleaning', 'validating', 'analyzing', 'advising', 'critiquing', 'retrying_cleaning', 'retrying_executive'];
    const { data, error } = await supabase
      .from('runs')
      .select('*')
      .in('workflow_status', activeStatuses)
      .order('created_at', { ascending: false });

    if (!error && data) {
      setActiveRuns(data as RunRow[]);
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchActiveRuns();

    // Subscribe to realtime changes on runs table
    const channel = supabase
      .channel('live-runs-monitor')
      .on(
        'postgres_changes',
        {
          event: '*',
          schema: 'public',
          table: 'runs',
        },
        () => {
          // Re-fetch when any run updates to keep list fresh
          fetchActiveRuns();
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, []);

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Live Runs</h2>
        <p>Monitor pipeline executions currently running in real-time.</p>
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 'var(--space-12)' }}>
          <div className="spinner spinner-lg" />
        </div>
      ) : activeRuns.length === 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* System Idle Card */}
          <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)', padding: 'var(--space-8)' }}>
            <div style={{
              width: 56,
              height: 56,
              borderRadius: '50%',
              background: 'rgba(16, 185, 129, 0.08)',
              color: '#10b981',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0
            }}>
              <Activity size={28} />
            </div>
            <div>
              <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 700, marginBottom: '4px' }}>System Idle</h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                There are no active workflow runs executing at the moment. 
                Runs can be triggered automatically in the background by external systems (like n8n automation) 
                or manually triggered by uploading files.
              </p>
            </div>
          </div>

          {/* Quick trigger banner */}
          <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h4 style={{ fontWeight: 600, fontSize: 'var(--font-size-base)' }}>Want to run a manual analysis?</h4>
              <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-muted)', marginTop: '2px' }}>Upload transactional sales files and watch the multi-agent pipeline execute live.</p>
            </div>
            <Link to="/upload" className="btn btn-primary">
              <Play size={14} /> Ingest Data
            </Link>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="card">
            <div className="card-header">
              <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <Activity size={18} className="spinner" style={{ border: 'none', color: 'var(--accent-primary)', animation: 'spin 1.5s linear infinite' }} />
                Active Pipelines ({activeRuns.length})
              </span>
              <span className="badge badge-warning">Processing</span>
            </div>
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Target Filename</th>
                    <th>Current Step Status</th>
                    <th>Ingestion Time</th>
                    <th>Elapsed</th>
                    <th style={{ textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {activeRuns.map((run) => (
                    <tr key={run.id}>
                      <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{run.filename}</td>
                      <td>
                        <RunStatusBadge status={run.workflow_status} />
                      </td>
                      <td style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                        {new Date(run.created_at).toLocaleString()}
                      </td>
                      <td>{run.elapsed_seconds ? `${run.elapsed_seconds}s` : '—'}</td>
                      <td style={{ textAlign: 'right' }}>
                        <Link
                          to={`/runs/${run.id}`}
                          className="btn btn-secondary btn-sm"
                          style={{ gap: '4px' }}
                        >
                          Watch Run <ArrowRight size={12} />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
