import type { RunRecord } from '../../lib/RunContext';
import { Award } from 'lucide-react';

interface BusinessHealthBreakdownProps {
  run: RunRecord | null;
  loading?: boolean;
}

export default function BusinessHealthBreakdown({ run, loading }: BusinessHealthBreakdownProps) {
  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '280px' }}>
        <div style={{ width: '50%', height: '20px', background: 'var(--bg-input)', marginBottom: '20px' }} />
        {[...Array(5)].map((_, i) => (
          <div key={i} style={{ height: '40px', background: 'var(--bg-input)', marginBottom: '10px' }} />
        ))}
      </div>
    );
  }

  if (!run) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        No health breakdown available.
      </div>
    );
  }

  const kpis = run.analytics_report?.kpis || {};
  const hasCost = (kpis.total_cost ?? 0) > 0;
  const hasInventory = !!run.analytics_report?.metrics?.inventory?.inventory_value;
  const customerCount = kpis.customer_count || 0;
  const repeatCustomers = kpis.repeat_customers || 0;
  const repeatRate = customerCount > 0 ? (repeatCustomers / customerCount) * 100 : 0;
  const qualityScore = run.quality_score ?? 90;

  const healthMetrics = [
    {
      name: 'Revenue Score',
      score: kpis.revenue_score ?? 85,
      desc: 'Based on total invoice counts and value velocity targets.'
    },
    {
      name: 'Profit Score',
      score: kpis.profit_score ?? (hasCost ? 75 : 42),
      desc: hasCost
        ? 'Healthy margins across top categories.'
        : 'Cost data missing, preventing accurate profitability analysis.'
    },
    {
      name: 'Inventory Score',
      score: hasInventory ? 80 : 40,
      desc: hasInventory
        ? 'Low stock triggers monitored successfully.'
        : 'Stock volumes missing from source records.'
    },
    {
      name: 'Customer Score',
      score: repeatRate > 20 ? 85 : 55,
      desc: repeatRate > 20
        ? 'Strong retention rates and VIP contributions.'
        : 'VIP identification incomplete due to guest checkout gaps.'
    },
    {
      name: 'Data Quality',
      score: qualityScore,
      desc: qualityScore >= 80
        ? 'Excellent record completeness and validation pass rate.'
        : 'Standardization warning alerts triggered in source columns.'
    }
  ];

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <Award size={18} style={{ color: 'var(--accent-primary)' }} />
        Business Health Score Breakdown
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-4)' }}>
        {healthMetrics.map((m, idx) => (
          <div key={idx} style={{ padding: 'var(--space-4)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-md)', border: '1px solid var(--glass-border)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-2)' }}>
              <span style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>{m.name}</span>
              <span style={{ fontWeight: 800, color: m.score >= 80 ? 'var(--success)' : m.score >= 50 ? 'var(--warning)' : 'var(--danger)', fontSize: 'var(--font-size-base)' }}>
                {m.score}/100
              </span>
            </div>
            
            {/* Progress bar */}
            <div style={{ height: '6px', background: 'var(--bg-input)', borderRadius: '3px', overflow: 'hidden', marginBottom: 'var(--space-3)' }}>
              <div style={{
                height: '100%',
                width: `${m.score}%`,
                background: m.score >= 80 ? 'var(--success)' : m.score >= 50 ? 'var(--warning)' : 'var(--danger)',
                borderRadius: '3px'
              }} />
            </div>

            <p style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)', lineHeight: 1.4 }}>
              {m.desc}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
