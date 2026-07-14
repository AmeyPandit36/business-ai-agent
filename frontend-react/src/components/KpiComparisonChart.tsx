import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

export interface KpiDataPoint {
  run_label: string;
  [kpiName: string]: string | number;
}


interface KpiComparisonChartProps {
  data: KpiDataPoint[];
  kpiKeys: string[];
}

const COLORS = ['#667eea', '#764ba2', '#4ade80', '#fbbf24', '#f87171', '#60a5fa'];

export default function KpiComparisonChart({ data, kpiKeys }: KpiComparisonChartProps) {
  if (!data.length || !kpiKeys.length) {
    return (
      <div className="empty-state">
        <h3>No KPI data to compare</h3>
        <p>Run multiple workflows to see KPI trends across runs.</p>
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 10 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(102,126,234,0.08)" />
        <XAxis
          dataKey="run_label"
          tick={{ fill: '#5c6380', fontSize: 11 }}
          axisLine={{ stroke: 'rgba(102,126,234,0.15)' }}
        />
        <YAxis
          tick={{ fill: '#5c6380', fontSize: 11 }}
          axisLine={{ stroke: 'rgba(102,126,234,0.15)' }}
        />
        <Tooltip
          contentStyle={{
            background: 'rgba(17,17,40,0.95)',
            border: '1px solid rgba(102,126,234,0.3)',
            borderRadius: '8px',
            fontSize: '12px',
            color: '#e8eaf6',
          }}
        />
        <Legend
          wrapperStyle={{ fontSize: '12px', color: '#9fa8c7' }}
        />
        {kpiKeys.map((key, i) => (
          <Line
            key={key}
            type="monotone"
            dataKey={key}
            stroke={COLORS[i % COLORS.length]}
            strokeWidth={2}
            dot={{ r: 4, fill: COLORS[i % COLORS.length] }}
            activeDot={{ r: 6 }}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
