import { useEffect, useState, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { History, TrendingUp, BarChart3 } from 'lucide-react';
import { supabase } from '../lib/supabase';
import RunStatusBadge from '../components/RunStatusBadge';
import KpiComparisonChart, { type KpiDataPoint } from '../components/KpiComparisonChart';

interface RunRow {
  id: string;
  filename: string;
  created_at: string;
  workflow_status: string;
  business_health_score: number | null;
  quality_score: number | null;
  critic_approval: string | null;
  elapsed_seconds: number | null;
}

interface KpiRow {
  id: string;
  run_id: string;
  kpi_name: string;
  kpi_value: number | null;
}

export default function HistoryPage() {
  const [runs, setRuns] = useState<RunRow[]>([]);
  const [kpis, setKpis] = useState<KpiRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedKpi, setSelectedKpi] = useState<string>('total_revenue');

  useEffect(() => {
    const fetchData = async () => {
      const [runsRes, kpisRes] = await Promise.all([
        supabase
          .from('runs')
          .select('*')
          .order('created_at', { ascending: false })
          .limit(50),
        supabase
          .from('run_kpis')
          .select('*')
          .limit(500),
      ]);

      if (runsRes.data) setRuns(runsRes.data as RunRow[]);
      if (kpisRes.data) setKpis(kpisRes.data as KpiRow[]);
      setLoading(false);
    };

    fetchData();
  }, []);

  // Get all unique KPI names for the selector
  const allKpiNames = useMemo(() => {
    const names = new Set(kpis.map((k) => k.kpi_name));
    return Array.from(names).sort();
  }, [kpis]);

  // Build chart data: one row per run, with KPI values as columns
  const chartData = useMemo<KpiDataPoint[]>(() => {
    // Only include runs that have KPIs, sorted oldest → newest for chart
    const runsWithKpis = runs
      .filter((r) => kpis.some((k) => k.run_id === r.id))
      .reverse();

    return runsWithKpis.map((run, i) => {
      const point: KpiDataPoint = {
        run_label: `#${i + 1} ${run.filename.slice(0, 15)}`,
      };
      const runKpis = kpis.filter((k) => k.run_id === run.id);
      for (const kpi of runKpis) {
        if (kpi.kpi_value !== null) {
          point[kpi.kpi_name] = Number(kpi.kpi_value);
        }
      }
      return point;
    });
  }, [runs, kpis]);

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Run History</h2>
        <p>Compare KPIs across past workflow runs and track business trends.</p>
      </div>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 'var(--space-12)' }}>
          <div className="spinner spinner-lg" />
        </div>
      ) : runs.length === 0 ? (
        <div className="empty-state">
          <History size={48} />
          <h3>No runs yet</h3>
          <p>Upload a file and run the BI pipeline to see results here.</p>
        </div>
      ) : (
        <>
          {/* KPI Comparison Chart */}
          {chartData.length > 1 && (
            <div className="card" style={{ marginBottom: 'var(--space-6)' }}>
              <div className="card-header">
                <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <TrendingUp size={18} style={{ color: 'var(--accent-primary)' }} />
                  KPI Trends
                </span>
              </div>

              {/* KPI Selector */}
              <div style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: 'var(--space-2)',
                marginBottom: 'var(--space-4)',
              }}>
                {allKpiNames.map((name) => (
                  <button
                    key={name}
                    className={`btn btn-sm ${selectedKpi === name ? 'btn-primary' : 'btn-secondary'}`}
                    onClick={() => setSelectedKpi(name)}
                    style={{ fontSize: 'var(--font-size-xs)' }}
                  >
                    {name.replace(/_/g, ' ')}
                  </button>
                ))}
              </div>

              <KpiComparisonChart data={chartData} kpiKeys={[selectedKpi]} />
            </div>
          )}

          {/* Runs Table */}
          <div className="card">
            <div className="card-header">
              <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <BarChart3 size={18} style={{ color: 'var(--accent-primary)' }} />
                All Runs
              </span>
              <span className="badge badge-neutral">{runs.length} runs</span>
            </div>
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>File</th>
                    <th>Status</th>
                    <th>Health</th>
                    <th>Quality</th>
                    <th>Critic</th>
                    <th>Time</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {runs.map((run) => (
                    <tr key={run.id}>
                      <td>
                        <Link
                          to={`/runs/${run.id}`}
                          style={{ color: 'var(--accent-primary)', fontWeight: 500 }}
                        >
                          {run.filename}
                        </Link>
                      </td>
                      <td>
                        <RunStatusBadge status={run.workflow_status} />
                      </td>
                      <td style={{ fontWeight: 600 }}>
                        {run.business_health_score ?? '—'}
                      </td>
                      <td>
                        {run.quality_score ? `${run.quality_score}%` : '—'}
                      </td>
                      <td>
                        {run.critic_approval ? (
                          <span className={`badge ${run.critic_approval === 'approved' ? 'badge-success' : 'badge-warning'}`}>
                            {run.critic_approval}
                          </span>
                        ) : '—'}
                      </td>
                      <td>{run.elapsed_seconds ? `${run.elapsed_seconds}s` : '—'}</td>
                      <td style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                        {new Date(run.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
