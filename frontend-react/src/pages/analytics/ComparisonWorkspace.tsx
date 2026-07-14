import { useState, useMemo, useEffect } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts';
import { ArrowUp, ArrowDown, Cpu } from 'lucide-react';
import type { RunRecord } from '../../lib/RunContext';

interface ComparisonWorkspaceProps {
  runsList: RunRecord[];
}

const formatINR = (val: number) => {
  if (val >= 1_00_000) return `₹${(val / 1_00_000).toFixed(2)}L`;
  if (val >= 1_000) return `₹${(val / 1_000).toFixed(1)}K`;
  return `₹${val.toFixed(0)}`;
};

function getKpis(run: RunRecord | null) {
  return run?.analytics_report?.kpis ?? {};
}

function runLabel(run: RunRecord) {
  return run.filename.replace('daily_', '').replace(/\.(csv|xlsx?)$/i, '');
}

interface DiffBadgeProps {
  diff: number;
  type: 'percent' | 'absolute';
  unit?: string;
}

function DiffBadge({ diff, type, unit = '' }: DiffBadgeProps) {
  if (diff === 0) return <span style={{ color: 'var(--text-muted)' }}>—</span>;
  const pos = diff > 0;
  const color = pos ? 'var(--success)' : 'var(--danger)';
  const Icon = pos ? ArrowUp : ArrowDown;
  const label =
    type === 'percent'
      ? `${pos ? '+' : ''}${diff.toFixed(1)}%`
      : `${pos ? '+' : ''}${diff.toFixed(1)}${unit}`;
  return (
    <span style={{ color, fontWeight: 700, display: 'inline-flex', alignItems: 'center', gap: 2 }}>
      <Icon size={11} /> {label}
    </span>
  );
}

// Build AI comparison summary from two run records
function buildComparisonSummary(runA: RunRecord | null, runB: RunRecord | null): string {
  if (!runA || !runB) return '';
  const ka = getKpis(runA);
  const kb = getKpis(runB);

  const revA = ka.total_revenue ?? 0;
  const revB = kb.total_revenue ?? 0;
  const revDiff = revA > 0 ? ((revB - revA) / revA) * 100 : 0;

  const healthA = runA.business_health_score ?? 0;
  const healthB = runB.business_health_score ?? 0;
  const healthDiff = healthB - healthA;

  const custA = ka.customer_count ?? 0;
  const custB = kb.customer_count ?? 0;

  const winner = revB > revA ? 'B' : revA > revB ? 'A' : 'neither';

  const lines: string[] = [];

  // Observation
  lines.push(
    `📊 Observation: Run ${runLabel(runB)} vs Run ${runLabel(runA)} — Revenue ${revDiff >= 0 ? 'increased' : 'decreased'} by ${Math.abs(revDiff).toFixed(1)}%. ` +
    `Business health ${healthDiff >= 0 ? 'improved' : 'declined'} by ${Math.abs(healthDiff)} points.`
  );

  // Why
  lines.push(
    `🔍 Why: ${winner !== 'neither'
      ? `Run ${winner} outperformed on revenue, suggesting better product mix, higher basket size, or stronger customer turnout.`
      : 'Revenue was essentially flat between the two runs, indicating stable but not growing performance.'
    } ` +
    `${custB !== custA ? `Customer count ${custB > custA ? 'grew' : 'fell'} from ${custA} to ${custB}.` : 'Customer volume was consistent.'}`
  );

  // Business Impact
  lines.push(
    `💼 Business Impact: The ${Math.abs(revDiff).toFixed(1)}% revenue ${revDiff >= 0 ? 'gain' : 'loss'} represents ₹${Math.abs(revB - revA).toLocaleString('en-IN')} in absolute terms. ` +
    `${healthDiff < 0 ? 'A declining health score may signal emerging data quality or operational issues that compound over time.' : 'Improving health is a leading indicator of sustainable performance.'}`
  );

  // Recommendation
  const rec =
    revDiff < -10
      ? `Investigate what changed between these two runs — check for stock-outs, missing data, or demand shifts.`
      : revDiff > 10
      ? `The improvement in Run B is significant. Identify which products or categories drove it and sustain that momentum.`
      : `Performance is stable. Use the drill-down to compare individual product contributions between these two runs.`;
  lines.push(`✅ Recommendation: ${rec}`);

  return lines.join('\n\n');
}

const METRICS = [
  { label: 'Revenue', getA: (r: RunRecord) => getKpis(r).total_revenue ?? 0, format: formatINR, type: 'percent' as const, unit: '' },
  { label: 'Gross Profit', getA: (r: RunRecord) => getKpis(r).gross_profit ?? 0, format: formatINR, type: 'percent' as const, unit: '' },
  { label: 'Profit Margin', getA: (r: RunRecord) => getKpis(r).profit_margin_pct ?? 0, format: (v: number) => `${v.toFixed(1)}%`, type: 'absolute' as const, unit: 'pp' },
  { label: 'Total Orders', getA: (r: RunRecord) => getKpis(r).total_transactions ?? 0, format: (v: number) => v.toLocaleString('en-IN'), type: 'percent' as const, unit: '' },
  { label: 'Customer Count', getA: (r: RunRecord) => getKpis(r).customer_count ?? 0, format: (v: number) => v.toLocaleString('en-IN'), type: 'percent' as const, unit: '' },
  { label: 'Avg Order Value', getA: (r: RunRecord) => getKpis(r).average_transaction_value ?? 0, format: formatINR, type: 'percent' as const, unit: '' },
  { label: 'Business Health', getA: (r: RunRecord) => r.business_health_score ?? 0, format: (v: number) => `${v}/100`, type: 'absolute' as const, unit: 'pts' },
  { label: 'Quality Score', getA: (r: RunRecord) => r.quality_score ?? 0, format: (v: number) => `${v}%`, type: 'absolute' as const, unit: 'pp' },
  { label: 'Data Quality', getA: (r: RunRecord) => r.quality_score ?? 0, format: (v: number) => `${v}%`, type: 'absolute' as const, unit: '' },
  { label: 'Exec Duration', getA: (r: RunRecord) => r.elapsed_seconds ?? 0, format: (v: number) => `${v.toFixed(1)}s`, type: 'absolute' as const, unit: 's' },
];

export default function ComparisonWorkspace({ runsList }: ComparisonWorkspaceProps) {
  const successRuns = useMemo(
    () => runsList.filter((r) => r.workflow_status === 'success' && r.analytics_report),
    [runsList]
  );

  const [runIdA, setRunIdA] = useState('');
  const [runIdB, setRunIdB] = useState('');

  useEffect(() => {
    if (successRuns.length >= 1 && !runIdA) setRunIdA(successRuns[0].id);
    if (successRuns.length >= 2 && !runIdB) setRunIdB(successRuns[1].id);
  }, [successRuns, runIdA, runIdB]);

  const runA = useMemo(() => successRuns.find((r) => r.id === runIdA) ?? null, [successRuns, runIdA]);
  const runB = useMemo(() => successRuns.find((r) => r.id === runIdB) ?? null, [successRuns, runIdB]);

  const comparisonSummary = useMemo(() => buildComparisonSummary(runA, runB), [runA, runB]);

  // Build overlaid trend data for the two runs side-by-side
  const overlaidData = useMemo(() => {
    if (!runA || !runB) return [];
    const ka = getKpis(runA);
    const kb = getKpis(runB);
    return [
      { metric: 'Revenue', A: ka.total_revenue ?? 0, B: kb.total_revenue ?? 0 },
      { metric: 'Profit', A: ka.gross_profit ?? 0, B: kb.gross_profit ?? 0 },
      { metric: 'Orders ×100', A: (ka.total_transactions ?? 0) * 100, B: (kb.total_transactions ?? 0) * 100 },
    ];
  }, [runA, runB]);

  const sections = useMemo(() => {
    if (!comparisonSummary) return [];
    return comparisonSummary.split('\n\n').map((block) => {
      const match = block.match(/^([\p{Emoji}]\s*)?([^:]+):\s*([\s\S]+)$/u);
      if (match) return { icon: match[1]?.trim() ?? '•', title: match[2].trim(), body: match[3].trim() };
      return { icon: '•', title: 'Note', body: block };
    });
  }, [comparisonSummary]);

  if (successRuns.length < 2) {
    return (
      <div className="analytics-empty-state analytics-empty-state--card">
        <div className="analytics-empty-icon">⚖️</div>
        <div className="analytics-empty-title">Comparison Mode requires 2 successful runs</div>
        <div className="analytics-empty-hint">
          Upload and process at least two CSV files to compare performance periods. Each processed run creates a snapshot that can be compared here.
        </div>
      </div>
    );
  }

  return (
    <div className="analytics-chart-card comparison-workspace">
      <div className="analytics-chart-header">
        <div>
          <div className="analytics-chart-question">How do two business periods compare?</div>
          <div className="analytics-chart-title">Comparison Mode</div>
        </div>
      </div>

      {/* Run selectors */}
      <div className="comparison-selectors">
        {([['A', runIdA, setRunIdA], ['B', runIdB, setRunIdB]] as const).map(([label, val, setter]) => (
          <div key={label} className="comparison-selector-group">
            <div className="comparison-selector-label">
              <span className={`comparison-run-badge comparison-run-badge--${label.toLowerCase()}`}>{label}</span>
              {label === 'A' ? 'Base Period' : 'Comparison Period'}
            </div>
            <select
              className="analytics-filter-select"
              style={{ width: '100%' }}
              value={val}
              onChange={(e) => setter(e.target.value)}
            >
              {successRuns.map((r) => (
                <option key={r.id} value={r.id}>
                  {runLabel(r)} · {new Date(r.created_at).toLocaleDateString('en-IN')}
                </option>
              ))}
            </select>
          </div>
        ))}
      </div>

      {runA && runB && (
        <>
          {/* Metric comparison table */}
          <div className="table-container" style={{ marginTop: 'var(--space-4)' }}>
            <table>
              <thead>
                <tr>
                  <th>Metric</th>
                  <th style={{ color: '#6366f1' }}>Run A · {runLabel(runA)}</th>
                  <th style={{ color: '#22c55e' }}>Run B · {runLabel(runB)}</th>
                  <th style={{ textAlign: 'right' }}>B vs A</th>
                </tr>
              </thead>
              <tbody>
                {METRICS.filter((m, i, arr) => arr.findIndex((mm) => mm.label === m.label) === i).map((m) => {
                  const valA = m.getA(runA);
                  const valB = m.getA(runB);
                  const diff =
                    m.type === 'percent'
                      ? valA > 0 ? ((valB - valA) / valA) * 100 : 0
                      : valB - valA;
                  return (
                    <tr key={m.label}>
                      <td style={{ fontWeight: 600 }}>{m.label}</td>
                      <td>{m.format(valA)}</td>
                      <td>{m.format(valB)}</td>
                      <td style={{ textAlign: 'right' }}>
                        <DiffBadge diff={diff} type={m.type} unit={m.unit} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Overlaid visual */}
          {overlaidData.length > 0 && (
            <div style={{ marginTop: 'var(--space-6)' }}>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 8 }}>Visual comparison (key metrics)</div>
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={overlaidData} margin={{ top: 0, right: 8, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(102,126,234,0.07)" />
                  <XAxis dataKey="metric" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 9 }} axisLine={false} tickLine={false} width={45} tickFormatter={formatINR} />
                  <Tooltip
                    contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--glass-border)', borderRadius: 8, fontSize: 11 }}
                    formatter={(v: any) => formatINR(Number(v))}
                  />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Line type="monotone" dataKey="A" name={`A · ${runLabel(runA)}`} stroke="#6366f1" strokeWidth={2} dot={{ r: 4, fill: '#6366f1' }} />
                  <Line type="monotone" dataKey="B" name={`B · ${runLabel(runB)}`} stroke="#22c55e" strokeWidth={2} dot={{ r: 4, fill: '#22c55e' }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* AI Comparison Summary */}
          <div className="comparison-ai-summary">
            <div className="comparison-ai-summary-header">
              <Cpu size={14} style={{ color: 'var(--accent-secondary)' }} />
              <span>AI Comparison Summary</span>
            </div>
            <div className="comparison-ai-summary-body">
              {sections.map((s, i) => (
                <div key={i} className="ai-insight-section">
                  <div className="ai-insight-section-title">
                    <span>{s.icon}</span>
                    <strong>{s.title}</strong>
                  </div>
                  <p className="ai-insight-section-body">{s.body}</p>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
