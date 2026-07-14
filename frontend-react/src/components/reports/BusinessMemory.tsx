import { useMemo } from 'react';
import type { RunRecord } from '../../lib/RunContext';
import { Cpu, TrendingUp, TrendingDown, RefreshCw, Zap } from 'lucide-react';

interface BusinessMemoryProps {
  runsList: RunRecord[];
  loading?: boolean;
}

export default function BusinessMemory({ runsList, loading }: BusinessMemoryProps) {
  const successfulRuns = useMemo(() => {
    return runsList
      .filter((r) => r.workflow_status === 'success' && r.executive_report)
      .slice(0, 5);
  }, [runsList]);

  const stats = useMemo(() => {
    if (successfulRuns.length < 2) return null;

    const healths = successfulRuns.map((r) => r.business_health_score ?? 0).reverse();
    const revenues = successfulRuns.map((r) => r.analytics_report?.kpis?.total_revenue ?? 0).reverse();
    const customers = successfulRuns.map((r) => r.analytics_report?.kpis?.customer_count ?? 0).reverse();

    const getTrend = (arr: number[]) => {
      if (arr.length < 2) return 'stable';
      const pct = arr[0] > 0 ? ((arr[arr.length - 1] - arr[0]) / arr[0]) * 100 : 0;
      if (pct > 3) return 'up';
      if (pct < -3) return 'down';
      return 'stable';
    };

    const getTrendPct = (arr: number[]) => {
      if (arr.length < 2) return 0;
      return arr[0] > 0 ? ((arr[arr.length - 1] - arr[0]) / arr[0]) * 100 : 0;
    };

    return {
      healthTrend: getTrend(healths),
      healthDiff: healths[healths.length - 1] - healths[0],
      revenueTrend: getTrend(revenues),
      revenuePct: getTrendPct(revenues),
      customerTrend: getTrend(customers),
      customerPct: getTrendPct(customers),
      runCount: successfulRuns.length
    };
  }, [successfulRuns]);

  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '220px' }}>
        <div style={{ width: '40%', height: '20px', background: 'var(--bg-input)', marginBottom: '15px' }} />
        <div style={{ height: '100px', background: 'var(--bg-input)' }} />
      </div>
    );
  }

  if (successfulRuns.length < 2 || !stats) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        AI Business Memory is accumulating historical observations (minimum 2 successful runs required).
      </div>
    );
  }

  const TrendIcon = ({ trend }: { trend: string }) => {
    if (trend === 'up') return <TrendingUp size={14} style={{ color: 'var(--success)' }} />;
    if (trend === 'down') return <TrendingDown size={14} style={{ color: 'var(--danger)' }} />;
    return <RefreshCw size={14} style={{ color: 'var(--warning)' }} />;
  };

  return (
    <div className="card" style={{ padding: 'var(--space-6)', borderLeft: '4px solid var(--accent-secondary)', background: 'linear-gradient(to right, rgba(124, 58, 237, 0.02), transparent)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
        <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <Cpu size={18} style={{ color: 'var(--accent-secondary)' }} />
          AI Business Memory
        </h3>
        <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', fontWeight: 600 }}>
          Analyzing Last {stats.runCount} Runs
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)', marginBottom: 'var(--space-5)' }}>
        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-card)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
            <span>Revenue Trend</span>
            <TrendIcon trend={stats.revenueTrend} />
          </div>
          <div style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
            {stats.revenuePct > 0 ? '▲' : stats.revenuePct < 0 ? '▼' : 'Stable'} {Math.abs(stats.revenuePct).toFixed(1)}%
          </div>
        </div>

        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-card)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
            <span>Customer Base Trend</span>
            <TrendIcon trend={stats.customerTrend} />
          </div>
          <div style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
            {stats.customerPct > 0 ? '▲' : stats.customerPct < 0 ? '▼' : 'Stable'} {Math.abs(stats.customerPct).toFixed(1)}%
          </div>
        </div>

        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-3) var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-card)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
            <span>Business Health Trend</span>
            <TrendIcon trend={stats.healthTrend} />
          </div>
          <div style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
            {stats.healthDiff > 0 ? `+${stats.healthDiff}` : stats.healthDiff < 0 ? `${stats.healthDiff}` : 'Stable'} pts
          </div>
        </div>
      </div>

      <div style={{ padding: 'var(--space-4)', background: 'rgba(124, 58, 237, 0.04)', borderRadius: 'var(--radius-md)', border: '1px solid rgba(124, 58, 237, 0.08)' }}>
        <h4 style={{ fontWeight: 700, fontSize: 'var(--font-size-sm)', color: 'var(--accent-secondary)', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: 'var(--space-2)' }}>
          <Zap size={14} /> AI Strategic Summary
        </h4>
        <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
          Over the last {stats.runCount} pipeline runs, your business health indicators show a{' '}
          <strong>{stats.healthTrend === 'up' ? 'steady improvement' : stats.healthTrend === 'down' ? 'concerning decline' : 'stable balance'}</strong>.
          {stats.revenuePct > 0
            ? ` Revenue gains (+${stats.revenuePct.toFixed(1)}%) are driving the positive margin momentum.`
            : ' Margin values remain standard despite volume fluctuations.'}
          {stats.customerPct < 0 && ' Action is required to address drops in retention rates.'}
        </p>
      </div>
    </div>
  );
}
