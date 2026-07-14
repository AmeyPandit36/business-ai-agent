import { useMemo } from 'react';
import { ResponsiveContainer, LineChart, Line } from 'recharts';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

interface KpiTrendCardProps {
  id: string;
  label: string;
  question: string;
  value: string;
  delta: number | null;       // percentage delta vs prev run
  deltaIsAbsolute?: boolean;  // for health score (absolute points, not pct)
  deltaUnit?: string;
  sparklineData: number[];    // last N values
  accent?: string;
  onClick?: () => void;
}

export default function KpiTrendCard({
  id,
  label,
  question,
  value,
  delta,
  deltaIsAbsolute,
  deltaUnit = '%',
  sparklineData,
  accent = 'var(--accent-primary)',
  onClick,
}: KpiTrendCardProps) {
  const sparkData = useMemo(
    () => sparklineData.map((v, i) => ({ i, v })),
    [sparklineData]
  );

  const hasDelta = delta !== null;
  const isPositive = hasDelta && delta! >= 0;
  const isNeutral = hasDelta && Math.abs(delta!) < 0.1;

  const TrendIcon = isNeutral ? Minus : isPositive ? TrendingUp : TrendingDown;
  const trendColor = isNeutral
    ? 'var(--text-muted)'
    : isPositive
    ? 'var(--success)'
    : 'var(--danger)';

  const deltaLabel = hasDelta
    ? `${delta! > 0 ? '+' : ''}${delta!.toFixed(1)}${deltaUnit}${deltaIsAbsolute ? ' pts' : ''} vs prev`
    : 'First run';

  return (
    <div
      id={id}
      className={`kpi-trend-card${onClick ? ' kpi-trend-card--clickable' : ''}`}
      onClick={onClick}
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={onClick ? (e) => e.key === 'Enter' && onClick() : undefined}
    >
      {/* Business question */}
      <div className="kpi-trend-question">{question}</div>

      {/* Label */}
      <div className="kpi-trend-label">{label}</div>

      {/* Main value */}
      <div className="kpi-trend-value" style={{ color: accent }}>
        {value}
      </div>

      {/* Delta badge */}
      {hasDelta && (
        <div className="kpi-trend-delta" style={{ color: trendColor }}>
          <TrendIcon size={11} />
          <span>{deltaLabel}</span>
        </div>
      )}
      {!hasDelta && (
        <div className="kpi-trend-delta" style={{ color: 'var(--text-muted)' }}>
          <Minus size={11} />
          <span>First run</span>
        </div>
      )}

      {/* Sparkline */}
      {sparkData.length > 1 && (
        <div className="kpi-trend-sparkline">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={sparkData}>
              <Line
                type="monotone"
                dataKey="v"
                stroke={accent}
                strokeWidth={1.5}
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
