import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import AiInsightPanel from './AiInsightPanel';
import type { KpiPoint, CustomerSegmentPoint } from './useAnalyticsData';

interface CustomerTrendsChartProps {
  kpiSeries: KpiPoint[];
  segments: CustomerSegmentPoint[];
  insight: string;
  onSegmentClick?: (segment: CustomerSegmentPoint) => void;
}

const SEGMENT_COLORS: Record<string, string> = {
  '⭐ VIP': '#f59e0b',
  'Repeat Customer': '#6366f1',
  'One-Time Customer': '#94a3b8',
};

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="analytics-tooltip">
      <div className="analytics-tooltip-title">{label}</div>
      {payload.map((p: any) => (
        <div key={p.dataKey} className="analytics-tooltip-row">
          <span>{p.name}</span>
          <strong style={{ color: p.color }}>{p.value}</strong>
        </div>
      ))}
    </div>
  );
};

export default function CustomerTrendsChart({ kpiSeries, segments, insight, onSegmentClick }: CustomerTrendsChartProps) {
  const hasTrend = kpiSeries.length > 1;
  const hasSegments = segments.length > 0;

  return (
    <div className="analytics-chart-card">
      <div className="analytics-chart-header">
        <div>
          <div className="analytics-chart-question">Are we retaining customers across runs?</div>
          <div className="analytics-chart-title">Customer Trends</div>
        </div>
      </div>

      <div className="analytics-chart-body" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        {/* Customer count trend */}
        {hasTrend ? (
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 6 }}>
              Unique customers per run
            </div>
            <ResponsiveContainer width="100%" height={130}>
              <BarChart data={kpiSeries} margin={{ top: 0, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(102,126,234,0.07)" />
                <XAxis dataKey="date" tick={{ fill: 'var(--text-muted)', fontSize: 9 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 9 }} axisLine={false} tickLine={false} width={30} />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="customers" name="Customers" fill="var(--accent-primary)" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          !hasSegments && (
            <div className="analytics-empty-state">
              <div className="analytics-empty-icon">👥</div>
              <div className="analytics-empty-title">Insufficient data for customer trends</div>
              <div className="analytics-empty-hint">
                Run the pipeline on at least 2 different days to see customer count trends over time.
              </div>
            </div>
          )
        )}

        {/* Segment breakdown */}
        {hasSegments && (
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 8 }}>
              Customer segments (current run)
            </div>
            <div className="customer-segment-list">
              {segments.map((s) => (
                <div
                  key={s.segment}
                  className="customer-segment-row"
                  onClick={() => onSegmentClick && onSegmentClick(s)}
                  style={{ cursor: onSegmentClick ? 'pointer' : 'default' }}
                >
                  <div className="customer-segment-info">
                    <span
                      className="customer-segment-dot"
                      style={{ background: SEGMENT_COLORS[s.segment] ?? 'var(--accent-primary)' }}
                    />
                    <span className="customer-segment-name">{s.segment}</span>
                    <span className="customer-segment-count">{s.count.toLocaleString('en-IN')}</span>
                  </div>
                  <div className="customer-segment-bar-track">
                    <div
                      className="customer-segment-bar-fill"
                      style={{
                        width: `${s.pct}%`,
                        background: SEGMENT_COLORS[s.segment] ?? 'var(--accent-primary)',
                      }}
                    />
                  </div>
                  <span className="customer-segment-pct">{s.pct}%</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <AiInsightPanel insight={insight} />
    </div>
  );
}
