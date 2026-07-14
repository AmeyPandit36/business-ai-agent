import type { RunRecord } from '../RunContext';

export interface AdvisorContextData {
  activeRun: {
    id: string;
    filename: string;
    date: string;
    business_health_score: number | null;
    quality_score: number | null;
  };
  kpis: {
    revenue: number;
    profit: number;
    orders: number;
    customers: number;
    avgOrderValue: number;
    profitMarginPct: number;
  };
  alerts: string[];
  recommendations: string[];
  historicalRunsText: string;
  comparisonRunText: string;
}

export class AdvisorContextBuilder {
  static build(activeRun: RunRecord, runsList: RunRecord[]): AdvisorContextData {
    const analytics = activeRun.analytics_report || {};
    const kpis = analytics.kpis || {};
    
    // KPI extraction
    const revenue = kpis.total_revenue ?? 0;
    const profit = kpis.gross_profit ?? 0;
    const orders = kpis.total_transactions ?? 0;
    const customers = kpis.customer_count ?? 0;
    const avgOrderValue = kpis.average_transaction_value ?? 0;
    const profitMarginPct = kpis.profit_margin_pct ?? 0;

    // Active run metadata
    const date = new Date(activeRun.created_at).toLocaleDateString('en-IN', {
      day: '2-digit',
      month: 'long',
      year: 'numeric',
    });

    // Extract recent alerts (validation errors + warnings + pipeline errors)
    const valReport = activeRun.validation_report || {};
    const alerts: string[] = [
      ...(activeRun.errors || []),
      ...(valReport.errors || []),
      ...(valReport.warnings || []),
    ];

    // Extract priority actions
    const execReport = activeRun.executive_report || {};
    const recommendations: string[] = execReport.priority_actions || [];

    // Find comparison run (previous successful run immediately older than activeRun)
    const activeIndex = runsList.findIndex((r) => r.id === activeRun.id);
    const comparisonRun = runsList
      .slice(activeIndex + 1)
      .find((r) => r.workflow_status === 'success');

    let comparisonRunText = 'No previous successful run available for comparison.';
    if (comparisonRun) {
      const compKpis = comparisonRun.analytics_report?.kpis || {};
      comparisonRunText = `Comparison Run: ${comparisonRun.filename} (${new Date(
        comparisonRun.created_at
      ).toLocaleDateString('en-IN')})
- Health Score: ${comparisonRun.business_health_score}/100
- Revenue: ₹${(compKpis.total_revenue ?? 0).toLocaleString('en-IN')}
- Profit: ₹${(compKpis.gross_profit ?? 0).toLocaleString('en-IN')}
- Orders: ${compKpis.total_transactions ?? 0}
- Customers: ${compKpis.customer_count ?? 0}`;
    }

    // Build history text (last 5 runs before active run, chronological order)
    const history = runsList
      .filter((r) => r.workflow_status === 'success' && r.analytics_report)
      .slice(0, 5)
      .reverse();

    const historyLines = history.map((r, index) => {
      const rKpis = r.analytics_report?.kpis || {};
      return `Run ${index + 1}: ${r.filename} (${new Date(r.created_at).toLocaleDateString('en-IN')})
- Health: ${r.business_health_score ?? '—'}/100, Quality: ${r.quality_score ?? '—'}%
- Rev: ₹${(rKpis.total_revenue ?? 0).toLocaleString('en-IN')}, Profit: ₹${(
        rKpis.gross_profit ?? 0
      ).toLocaleString('en-IN')}, Orders: ${rKpis.total_transactions ?? 0}`;
    });

    const historicalRunsText =
      historyLines.length > 0
        ? historyLines.join('\n\n')
        : 'No historical runs recorded.';

    return {
      activeRun: {
        id: activeRun.id,
        filename: activeRun.filename,
        date,
        business_health_score: activeRun.business_health_score,
        quality_score: activeRun.quality_score,
      },
      kpis: {
        revenue,
        profit,
        orders,
        customers,
        avgOrderValue,
        profitMarginPct,
      },
      alerts: alerts.slice(0, 5), // Keep top 5 to prevent overload
      recommendations: recommendations.slice(0, 5),
      historicalRunsText,
      comparisonRunText,
    };
  }
}
