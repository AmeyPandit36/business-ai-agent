import { Shield, AlertTriangle, Play, CheckCircle } from 'lucide-react';
import type { AdvisorContextData } from '../../lib/advisor/AdvisorContextBuilder';

interface BusinessContextPanelProps {
  context: AdvisorContextData;
}

export default function BusinessContextPanel({ context }: BusinessContextPanelProps) {
  const health = context.activeRun.business_health_score ?? 0;
  const quality = context.activeRun.quality_score ?? 0;

  const healthColor =
    health >= 85 ? 'var(--success)' : health >= 70 ? 'var(--warning)' : 'var(--danger)';

  return (
    <aside className="advisor-right-sidebar">
      <div className="advisor-sidebar-title">Active AI Context</div>
      <p className="advisor-sidebar-subtitle">
        The advisor reasons over these metrics & alerts:
      </p>

      {/* active run card */}
      <div className="context-card">
        <div className="context-card-filename" title={context.activeRun.filename}>
          {context.activeRun.filename}
        </div>
        <div className="context-card-date">{context.activeRun.date}</div>

        {/* Health visual */}
        <div className="context-meter-group">
          <div className="context-meter-row">
            <span className="context-meter-label">Business Health</span>
            <strong style={{ color: healthColor }}>{health}/100</strong>
          </div>
          <div className="context-meter-track">
            <div
              className="context-meter-fill"
              style={{ width: `${health}%`, background: healthColor }}
            />
          </div>
        </div>

        {/* Quality visual */}
        <div className="context-meter-group">
          <div className="context-meter-row">
            <span className="context-meter-label">Quality Score</span>
            <strong>{quality}%</strong>
          </div>
          <div className="context-meter-track">
            <div
              className="context-meter-fill"
              style={{ width: `${quality}%`, background: 'var(--accent-primary)' }}
            />
          </div>
        </div>
      </div>

      {/* Relevant KPIs */}
      <div className="context-section">
        <div className="context-section-title">Key Performance Indicators</div>
        <div className="context-kpi-grid">
          <div className="context-kpi-item">
            <span>Revenue</span>
            <strong>₹{(context.kpis.revenue / 1000).toFixed(1)}k</strong>
          </div>
          <div className="context-kpi-item">
            <span>Profit Margin</span>
            <strong>{context.kpis.profitMarginPct.toFixed(0)}%</strong>
          </div>
          <div className="context-kpi-item">
            <span>Orders</span>
            <strong>{context.kpis.orders}</strong>
          </div>
          <div className="context-kpi-item">
            <span>Customers</span>
            <strong>{context.kpis.customers}</strong>
          </div>
        </div>
      </div>

      {/* Priority Recommendations */}
      {context.recommendations.length > 0 && (
        <div className="context-section">
          <div className="context-section-title">Priority Actions</div>
          <ul className="context-list">
            {context.recommendations.map((rec, i) => (
              <li key={i}>
                <Play size={10} style={{ color: 'var(--accent-primary)', flexShrink: 0, marginTop: 3 }} />
                <span>{rec}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Validation Warnings / Alerts */}
      <div className="context-section">
        <div className="context-section-title">Validation Warnings</div>
        {context.alerts.length > 0 ? (
          <ul className="context-list">
            {context.alerts.map((alert, i) => (
              <li key={i} className="context-list-item--warning">
                <AlertTriangle size={11} style={{ color: 'var(--warning)', flexShrink: 0, marginTop: 2 }} />
                <span>{alert}</span>
              </li>
            ))}
          </ul>
        ) : (
          <div className="context-empty-alerts">
            <CheckCircle size={12} style={{ color: 'var(--success)' }} />
            <span>Data quality is clean</span>
          </div>
        )}
      </div>

      {/* AI Context Scope summary */}
      <div className="context-scope-notice">
        <Shield size={12} />
        <span>Context includes historical observations from last 5 successful runs.</span>
      </div>
    </aside>
  );
}
