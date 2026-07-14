import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from 'recharts';
import AiInsightPanel from './AiInsightPanel';
import type { CategoryPoint } from './useAnalyticsData';

interface TopCategoriesChartProps {
  data: CategoryPoint[];
  insight: string;
  onSliceClick?: (category: CategoryPoint) => void;
}

const CATEGORY_COLORS = [
  '#6366f1', '#8b5cf6', '#06b6d4', '#22c55e',
  '#f59e0b', '#ef4444', '#ec4899', '#14b8a6',
];

const formatINR = (val: number) => {
  if (val >= 1_00_000) return `₹${(val / 1_00_000).toFixed(1)}L`;
  if (val >= 1_000) return `₹${(val / 1_000).toFixed(1)}K`;
  return `₹${val}`;
};

const CustomTooltip = ({ active, payload }: any) => {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload as CategoryPoint;
  return (
    <div className="analytics-tooltip">
      <div className="analytics-tooltip-title">{d.category}</div>
      <div className="analytics-tooltip-row">
        <span>Revenue</span>
        <strong>{formatINR(d.revenue)}</strong>
      </div>
      <div className="analytics-tooltip-row">
        <span>Share</span>
        <strong>{d.pct}%</strong>
      </div>
      <div className="analytics-tooltip-row" style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 4 }}>
        Click to explore →
      </div>
    </div>
  );
};

const renderLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, pct }: any) => {
  if (pct < 8) return null; // skip tiny slices
  const RADIAN = Math.PI / 180;
  const radius = innerRadius + (outerRadius - innerRadius) * 0.5;
  const x = cx + radius * Math.cos(-midAngle * RADIAN);
  const y = cy + radius * Math.sin(-midAngle * RADIAN);
  return (
    <text x={x} y={y} fill="white" textAnchor="middle" dominantBaseline="central" fontSize={11} fontWeight={700}>
      {`${pct}%`}
    </text>
  );
};

export default function TopCategoriesChart({ data, insight, onSliceClick }: TopCategoriesChartProps) {
  const hasData = data.length > 0;

  return (
    <div className="analytics-chart-card">
      <div className="analytics-chart-header">
        <div>
          <div className="analytics-chart-question">Which categories drive the most revenue?</div>
          <div className="analytics-chart-title">Revenue by Category</div>
        </div>
      </div>

      <div className="analytics-chart-body">
        {!hasData ? (
          <div className="analytics-empty-state">
            <div className="analytics-empty-icon">🗂️</div>
            <div className="analytics-empty-title">No category data available</div>
            <div className="analytics-empty-hint">
              Category data is derived from product sales. Ensure your product catalogue includes category assignments and re-run the pipeline.
            </div>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={data}
                dataKey="revenue"
                nameKey="category"
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={100}
                paddingAngle={2}
                labelLine={false}
                label={renderLabel}
                onClick={(d: any) => onSliceClick && onSliceClick(d.payload)}
                cursor={onSliceClick ? 'pointer' : 'default'}
              >
                {data.map((_, i) => (
                  <Cell key={i} fill={CATEGORY_COLORS[i % CATEGORY_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
              <Legend
                iconType="circle"
                iconSize={8}
                wrapperStyle={{ fontSize: 11, color: 'var(--text-secondary)' }}
              />
            </PieChart>
          </ResponsiveContainer>
        )}
      </div>

      <AiInsightPanel insight={insight} />
    </div>
  );
}
