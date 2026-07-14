import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';
import AiInsightPanel from './AiInsightPanel';
import type { InventoryStatusPoint } from './useAnalyticsData';

interface InventoryInsightsPanelProps {
  data: InventoryStatusPoint[];
  insight: string;
  lowStockItems?: Array<{ product: string; stock: number; reorderLevel: number }>;
}

const ICON_MAP: Record<string, string> = {
  out_of_stock: '❌',
  low_stock: '⚠️',
  overstocked: '📦',
  healthy: '✅',
};

const CustomTooltip = ({ active, payload }: any) => {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload as InventoryStatusPoint;
  return (
    <div className="analytics-tooltip">
      <div className="analytics-tooltip-title">{ICON_MAP[d.status] ?? ''} {d.label}</div>
      <div className="analytics-tooltip-row">
        <span>SKUs</span>
        <strong>{d.count}</strong>
      </div>
    </div>
  );
};

export default function InventoryInsightsPanel({ data, insight, lowStockItems = [] }: InventoryInsightsPanelProps) {
  const hasData = data.length > 0;
  const totalSKUs = data.reduce((s, d) => s + d.count, 0);
  const atRisk = data
    .filter((d) => d.status === 'out_of_stock' || d.status === 'low_stock')
    .reduce((s, d) => s + d.count, 0);

  return (
    <div className="analytics-chart-card">
      <div className="analytics-chart-header">
        <div>
          <div className="analytics-chart-question">Which inventory requires immediate attention?</div>
          <div className="analytics-chart-title">Inventory Health Overview</div>
        </div>
        {hasData && atRisk > 0 && (
          <div className="analytics-chart-badge analytics-chart-badge--danger">
            {atRisk} at risk
          </div>
        )}
      </div>

      <div className="analytics-chart-body" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        {!hasData ? (
          <div className="analytics-empty-state">
            <div className="analytics-empty-icon">🏭</div>
            <div className="analytics-empty-title">No inventory data in this run</div>
            <div className="analytics-empty-hint">
              Inventory insights are generated when the pipeline includes stock level data.
              Ensure your CSV includes inventory columns and re-run.
            </div>
          </div>
        ) : (
          <>
            {/* Status bar chart */}
            <ResponsiveContainer width="100%" height={160}>
              <BarChart data={data} margin={{ top: 0, right: 8, left: 0, bottom: 0 }}>
                <XAxis
                  dataKey="label"
                  tick={{ fill: 'var(--text-muted)', fontSize: 9 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: 'var(--text-muted)', fontSize: 9 }}
                  axisLine={false}
                  tickLine={false}
                  width={28}
                />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {data.map((d, i) => (
                    <Cell key={i} fill={d.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>

            {/* Status cards row */}
            <div className="inventory-status-grid">
              {data.map((d) => (
                <div key={d.status} className="inventory-status-card">
                  <div className="inventory-status-icon">{ICON_MAP[d.status] ?? '•'}</div>
                  <div className="inventory-status-count" style={{ color: d.color }}>{d.count}</div>
                  <div className="inventory-status-label">{d.label}</div>
                  {totalSKUs > 0 && (
                    <div className="inventory-status-pct">
                      {Math.round((d.count / totalSKUs) * 100)}% of SKUs
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Low-stock alert table */}
            {lowStockItems.length > 0 && (
              <div className="inventory-alert-table">
                <div className="inventory-alert-table-title">⚠️ Reorder Alert — Action Required</div>
                <div className="table-container" style={{ maxHeight: 160, overflowY: 'auto' }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Product</th>
                        <th style={{ textAlign: 'right' }}>Current Stock</th>
                        <th style={{ textAlign: 'right' }}>Reorder Level</th>
                      </tr>
                    </thead>
                    <tbody>
                      {lowStockItems.slice(0, 10).map((item, i) => (
                        <tr key={i}>
                          <td style={{ fontWeight: 600 }}>{item.product}</td>
                          <td style={{ textAlign: 'right', color: item.stock === 0 ? 'var(--danger)' : 'var(--warning)', fontWeight: 700 }}>
                            {item.stock}
                          </td>
                          <td style={{ textAlign: 'right', color: 'var(--text-muted)' }}>{item.reorderLevel}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      <AiInsightPanel insight={insight} />
    </div>
  );
}
