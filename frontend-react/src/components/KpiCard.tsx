import type { ReactNode } from 'react';

interface KpiCardProps {
  label: string;
  value: string | number;
  icon?: ReactNode;
}

export default function KpiCard({ label, value, icon }: KpiCardProps) {
  return (
    <div className="kpi-card">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      {icon && <div className="kpi-icon">{icon}</div>}
    </div>
  );
}
