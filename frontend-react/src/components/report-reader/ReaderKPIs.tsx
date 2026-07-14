import { DollarSign, Percent, Users, RefreshCw } from 'lucide-react';

interface ReaderKPIsProps {
  totalRevenue?: number;
  totalCost?: number;
  profitMargin?: number;
  customerCount?: number;
  repeatRate?: string;
}

export default function ReaderKPIs({ totalRevenue, totalCost, profitMargin, customerCount, repeatRate }: ReaderKPIsProps) {
  const formatCurrency = (val?: number) => {
    if (val === undefined || val === null) return '₹0';
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0
    }).format(val);
  };

  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)' }}>
        Key Performance Indicators
      </h3>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)' }}>
        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-secondary)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <DollarSign size={14} /> Total Revenue
          </div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
            {formatCurrency(totalRevenue)}
          </div>
        </div>

        {totalCost && totalCost > 0 && (
          <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-secondary)' }}>
            <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Percent size={14} /> Gross Profit Margin
            </div>
            <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--success)', marginTop: '4px' }}>
              {profitMargin?.toFixed(1)}%
            </div>
          </div>
        )}

        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-secondary)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Users size={14} /> Customer Base
          </div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
            {customerCount?.toLocaleString()}
          </div>
        </div>

        <div style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-secondary)' }}>
          <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <RefreshCw size={14} /> Repeat Customer Rate
          </div>
          <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--info)', marginTop: '4px' }}>
            {repeatRate}%
          </div>
        </div>
      </div>
    </div>
  );
}
