import KpiTrendCard from './KpiTrendCard';
import type { KpiPoint } from './useAnalyticsData';

interface KpiTrendStripProps {
  kpiSeries: KpiPoint[];
  latestRevenue: number;
  latestProfit: number;
  latestOrders: number;
  latestCustomers: number;
  latestHealth: number;
  revenueDelta: number | null;
  profitDelta: number | null;
  ordersDelta: number | null;
  customersDelta: number | null;
  healthDelta: number | null;
}

function fmt(n: number) {
  if (n >= 1_00_000) return `₹${(n / 1_00_000).toFixed(1)}L`;
  if (n >= 1_000) return `₹${(n / 1_000).toFixed(1)}K`;
  return `₹${n.toFixed(0)}`;
}

export default function KpiTrendStrip({
  kpiSeries,
  latestRevenue,
  latestProfit,
  latestOrders,
  latestCustomers,
  latestHealth,
  revenueDelta,
  profitDelta,
  ordersDelta,
  customersDelta,
  healthDelta,
}: KpiTrendStripProps) {
  const cards = [
    {
      id: 'kpi-revenue',
      label: 'Revenue',
      question: 'How is revenue changing?',
      value: fmt(latestRevenue),
      delta: revenueDelta,
      sparklineData: kpiSeries.map((p) => p.revenue),
      accent: 'var(--accent-primary)',
    },
    {
      id: 'kpi-profit',
      label: 'Gross Profit',
      question: 'Are we generating profit?',
      value: fmt(latestProfit),
      delta: profitDelta,
      sparklineData: kpiSeries.map((p) => p.profit),
      accent: '#22c55e',
    },
    {
      id: 'kpi-orders',
      label: 'Orders',
      question: 'Is order volume growing?',
      value: latestOrders.toLocaleString('en-IN'),
      delta: ordersDelta,
      sparklineData: kpiSeries.map((p) => p.orders),
      accent: '#f59e0b',
    },
    {
      id: 'kpi-customers',
      label: 'Customers',
      question: 'Are we retaining customers?',
      value: latestCustomers.toLocaleString('en-IN'),
      delta: customersDelta,
      sparklineData: kpiSeries.map((p) => p.customers),
      accent: '#6366f1',
    },
    {
      id: 'kpi-health',
      label: 'Business Health',
      question: 'What is our overall health?',
      value: `${latestHealth}/100`,
      delta: healthDelta,
      deltaIsAbsolute: true,
      deltaUnit: '',
      sparklineData: kpiSeries.map((p) => p.health),
      accent:
        latestHealth >= 85
          ? '#22c55e'
          : latestHealth >= 70
          ? '#f59e0b'
          : '#ef4444',
    },
  ];

  return (
    <div className="kpi-trend-strip">
      {cards.map((c) => (
        <KpiTrendCard key={c.id} {...c} />
      ))}
    </div>
  );
}
