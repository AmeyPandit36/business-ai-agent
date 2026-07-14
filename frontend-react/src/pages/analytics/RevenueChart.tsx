import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from 'recharts';
import AiInsightPanel from './AiInsightPanel';
import type { KpiPoint } from './useAnalyticsData';

interface RevenueChartProps {
  data: KpiPoint[];
  insight: string;
  onPointClick?: (point: KpiPoint) => void;
}

const formatINR = (val: number) => {
  if (val >= 1_00_000) return `₹${(val / 1_00_000).toFixed(1)}L`;
  if (val >= 1_000) return `₹${(val / 1_000).toFixed(1)}K`;
  return `₹${val}`;
};

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload as KpiPoint;
  return (
    <div className="analytics-tooltip">
      <div className="analytics-tooltip-title">{label}</div>
      <div className="analytics-tooltip-row">
        <span>Revenue</span>
        <strong>{formatINR(d.revenue)}</strong>
      </div>
      <div className="analytics-tooltip-row">
        <span>Orders</span>
        <strong>{d.orders}</strong>
      </div>
      <div className="analytics-tooltip-row">
        <span>Avg Order</span>
        <strong>{formatINR(d.avgOrderValue)}</strong>
      </div>
    </div>
  );
};

export default function RevenueChart({ data, insight, onPointClick }: RevenueChartProps) {
  const hasData = data.length > 0;

  // Compute average for reference line
  const avg = hasData
    ? Math.round(data.reduce((s, d) => s + d.revenue, 0) / data.length)
    : 0;

  return (
    <div className="analytics-chart-card">
      <div className="analytics-chart-header">
        <div>
          <div className="analytics-chart-question">How is revenue changing over time?</div>
          <div className="analytics-chart-title">Revenue Trend</div>
        </div>
      </div>

      <div className="analytics-chart-body">
        {!hasData ? (
          <div className="analytics-empty-state">
            <div className="analytics-empty-icon">📈</div>
            <div className="analytics-empty-title">No revenue data in this date range</div>
            <div className="analytics-empty-hint">
              Try extending the date range or run the pipeline on more days to build a trend.
            </div>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart
              data={data}
              margin={{ top: 10, right: 16, left: 0, bottom: 0 }}
              onClick={(e: any) => {
                if (e?.activePayload?.[0]?.payload && onPointClick) {
                  onPointClick(e.activePayload[0].payload as KpiPoint);
                }
              }}
            >
              <defs>
                <linearGradient id="rev-gradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="var(--accent-primary)" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="var(--accent-primary)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(102,126,234,0.07)" />
              <XAxis
                dataKey="date"
                tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tickFormatter={formatINR}
                tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                width={55}
              />
              <Tooltip content={<CustomTooltip />} />
              {data.length > 2 && (
                <ReferenceLine
                  y={avg}
                  stroke="var(--accent-secondary)"
                  strokeDasharray="4 4"
                  label={{ value: `Avg ${formatINR(avg)}`, fill: 'var(--text-muted)', fontSize: 9, position: 'insideTopRight' }}
                />
              )}
              <Area
                type="monotone"
                dataKey="revenue"
                stroke="var(--accent-primary)"
                strokeWidth={2.5}
                fill="url(#rev-gradient)"
                activeDot={{ r: 5, fill: 'var(--accent-primary)', cursor: onPointClick ? 'pointer' : 'default' }}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>

      <AiInsightPanel insight={insight} />
    </div>
  );
}
