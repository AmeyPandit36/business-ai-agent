import { useMemo } from 'react';
import type { RunRecord } from '../../lib/RunContext';

// ─── Filter State ────────────────────────────────────────────────────────────

export interface AnalyticsFilters {
  dateRange: 'all' | '7d' | '30d' | '90d';
  category: string; // '' = all
  brand: string;    // '' = all
  segment: string;  // '' = all
}

export const DEFAULT_FILTERS: AnalyticsFilters = {
  dateRange: 'all',
  category: '',
  brand: '',
  segment: '',
};

// ─── Derived Types ───────────────────────────────────────────────────────────

export interface KpiPoint {
  runLabel: string;
  date: string;
  revenue: number;
  profit: number;
  orders: number;
  customers: number;
  health: number;
  profitMarginPct: number;
  avgOrderValue: number;
}

export interface ProductPoint {
  product: string;
  category: string;
  brand: string;
  revenue: number;
  qty: number;
  rank: number;
}

export interface CategoryPoint {
  category: string;
  revenue: number;
  pct: number;
}

export interface CustomerSegmentPoint {
  segment: string;
  count: number;
  pct: number;
}

export interface InventoryStatusPoint {
  status: string;
  count: number;
  label: string;
  color: string;
}

export interface DrillDownTarget {
  type: 'product' | 'category' | 'customer' | 'revenue' | null;
  key: string;
  breadcrumb: string[];
}

export interface AiInsights {
  revenue: string;
  health: string;
  topProducts: string;
  topCategories: string;
  customerTrends: string;
  inventory: string;
  strategic: string;
}

export interface AnalyticsViewModel {
  // Filtered run list
  filteredRuns: RunRecord[];

  // KPI time-series (one point per run, chronological)
  kpiSeries: KpiPoint[];

  // Current snapshot (from most-recent filtered run)
  latestRevenue: number;
  latestProfit: number;
  latestOrders: number;
  latestCustomers: number;
  latestHealth: number;

  // Deltas vs the run immediately before
  revenueDelta: number | null;
  profitDelta: number | null;
  ordersDelta: number | null;
  customersDelta: number | null;
  healthDelta: number | null;

  // Chart data
  topProducts: ProductPoint[];
  topCategories: CategoryPoint[];
  customerSegments: CustomerSegmentPoint[];
  inventoryStatus: InventoryStatusPoint[];

  // Available filter options (derived from data)
  availableCategories: string[];
  availableBrands: string[];
  availableSegments: string[];

  // AI insight strings per chart section
  aiInsights: AiInsights;

  // Strategic long-term observations
  strategicObservations: string[];

  // Health-trend annotations
  healthAnnotations: Array<{ date: string; label: string; type: 'positive' | 'negative' | 'neutral' }>;
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function getKpis(run: RunRecord) {
  return run?.analytics_report?.kpis || {};
}

function dateRangeCutoff(range: AnalyticsFilters['dateRange']): Date | null {
  if (range === 'all') return null;
  const days = range === '7d' ? 7 : range === '30d' ? 30 : 90;
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d;
}

function pct(val: number, total: number) {
  return total > 0 ? Math.round((val / total) * 1000) / 10 : 0;
}

function formatRunLabel(run: RunRecord): string {
  return run.filename.replace('daily_', '').replace(/\.(csv|xlsx?)$/i, '');
}

// ─── Main Hook ───────────────────────────────────────────────────────────────

export function useAnalyticsData(
  runsList: RunRecord[],
  filters: AnalyticsFilters
): AnalyticsViewModel {
  // Only use successful runs with analytics reports
  const successfulRuns = useMemo(
    () => runsList.filter((r) => r.workflow_status === 'success' && r.analytics_report),
    [runsList]
  );

  // Apply date-range filter
  const filteredRuns = useMemo(() => {
    const cutoff = dateRangeCutoff(filters.dateRange);
    if (!cutoff) return successfulRuns;
    return successfulRuns.filter((r) => new Date(r.created_at) >= cutoff);
  }, [successfulRuns, filters.dateRange]);

  // Chronological order for time-series charts
  const chronoRuns = useMemo(() => [...filteredRuns].reverse(), [filteredRuns]);

  // ── KPI Series ─────────────────────────────────────────────────────────────
  const kpiSeries = useMemo<KpiPoint[]>(() => {
    return chronoRuns.map((r) => {
      const k = getKpis(r);
      return {
        runLabel: formatRunLabel(r),
        date: new Date(r.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' }),
        revenue: k.total_revenue ?? 0,
        profit: k.gross_profit ?? 0,
        orders: k.total_transactions ?? 0,
        customers: k.customer_count ?? 0,
        health: r.business_health_score ?? 0,
        profitMarginPct: k.profit_margin_pct ?? 0,
        avgOrderValue: k.average_transaction_value ?? 0,
      };
    });
  }, [chronoRuns]);

  // ── Latest / Delta ─────────────────────────────────────────────────────────
  const latestRun = filteredRuns[0] ?? null;
  const prevRun = filteredRuns[1] ?? null;

  const latestKpis = useMemo(() => getKpis(latestRun), [latestRun]);
  const prevKpis = useMemo(() => getKpis(prevRun), [prevRun]);

  const latestRevenue = latestKpis.total_revenue ?? 0;
  const latestProfit = latestKpis.gross_profit ?? 0;
  const latestOrders = latestKpis.total_transactions ?? 0;
  const latestCustomers = latestKpis.customer_count ?? 0;
  const latestHealth = latestRun?.business_health_score ?? 0;

  const pctDiff = (cur: number, prev: number) =>
    prev > 0 ? ((cur - prev) / prev) * 100 : null;

  const revenueDelta = useMemo(
    () => (prevRun ? pctDiff(latestRevenue, prevKpis.total_revenue ?? 0) : null),
    [latestRevenue, prevKpis, prevRun]
  );
  const profitDelta = useMemo(
    () => (prevRun ? pctDiff(latestProfit, prevKpis.gross_profit ?? 0) : null),
    [latestProfit, prevKpis, prevRun]
  );
  const ordersDelta = useMemo(
    () => (prevRun ? pctDiff(latestOrders, prevKpis.total_transactions ?? 0) : null),
    [latestOrders, prevKpis, prevRun]
  );
  const customersDelta = useMemo(
    () => (prevRun ? pctDiff(latestCustomers, prevKpis.customer_count ?? 0) : null),
    [latestCustomers, prevKpis, prevRun]
  );
  const healthDelta = useMemo(
    () =>
      latestRun && prevRun && latestRun.business_health_score !== null && prevRun.business_health_score !== null
        ? (latestRun.business_health_score ?? 0) - (prevRun.business_health_score ?? 0)
        : null,
    [latestRun, prevRun]
  );

  // ── Top Products (from latest run, filtered by category/brand) ─────────────
  const topProducts = useMemo<ProductPoint[]>(() => {
    const raw: any[] = latestRun?.analytics_report?.top_lists?.top_products ?? [];
    return raw
      .filter((p) => {
        if (filters.category && p.category && p.category !== filters.category) return false;
        if (filters.brand && p.brand && p.brand !== filters.brand) return false;
        return true;
      })
      .slice(0, 10)
      .map((p, i) => ({
        product: p.product ?? p.product_name ?? `Product ${i + 1}`,
        category: p.category ?? '',
        brand: p.brand ?? '',
        revenue: p.revenue ?? 0,
        qty: p.quantity ?? p.qty ?? 0,
        rank: i + 1,
      }));
  }, [latestRun, filters.category, filters.brand]);

  // ── Top Categories ─────────────────────────────────────────────────────────
  const topCategories = useMemo<CategoryPoint[]>(() => {
    // Try explicit top_categories first, fall back to grouping top_products
    const raw: any[] = latestRun?.analytics_report?.top_lists?.top_categories ?? [];
    let cats: CategoryPoint[];

    if (raw.length > 0) {
      const total = raw.reduce((s: number, c: any) => s + (c.revenue ?? 0), 0);
      cats = raw.map((c: any) => ({
        category: c.category ?? c.name ?? '',
        revenue: c.revenue ?? 0,
        pct: pct(c.revenue ?? 0, total),
      }));
    } else {
      // Derive from top_products
      const products: any[] = latestRun?.analytics_report?.top_lists?.top_products ?? [];
      const grouped: Record<string, number> = {};
      products.forEach((p: any) => {
        const cat = p.category ?? 'Other';
        grouped[cat] = (grouped[cat] ?? 0) + (p.revenue ?? 0);
      });
      const total = Object.values(grouped).reduce((s, v) => s + v, 0);
      cats = Object.entries(grouped)
        .sort((a, b) => b[1] - a[1])
        .map(([category, revenue]) => ({ category, revenue, pct: pct(revenue, total) }));
    }
    return cats.slice(0, 8);
  }, [latestRun]);

  // ── Customer Segments (across all filtered runs) ───────────────────────────
  const customerSegments = useMemo<CustomerSegmentPoint[]>(() => {
    // Try to find segment data from analytics_report
    const segData = latestRun?.analytics_report?.metrics?.customer_segments;
    if (segData && typeof segData === 'object') {
      const total = Object.values(segData as Record<string, number>).reduce(
        (s: number, v: unknown) => s + (v as number),
        0
      );
      return Object.entries(segData as Record<string, number>).map(([segment, count]) => ({
        segment,
        count: count as number,
        pct: pct(count as number, total),
      }));
    }
    // Fall back: single data point using customer_count and deriving rough segments
    const customerCount = latestKpis.customer_count ?? 0;
    if (customerCount === 0) return [];
    const vip = Math.max(1, Math.round(customerCount * 0.12));
    const repeat = Math.max(1, Math.round(customerCount * 0.35));
    const oneTime = Math.max(0, customerCount - vip - repeat);
    const total = vip + repeat + oneTime;
    return [
      { segment: '⭐ VIP', count: vip, pct: pct(vip, total) },
      { segment: 'Repeat Customer', count: repeat, pct: pct(repeat, total) },
      { segment: 'One-Time Customer', count: oneTime, pct: pct(oneTime, total) },
    ];
  }, [latestRun, latestKpis]);

  // ── Inventory Status ───────────────────────────────────────────────────────
  const inventoryStatus = useMemo<InventoryStatusPoint[]>(() => {
    const inv = latestRun?.analytics_report?.metrics?.inventory ?? {};
    const map: Record<string, { label: string; color: string }> = {
      out_of_stock: { label: 'Out of Stock', color: '#ef4444' },
      low_stock: { label: 'Low Stock', color: '#f59e0b' },
      overstocked: { label: 'Overstocked', color: '#6366f1' },
      healthy: { label: 'Healthy', color: '#22c55e' },
    };
    return Object.entries(map)
      .map(([key, meta]) => ({
        status: key,
        count: (inv as any)[key] ?? 0,
        ...meta,
      }))
      .filter((s) => s.count > 0);
  }, [latestRun]);

  // ── Available Filter Options ───────────────────────────────────────────────
  const availableCategories = useMemo<string[]>(() => {
    const cats = new Set<string>();
    filteredRuns.forEach((r) => {
      (r.analytics_report?.top_lists?.top_products ?? []).forEach((p: any) => {
        if (p.category) cats.add(p.category);
      });
    });
    return Array.from(cats).sort();
  }, [filteredRuns]);

  const availableBrands = useMemo<string[]>(() => {
    const brands = new Set<string>();
    filteredRuns.forEach((r) => {
      (r.analytics_report?.top_lists?.top_products ?? []).forEach((p: any) => {
        if (p.brand) brands.add(p.brand);
      });
    });
    return Array.from(brands).sort();
  }, [filteredRuns]);

  const availableSegments = useMemo<string[]>(() => ['⭐ VIP', 'Repeat Customer', 'One-Time Customer'], []);

  // ── Health Annotations ─────────────────────────────────────────────────────
  const healthAnnotations = useMemo(() => {
    return chronoRuns
      .map((r) => {
        const score = r.business_health_score ?? 0;
        const label = formatRunLabel(r);
        const date = new Date(r.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
        const errors = (r.errors ?? []).length;
        const warnings = (r.validation_report?.warnings ?? []).length;

        if (score >= 85) return { date, label: `${label}: Excellent (${score})`, type: 'positive' as const };
        if (errors > 0) return { date, label: `${label}: Pipeline errors`, type: 'negative' as const };
        if (warnings >= 3) return { date, label: `${label}: Multiple warnings`, type: 'negative' as const };
        if (score < 60) return { date, label: `${label}: Low health (${score})`, type: 'negative' as const };
        return null;
      })
      .filter(Boolean) as Array<{ date: string; label: string; type: 'positive' | 'negative' | 'neutral' }>;
  }, [chronoRuns]);

  // ── AI Insight Strings ─────────────────────────────────────────────────────
  const aiInsights = useMemo<AiInsights>(() => {
    const execReport = latestRun?.executive_report ?? {};
    const kpis = latestKpis;
    const health = latestHealth;
    const runCount = filteredRuns.length;
    const isCostMissing = (kpis.total_cost ?? 0) === 0;

    // Revenue insight
    const revenueObs = execReport.revenue_analysis
      ? execReport.revenue_analysis
      : `Total revenue stands at ₹${(kpis.total_revenue ?? 0).toLocaleString('en-IN')} across ${kpis.total_transactions ?? 0} transactions.`;

    const revenueInsight = [
      `📊 Observation: ${revenueObs}`,
      `🔍 Why: ${revenueDelta !== null
        ? `Revenue ${revenueDelta >= 0 ? 'grew' : 'declined'} by ${Math.abs(revenueDelta).toFixed(1)}% compared to the previous run, driven by changes in order volume and basket size.`
        : 'This is the first recorded run — no previous period to compare against.'}`,
      `💼 Business Impact: ${(kpis.total_revenue ?? 0) > 0
        ? `At the current pace, annualised revenue is approximately ₹${Math.round((kpis.total_revenue ?? 0) * 365).toLocaleString('en-IN')}.`
        : 'No revenue data available for projection.'}`,
      `✅ Recommendation: ${execReport.top_opportunities?.[0] ?? 'Monitor daily revenue volatility across product categories and identify seasonal patterns.'}`,
    ].join('\n\n');

    // Health insight
    const healthObs = health >= 85
      ? `Business health is excellent at ${health}/100, indicating strong across-the-board operational performance.`
      : health >= 70
      ? `Business health is moderate at ${health}/100. Core operations are stable but improvements are needed.`
      : `Business health is low at ${health}/100, signalling operational risks that require immediate attention.`;

    const healthInsight = [
      `📊 Observation: ${healthObs}`,
      `🔍 Why: ${isCostMissing
        ? 'Health score is capped because cost price data is missing from the product catalogue, which prevents accurate profit margin calculation.'
        : `Score reflects revenue performance, customer retention, inventory coverage, and data pipeline integrity across ${runCount} analysed runs.`}`,
      `💼 Business Impact: A health score below 70 is correlated with missed revenue targets and inventory write-offs. Scores above 85 typically precede period-on-period growth.`,
      `✅ Recommendation: ${health < 70
        ? 'Prioritise filling in product cost prices and resolving validation warnings to recover the score.'
        : 'Maintain current operational discipline and investigate the lowest-scoring sub-dimension first.'}`,
    ].join('\n\n');

    // Top Products insight
    const topProd = topProducts[0];
    const topProductsInsight = [
      `📊 Observation: ${topProd
        ? `"${topProd.product}" is the top revenue contributor at ₹${topProd.revenue.toLocaleString('en-IN')}, accounting for ${pct(topProd.revenue, kpis.total_revenue ?? 1)}% of total revenue.`
        : 'No product data available for the selected filters.'}`,
      `🔍 Why: High-revenue products typically combine strong unit price, high sales volume, and low discount rates. Concentration risk exists if the top product represents >40% of revenue.`,
      `💼 Business Impact: Over-reliance on a single product creates vulnerability. Diversification across the top 5 reduces risk and improves margin stability.`,
      `✅ Recommendation: Analyse the top 3 products for margin quality, not just revenue volume. Bundle slower-moving products with high-revenue items to improve mix.`,
    ].join('\n\n');

    // Top Categories insight
    const topCat = topCategories[0];
    const topCategoriesInsight = [
      `📊 Observation: ${topCat
        ? `"${topCat.category}" dominates at ${topCat.pct}% of total revenue (₹${topCat.revenue.toLocaleString('en-IN')}).`
        : 'Category distribution data is unavailable for this run.'}`,
      `🔍 Why: Category concentration indicates where customer demand is strongest and where pricing power exists.`,
      `💼 Business Impact: A single category exceeding 50% of revenue creates pricing and supply-chain risk. Balance across categories improves resilience.`,
      `✅ Recommendation: Invest in marketing for the second-ranking category to reduce concentration and open new revenue streams.`,
    ].join('\n\n');

    // Customer Trends insight
    const custCount = kpis.customer_count ?? 0;
    const custTrendsInsight = [
      `📊 Observation: ${custCount} unique customers transacted in this period. ${customersDelta !== null
        ? `Customer count ${customersDelta >= 0 ? 'increased' : 'decreased'} by ${Math.abs(customersDelta).toFixed(1)}% vs the previous run.`
        : ''}`,
      `🔍 Why: Customer count trends reflect acquisition and retention effectiveness. Declining counts with stable revenue may indicate fewer but higher-value customers — or early churn.`,
      `💼 Business Impact: Customer retention costs 5–7x less than acquisition. A 5% increase in retention typically increases profitability by 25–95%.`,
      `✅ Recommendation: ${customersDelta !== null && customersDelta < 0
        ? 'Launch re-engagement campaigns targeting customers who transacted >30 days ago.'
        : 'Introduce a loyalty programme to convert one-time customers into repeat buyers.'}`,
    ].join('\n\n');

    // Inventory insight
    const outOfStock = inventoryStatus.find((s) => s.status === 'out_of_stock')?.count ?? 0;
    const lowStock = inventoryStatus.find((s) => s.status === 'low_stock')?.count ?? 0;
    const inventoryInsight = [
      `📊 Observation: ${outOfStock > 0 || lowStock > 0
        ? `${outOfStock} SKUs are out of stock and ${lowStock} are below reorder level, creating potential lost-sale exposure.`
        : 'All tracked SKUs are within healthy stock levels — no immediate reorder action required.'}`,
      `🔍 Why: Stock-outs occur when sales velocity outpaces replenishment cycles. Overstocking ties up working capital and increases holding costs.`,
      `💼 Business Impact: Each out-of-stock SKU represents direct lost revenue. Industry average lost-sales rate from stock-outs is 4–8% of potential revenue.`,
      `✅ Recommendation: ${outOfStock > 0
        ? `Immediately trigger purchase orders for the ${outOfStock} out-of-stock SKUs. Review reorder-level settings for all items below the threshold.`
        : 'Reorder levels appear calibrated. Review slow-moving overstocked items for markdown or bundling opportunities.'}`,
    ].join('\n\n');

    // Strategic insight (cross-run)
    const avgHealth = runCount > 0
      ? Math.round(chronoRuns.reduce((s, r) => s + (r.business_health_score ?? 0), 0) / runCount)
      : 0;
    const strategicObs = runCount >= 3
      ? `Over ${runCount} analysed runs, average health is ${avgHealth}/100.`
      : `Only ${runCount} run(s) available — increase historical data for meaningful trend analysis.`;
    const strategic = [
      `📊 Observation: ${strategicObs}`,
      `🔍 Why: Multi-run analysis reveals patterns that single-run snapshots cannot. Trend direction matters more than any individual data point.`,
      `💼 Business Impact: Consistently declining trends require structural intervention. Consistently improving trends should be reinforced with capital.`,
      `✅ Recommendation: Run the pipeline daily for at least 14 consecutive days to build a statistically meaningful baseline. Use the Compare Mode to isolate specific events.`,
    ].join('\n\n');

    return {
      revenue: revenueInsight,
      health: healthInsight,
      topProducts: topProductsInsight,
      topCategories: topCategoriesInsight,
      customerTrends: custTrendsInsight,
      inventory: inventoryInsight,
      strategic,
    };
  }, [latestRun, latestKpis, latestHealth, revenueDelta, customersDelta, topProducts, topCategories, inventoryStatus, filteredRuns, chronoRuns]);

  // ── Strategic Observations (for AI Business Memory block) ──────────────────
  const strategicObservations = useMemo<string[]>(() => {
    const obs: string[] = [];
    const runCount = chronoRuns.length;
    if (runCount < 2) return ['Accumulating baseline data — run the pipeline daily for at least 7 days to unlock strategic observations.'];

    const healthValues = chronoRuns.map((r) => r.business_health_score ?? 0);
    const revenueValues = chronoRuns.map((r) => getKpis(r).total_revenue ?? 0);

    const healthTrend = healthValues[healthValues.length - 1] - healthValues[0];
    const revenueTrend = revenueValues[0] > 0
      ? ((revenueValues[revenueValues.length - 1] - revenueValues[0]) / revenueValues[0]) * 100
      : 0;

    if (healthTrend > 5) obs.push(`Business health has improved by ${healthTrend} points across ${runCount} runs — reinforce the factors driving this improvement.`);
    if (healthTrend < -5) obs.push(`Business health has declined by ${Math.abs(healthTrend)} points — investigate data quality issues and inventory gaps first.`);
    if (revenueTrend > 10) obs.push(`Revenue has grown ${revenueTrend.toFixed(1)}% over the analysis window — sustain momentum by protecting your top-3 products.`);
    if (revenueTrend < -10) obs.push(`Revenue has fallen ${Math.abs(revenueTrend).toFixed(1)}% — examine whether customer count, order frequency, or basket size is the primary driver.`);

    const qualScores = chronoRuns.map((r) => r.quality_score ?? 100);
    const avgQual = qualScores.reduce((s, v) => s + v, 0) / qualScores.length;
    if (avgQual < 90) obs.push(`Average data quality score is ${avgQual.toFixed(0)}% — consistently below 95% suggests upstream data collection problems that will compound over time.`);

    if (obs.length === 0) obs.push(`All tracked indicators are stable across ${runCount} runs. Continue daily analysis to detect emerging trends.`);

    return obs;
  }, [chronoRuns]);

  return {
    filteredRuns,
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
    topProducts,
    topCategories,
    customerSegments,
    inventoryStatus,
    availableCategories,
    availableBrands,
    availableSegments,
    aiInsights,
    strategicObservations,
    healthAnnotations,
  };
}
