import { useState, useCallback } from 'react';
import { BarChart2, GitCompare, Cpu, Zap } from 'lucide-react';
import { useRun } from '../lib/RunContext';

import { useAnalyticsData, DEFAULT_FILTERS } from './analytics/useAnalyticsData';
import type { AnalyticsFilters, ProductPoint, CategoryPoint, CustomerSegmentPoint, KpiPoint } from './analytics/useAnalyticsData';

import AnalyticsFilterBar from './analytics/AnalyticsFilterBar';
import KpiTrendStrip from './analytics/KpiTrendStrip';
import RevenueChart from './analytics/RevenueChart';
import HealthTrendChart from './analytics/HealthTrendChart';
import TopProductsChart from './analytics/TopProductsChart';
import TopCategoriesChart from './analytics/TopCategoriesChart';
import CustomerTrendsChart from './analytics/CustomerTrendsChart';
import InventoryInsightsPanel from './analytics/InventoryInsightsPanel';
import ComparisonWorkspace from './analytics/ComparisonWorkspace';
import DrillDownPanel from './analytics/DrillDownPanel';
import type { DrillDownPayload } from './analytics/DrillDownPanel';

// ─── Mode toggle ──────────────────────────────────────────────────────────────

type PageMode = 'explore' | 'compare';

// ─── Drill-down builders ──────────────────────────────────────────────────────

function buildProductDrillDown(product: ProductPoint): DrillDownPayload {
  const formatINR = (v: number) => `₹${v.toLocaleString('en-IN')}`;
  return {
    type: 'product',
    key: product.product,
    title: product.product,
    breadcrumb: ['Analytics', 'Revenue', product.product],
    columns: [
      { key: 'field', label: 'Attribute' },
      { key: 'value', label: 'Value' },
    ],
    rows: [
      { field: 'Product Name', value: product.product },
      { field: 'Category', value: product.category || '—' },
      { field: 'Brand', value: product.brand || '—' },
      { field: 'Total Revenue', value: formatINR(product.revenue) },
      { field: 'Units Sold', value: product.qty > 0 ? product.qty.toLocaleString('en-IN') : '—' },
      { field: 'Revenue Rank', value: `#${product.rank}` },
    ],
  };
}

function buildCategoryDrillDown(
  category: CategoryPoint,
  topProducts: ProductPoint[]
): DrillDownPayload {
  const formatINR = (v: number) => `₹${v.toLocaleString('en-IN')}`;
  const products = topProducts.filter(
    (p) => p.category.toLowerCase() === category.category.toLowerCase()
  );
  return {
    type: 'category',
    key: category.category,
    title: `${category.category} — Products`,
    breadcrumb: ['Analytics', 'Categories', category.category],
    columns: [
      { key: 'product', label: 'Product' },
      { key: 'revenue', label: 'Revenue', numeric: true },
      { key: 'qty', label: 'Units', numeric: true },
      { key: 'rank', label: 'Rank', numeric: true },
    ],
    rows: products.length > 0
      ? products.map((p) => ({
          product: p.product,
          revenue: formatINR(p.revenue),
          qty: p.qty > 0 ? p.qty.toLocaleString('en-IN') : '—',
          rank: `#${p.rank}`,
        }))
      : [{ product: 'No product data found for this category', revenue: '—', qty: '—', rank: '—' }],
  };
}

function buildRevenueDrillDown(
  point: KpiPoint,
  topProducts: ProductPoint[]
): DrillDownPayload {
  const formatINR = (v: number) => `₹${v.toLocaleString('en-IN')}`;
  return {
    type: 'revenue',
    key: point.date,
    title: `Revenue Detail — ${point.date}`,
    breadcrumb: ['Analytics', 'Revenue', point.date],
    columns: [
      { key: 'metric', label: 'Metric' },
      { key: 'value', label: 'Value' },
    ],
    rows: [
      { metric: 'Total Revenue', value: formatINR(point.revenue) },
      { metric: 'Gross Profit', value: formatINR(point.profit) },
      { metric: 'Total Orders', value: point.orders.toLocaleString('en-IN') },
      { metric: 'Unique Customers', value: point.customers.toLocaleString('en-IN') },
      { metric: 'Avg Order Value', value: formatINR(point.avgOrderValue) },
      { metric: 'Profit Margin', value: `${point.profitMarginPct.toFixed(1)}%` },
      { metric: 'Business Health', value: `${point.health}/100` },
      ...topProducts.slice(0, 3).map((p, i) => ({
        metric: `#${i + 1} Product`,
        value: `${p.product} (${formatINR(p.revenue)})`,
      })),
    ],
  };
}

function buildCustomerSegmentDrillDown(segment: CustomerSegmentPoint): DrillDownPayload {
  return {
    type: 'customer',
    key: segment.segment,
    title: `Customers — ${segment.segment}`,
    breadcrumb: ['Analytics', 'Customers', segment.segment],
    columns: [
      { key: 'field', label: 'Attribute' },
      { key: 'value', label: 'Value' },
    ],
    rows: [
      { field: 'Segment', value: segment.segment },
      { field: 'Customer Count', value: segment.count.toLocaleString('en-IN') },
      { field: 'Share of Customers', value: `${segment.pct}%` },
      {
        field: 'Recommended Action',
        value: segment.segment.includes('VIP')
          ? 'Provide exclusive loyalty rewards and priority service.'
          : segment.segment.includes('Repeat')
          ? 'Introduce referral incentives and seasonal campaigns.'
          : 'Run re-engagement campaigns with targeted discounts.',
      },
    ],
  };
}

// ─── Section wrapper ──────────────────────────────────────────────────────────

function ChartSection({ children }: { children: React.ReactNode }) {
  return <div className="analytics-section">{children}</div>;
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function AnalyticsPage() {
  const { runsList, loading, error, selectedRun } = useRun();

  const [filters, setFilters] = useState<AnalyticsFilters>(DEFAULT_FILTERS);
  const [mode, setMode] = useState<PageMode>('explore');
  const [drillDown, setDrillDown] = useState<DrillDownPayload | null>(null);

  const vm = useAnalyticsData(runsList, filters);

  const handleProductClick = useCallback(
    (p: ProductPoint) => setDrillDown(buildProductDrillDown(p)),
    []
  );

  const handleCategoryClick = useCallback(
    (c: CategoryPoint) => setDrillDown(buildCategoryDrillDown(c, vm.topProducts)),
    [vm.topProducts]
  );

  const handleRevenuePointClick = useCallback(
    (point: KpiPoint) => setDrillDown(buildRevenueDrillDown(point, vm.topProducts)),
    [vm.topProducts]
  );

  const handleSegmentClick = useCallback(
    (s: CustomerSegmentPoint) => setDrillDown(buildCustomerSegmentDrillDown(s)),
    []
  );

  // ── Loading / Error states ─────────────────────────────────────────────────

  if (loading && runsList.length === 0) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '60vh', gap: 'var(--space-4)' }}>
        <div className="spinner spinner-lg" />
        <p style={{ color: 'var(--text-secondary)', fontWeight: 500 }}>Loading Analytics Workspace...</p>
      </div>
    );
  }

  if (error && runsList.length === 0) {
    return (
      <div className="analytics-empty-state analytics-empty-state--card" style={{ margin: 'var(--space-8)' }}>
        <div className="analytics-empty-icon">⚠️</div>
        <div className="analytics-empty-title">Unable to connect to database</div>
        <div className="analytics-empty-hint">{error}</div>
      </div>
    );
  }

  if (vm.filteredRuns.length === 0 && !loading) {
    return (
      <div style={{ paddingBottom: 'var(--space-12)' }}>
        <div className="page-header">
          <div>
            <h2>Analytics Workspace</h2>
            <p>Exploration and deep-dive — complementing the Dashboard summary view.</p>
          </div>
        </div>
        <div className="analytics-empty-state analytics-empty-state--card">
          <div className="analytics-empty-icon">🔬</div>
          <div className="analytics-empty-title">No pipeline runs to analyse yet</div>
          <div className="analytics-empty-hint">
            Upload a daily CSV and trigger the pipeline from <strong>Data Sources</strong>. Once a run completes successfully,
            this workspace will populate with revenue trends, product rankings, customer insights, and health analytics.
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="animate-fade-in" style={{ paddingBottom: 'var(--space-12)' }}>

      {/* ── Page Header ─────────────────────────────────────────────────────── */}
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h2>Analytics Workspace</h2>
          <p>
            Deep-dive exploration across {vm.filteredRuns.length} run{vm.filteredRuns.length !== 1 ? 's' : ''}.
            {selectedRun && ` Latest: ${selectedRun.filename}`}
          </p>
        </div>
        {/* Mode toggle */}
        <div className="analytics-mode-toggle">
          <button
            id="mode-explore"
            className={`analytics-mode-btn${mode === 'explore' ? ' analytics-mode-btn--active' : ''}`}
            onClick={() => setMode('explore')}
          >
            <BarChart2 size={14} />
            Explore
          </button>
          <button
            id="mode-compare"
            className={`analytics-mode-btn${mode === 'compare' ? ' analytics-mode-btn--active' : ''}`}
            onClick={() => setMode('compare')}
          >
            <GitCompare size={14} />
            Compare
          </button>
        </div>
      </div>

      {/* ── Global Filter Bar ────────────────────────────────────────────────── */}
      <AnalyticsFilterBar
        filters={filters}
        onChange={setFilters}
        categories={vm.availableCategories}
        brands={vm.availableBrands}
        segments={vm.availableSegments}
        runCount={vm.filteredRuns.length}
      />

      {/* ── KPI Trend Strip ──────────────────────────────────────────────────── */}
      <KpiTrendStrip
        kpiSeries={vm.kpiSeries}
        latestRevenue={vm.latestRevenue}
        latestProfit={vm.latestProfit}
        latestOrders={vm.latestOrders}
        latestCustomers={vm.latestCustomers}
        latestHealth={vm.latestHealth}
        revenueDelta={vm.revenueDelta}
        profitDelta={vm.profitDelta}
        ordersDelta={vm.ordersDelta}
        customersDelta={vm.customersDelta}
        healthDelta={vm.healthDelta}
      />

      {/* ─────────────────────────────────────────────────────────────────────── */}
      {mode === 'explore' && (
        <>
          {/* ── Section 1: Revenue + Health (2-col grid) ────────────────────── */}
          <ChartSection>
            <div className="analytics-grid analytics-grid--2col">
              <RevenueChart
                data={vm.kpiSeries}
                insight={vm.aiInsights.revenue}
                onPointClick={handleRevenuePointClick}
              />
              <HealthTrendChart
                data={vm.kpiSeries}
                annotations={vm.healthAnnotations}
                insight={vm.aiInsights.health}
              />
            </div>
          </ChartSection>

          {/* ── Section 2: Top Products + Top Categories (2-col) ─────────────── */}
          <ChartSection>
            <div className="analytics-grid analytics-grid--2col">
              <TopProductsChart
                data={vm.topProducts}
                insight={vm.aiInsights.topProducts}
                onBarClick={handleProductClick}
              />
              <TopCategoriesChart
                data={vm.topCategories}
                insight={vm.aiInsights.topCategories}
                onSliceClick={handleCategoryClick}
              />
            </div>
          </ChartSection>

          {/* ── Section 3: Customer Trends + Inventory (2-col) ──────────────── */}
          <ChartSection>
            <div className="analytics-grid analytics-grid--2col">
              <CustomerTrendsChart
                kpiSeries={vm.kpiSeries}
                segments={vm.customerSegments}
                insight={vm.aiInsights.customerTrends}
                onSegmentClick={handleSegmentClick}
              />
              <InventoryInsightsPanel
                data={vm.inventoryStatus}
                insight={vm.aiInsights.inventory}
              />
            </div>
          </ChartSection>

          {/* ── Section 4: AI Business Memory (strategic cross-run) ─────────── */}
          <ChartSection>
            <div className="card analytics-memory-card">
              <div className="card-header">
                <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <Cpu size={18} style={{ color: 'var(--accent-secondary)' }} />
                  AI Business Memory
                </span>
                <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                  Analysing {vm.filteredRuns.length} run{vm.filteredRuns.length !== 1 ? 's' : ''}
                </span>
              </div>

              <div className="analytics-memory-body">
                {/* Strategic observations */}
                <div className="analytics-memory-observations">
                  {vm.strategicObservations.map((obs, i) => (
                    <div key={i} className="analytics-memory-observation">
                      <Zap size={13} style={{ color: 'var(--accent-secondary)', flexShrink: 0, marginTop: 2 }} />
                      <p>{obs}</p>
                    </div>
                  ))}
                </div>

                {/* Strategic AI insight */}
                <div className="analytics-memory-insight">
                  {vm.aiInsights.strategic.split('\n\n').map((block, i) => {
                    const match = block.match(/^([\p{Emoji}]\s*)?([^:]+):\s*([\s\S]+)$/u);
                    if (!match) return <p key={i} style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>{block}</p>;
                    return (
                      <div key={i} className="ai-insight-section">
                        <div className="ai-insight-section-title">
                          <span>{match[1]?.trim() ?? '•'}</span>
                          <strong>{match[2].trim()}</strong>
                        </div>
                        <p className="ai-insight-section-body">{match[3].trim()}</p>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </ChartSection>
        </>
      )}

      {/* ── Compare Mode ─────────────────────────────────────────────────────── */}
      {mode === 'compare' && (
        <ChartSection>
          <ComparisonWorkspace runsList={runsList} />
        </ChartSection>
      )}

      {/* ── Drill-Down Overlay ───────────────────────────────────────────────── */}
      <DrillDownPanel
        payload={drillDown}
        onClose={() => setDrillDown(null)}
      />
    </div>
  );
}
