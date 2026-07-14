import { useState, useMemo, useEffect } from 'react';
import type { RunRecord } from '../../lib/RunContext';
import { RefreshCw, ArrowUp, ArrowDown } from 'lucide-react';

interface ReportComparisonProps {
  runsList: RunRecord[];
  loading?: boolean;
}

export default function ReportComparison({ runsList, loading }: ReportComparisonProps) {
  const successfulRuns = useMemo(() => {
    return runsList.filter((r) => r.workflow_status === 'success' && r.executive_report);
  }, [runsList]);

  const [runIdA, setRunIdA] = useState<string>('');
  const [runIdB, setRunIdB] = useState<string>('');

  useEffect(() => {
    if (successfulRuns.length >= 2) {
      if (!runIdA) setRunIdA(successfulRuns[0].id);
      if (!runIdB) setRunIdB(successfulRuns[1].id);
    } else if (successfulRuns.length === 1) {
      if (!runIdA) setRunIdA(successfulRuns[0].id);
    }
  }, [successfulRuns, runIdA, runIdB]);

  const runA = useMemo(() => successfulRuns.find((r) => r.id === runIdA) || null, [successfulRuns, runIdA]);
  const runB = useMemo(() => successfulRuns.find((r) => r.id === runIdB) || null, [successfulRuns, runIdB]);

  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '240px' }}>
        <div style={{ width: '40%', height: '20px', background: 'var(--bg-input)', marginBottom: '20px' }} />
        <div style={{ height: '80px', background: 'var(--bg-input)' }} />
      </div>
    );
  }

  if (successfulRuns.length < 2) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        At least two successful runs are required to run comparative intelligence audits.
      </div>
    );
  }

  const getKpis = (run: RunRecord | null) => run?.analytics_report?.kpis || {};

  const formatCurrency = (val: number | undefined) => {
    if (val === undefined || val === null) return '₹0';
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(val);
  };

  const metrics = [
    { label: 'Business Health', valA: runA?.business_health_score ?? 0, valB: runB?.business_health_score ?? 0, format: (v: number) => `${v}/100`, diffType: 'absolute' as const },
    { label: 'Revenue', valA: getKpis(runA).total_revenue ?? 0, valB: getKpis(runB).total_revenue ?? 0, format: formatCurrency, diffType: 'percent' as const },
    { label: 'Cost Price', valA: getKpis(runA).total_cost ?? 0, valB: getKpis(runB).total_cost ?? 0, format: formatCurrency, diffType: 'percent' as const },
    { label: 'Profit Margin', valA: getKpis(runA).profit_margin_pct ?? 0, valB: getKpis(runB).profit_margin_pct ?? 0, format: (v: number) => `${v.toFixed(1)}%`, diffType: 'absolute' as const },
    { label: 'Data Quality Score', valA: runA?.quality_score ?? 0, valB: runB?.quality_score ?? 0, format: (v: number) => `${v}%`, diffType: 'absolute' as const },
    { label: 'Customer Count', valA: getKpis(runA).customer_count ?? 0, valB: getKpis(runB).customer_count ?? 0, format: (v: number) => v.toLocaleString(), diffType: 'percent' as const },
  ];

  const renderDiff = (diff: number, type: 'absolute' | 'percent') => {
    if (diff === 0) return <span style={{ color: 'var(--text-muted)' }}>—</span>;
    const isPositive = diff > 0;
    const color = isPositive ? 'var(--success)' : 'var(--danger)';
    const Icon = isPositive ? ArrowUp : ArrowDown;
    const label = type === 'percent'
      ? `${isPositive ? '+' : ''}${diff.toFixed(1)}%`
      : `${isPositive ? '+' : ''}${diff.toFixed(0)}`;
    return (
      <span style={{ color, fontWeight: 700, display: 'inline-flex', alignItems: 'center', gap: '2px' }}>
        <Icon size={12} /> {label}
      </span>
    );
  };

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <RefreshCw size={18} style={{ color: 'var(--accent-secondary)' }} />
        AI Report Comparison Panel
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
        {(['A', 'B'] as const).map((label) => (
          <div key={label}>
            <div style={{ fontSize: 'var(--font-size-xs)', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '4px' }}>
              {label === 'A' ? 'Base Report (A)' : 'Comparison Report (B)'}
            </div>
            <select
              value={label === 'A' ? runIdA : runIdB}
              onChange={(e) => label === 'A' ? setRunIdA(e.target.value) : setRunIdB(e.target.value)}
              style={{ width: '100%', padding: 'var(--space-2)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--glass-border)', fontSize: 'var(--font-size-sm)', background: 'var(--bg-card)' }}
            >
              {successfulRuns.map((r) => (
                <option key={r.id} value={r.id}>{r.filename} ({new Date(r.created_at).toLocaleDateString()})</option>
              ))}
            </select>
          </div>
        ))}
      </div>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Metric Area</th>
              <th>Report A</th>
              <th>Report B</th>
              <th style={{ textAlign: 'right' }}>Difference</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((m, idx) => {
              const diff = m.diffType === 'percent'
                ? (m.valA > 0 ? ((m.valB - m.valA) / m.valA) * 100 : 0)
                : (m.valB - m.valA);
              return (
                <tr key={idx}>
                  <td style={{ fontWeight: 600 }}>{m.label}</td>
                  <td>{m.format(m.valA)}</td>
                  <td>{m.format(m.valB)}</td>
                  <td style={{ textAlign: 'right' }}>{renderDiff(diff, m.diffType)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
