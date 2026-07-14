import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  CartesianGrid,
} from 'recharts';
import AiInsightPanel from './AiInsightPanel';
import type { ProductPoint } from './useAnalyticsData';

interface TopProductsChartProps {
  data: ProductPoint[];
  insight: string;
  onBarClick?: (product: ProductPoint) => void;
}

const PALETTE = [
  'var(--accent-primary)',
  'rgba(99,102,241,0.75)',
  'rgba(99,102,241,0.60)',
  'rgba(99,102,241,0.48)',
  'rgba(99,102,241,0.38)',
];

const formatINR = (val: number) => {
  if (val >= 1_00_000) return `₹${(val / 1_00_000).toFixed(1)}L`;
  if (val >= 1_000) return `₹${(val / 1_000).toFixed(1)}K`;
  return `₹${val}`;
};

const CustomTooltip = ({ active, payload }: any) => {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload as ProductPoint;
  return (
    <div className="analytics-tooltip">
      <div className="analytics-tooltip-title">{d.product}</div>
      {d.category && (
        <div className="analytics-tooltip-row">
          <span>Category</span>
          <strong>{d.category}</strong>
        </div>
      )}
      <div className="analytics-tooltip-row">
        <span>Revenue</span>
        <strong>{formatINR(d.revenue)}</strong>
      </div>
      {d.qty > 0 && (
        <div className="analytics-tooltip-row">
          <span>Units Sold</span>
          <strong>{d.qty.toLocaleString('en-IN')}</strong>
        </div>
      )}
      <div className="analytics-tooltip-row" style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 4 }}>
        Click to explore this product →
      </div>
    </div>
  );
};

export default function TopProductsChart({ data, insight, onBarClick }: TopProductsChartProps) {
  const hasData = data.length > 0;

  const chartData = data.map((p) => ({
    ...p,
    shortName: p.product.length > 14 ? p.product.slice(0, 13) + '…' : p.product,
  }));

  return (
    <div className="analytics-chart-card">
      <div className="analytics-chart-header">
        <div>
          <div className="analytics-chart-question">Which products generate the most revenue?</div>
          <div className="analytics-chart-title">Top Revenue Contributors</div>
        </div>
        {hasData && (
          <div className="analytics-chart-badge">Top {data.length}</div>
        )}
      </div>

      <div className="analytics-chart-body">
        {!hasData ? (
          <div className="analytics-empty-state">
            <div className="analytics-empty-icon">🏆</div>
            <div className="analytics-empty-title">No product data available</div>
            <div className="analytics-empty-hint">
              Product revenue data is populated once a pipeline run completes successfully.
              Try clearing any active category or brand filters.
            </div>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={280}>
            <BarChart
              data={chartData}
              layout="vertical"
              margin={{ top: 0, right: 16, left: 8, bottom: 0 }}
              onClick={(e: any) => {
                if (e?.activePayload?.[0]?.payload && onBarClick) {
                  onBarClick(e.activePayload[0].payload as ProductPoint);
                }
              }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="rgba(102,126,234,0.07)" />
              <XAxis
                type="number"
                tickFormatter={formatINR}
                tick={{ fill: 'var(--text-muted)', fontSize: 9 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                type="category"
                dataKey="shortName"
                tick={{ fill: 'var(--text-secondary)', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                width={110}
              />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(99,102,241,0.06)' }} />
              <Bar
                dataKey="revenue"
                radius={[0, 4, 4, 0]}
                cursor={onBarClick ? 'pointer' : 'default'}
              >
                {chartData.map((_, i) => (
                  <Cell key={i} fill={PALETTE[Math.min(i, PALETTE.length - 1)]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      <AiInsightPanel insight={insight} />
    </div>
  );
}
