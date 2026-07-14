import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from 'recharts';
import AiInsightPanel from './AiInsightPanel';
import type { KpiPoint } from './useAnalyticsData';

interface HealthAnnotation {
  date: string;
  label: string;
  type: 'positive' | 'negative' | 'neutral';
}

interface HealthTrendChartProps {
  data: KpiPoint[];
  annotations: HealthAnnotation[];
  insight: string;
}

const THRESHOLDS = [
  { value: 85, label: 'Excellent', color: '#22c55e' },
  { value: 70, label: 'Moderate', color: '#f59e0b' },
];

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  const score = payload[0].value as number;
  const tier =
    score >= 85 ? { label: 'Excellent', color: '#22c55e' } :
    score >= 70 ? { label: 'Moderate', color: '#f59e0b' } :
    { label: 'Needs Attention', color: '#ef4444' };
  return (
    <div className="analytics-tooltip">
      <div className="analytics-tooltip-title">{label}</div>
      <div className="analytics-tooltip-row">
        <span>Health Score</span>
        <strong style={{ color: tier.color }}>{score}/100</strong>
      </div>
      <div className="analytics-tooltip-row">
        <span>Status</span>
        <strong style={{ color: tier.color }}>{tier.label}</strong>
      </div>
    </div>
  );
};

export default function HealthTrendChart({ data, annotations, insight }: HealthTrendChartProps) {
  const hasData = data.length > 0;

  // Map annotation dates to the closest data point for visual markers
  const annotationDates = new Set(annotations.map((a) => a.date));

  return (
    <div className="analytics-chart-card">
      <div className="analytics-chart-header">
        <div>
          <div className="analytics-chart-question">Is the business getting healthier?</div>
          <div className="analytics-chart-title">Business Health Trend</div>
        </div>
        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
          {THRESHOLDS.map((t) => (
            <div key={t.value} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 10, color: 'var(--text-muted)' }}>
              <div style={{ width: 12, height: 2, background: t.color, borderRadius: 1 }} />
              <span>{t.label} ({t.value})</span>
            </div>
          ))}
        </div>
      </div>

      <div className="analytics-chart-body">
        {!hasData ? (
          <div className="analytics-empty-state">
            <div className="analytics-empty-icon">❤️</div>
            <div className="analytics-empty-title">No health score data yet</div>
            <div className="analytics-empty-hint">
              Run at least one complete pipeline cycle to generate a business health score.
            </div>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart
              data={data}
              margin={{ top: 10, right: 16, left: 0, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(102,126,234,0.07)" />
              <XAxis
                dataKey="date"
                tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                domain={[30, 100]}
                tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                width={35}
              />
              <Tooltip content={<CustomTooltip />} />

              {/* Threshold reference lines */}
              {THRESHOLDS.map((t) => (
                <ReferenceLine
                  key={t.value}
                  y={t.value}
                  stroke={t.color}
                  strokeDasharray="4 4"
                  strokeWidth={1}
                  label={{ value: t.label, fill: t.color, fontSize: 9, position: 'insideTopRight' }}
                />
              ))}

              <Line
                type="monotone"
                dataKey="health"
                stroke="var(--accent-primary)"
                strokeWidth={2.5}
                dot={(props: any) => {
                  const { cx, cy, payload } = props;
                  const isAnnotated = annotationDates.has(payload.date);
                  const color =
                    payload.health >= 85 ? '#22c55e' :
                    payload.health >= 70 ? '#f59e0b' :
                    '#ef4444';
                  return (
                    <circle
                      key={`dot-${payload.date}`}
                      cx={cx}
                      cy={cy}
                      r={isAnnotated ? 6 : 4}
                      fill={color}
                      stroke={isAnnotated ? 'white' : color}
                      strokeWidth={isAnnotated ? 2 : 0}
                    />
                  );
                }}
                activeDot={{ r: 6 }}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Annotations log */}
      {annotations.length > 0 && (
        <div className="health-annotations">
          <div className="health-annotations-title">Notable Events</div>
          <div className="health-annotations-list">
            {annotations.map((a, i) => (
              <div key={i} className={`health-annotation health-annotation--${a.type}`}>
                <span className="health-annotation-date">{a.date}</span>
                <span className="health-annotation-label">{a.label}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <AiInsightPanel insight={insight} />
    </div>
  );
}
