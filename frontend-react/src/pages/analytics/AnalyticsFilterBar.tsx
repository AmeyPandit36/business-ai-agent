import { SlidersHorizontal, X, Calendar } from 'lucide-react';
import type { AnalyticsFilters } from './useAnalyticsData';

interface AnalyticsFilterBarProps {
  filters: AnalyticsFilters;
  onChange: (f: AnalyticsFilters) => void;
  categories: string[];
  brands: string[];
  segments: string[];
  runCount: number;
}

const DATE_RANGE_OPTIONS = [
  { value: 'all', label: 'All Time' },
  { value: '90d', label: 'Last 90 Days' },
  { value: '30d', label: 'Last 30 Days' },
  { value: '7d', label: 'Last 7 Days' },
];

export default function AnalyticsFilterBar({
  filters,
  onChange,
  categories,
  brands,
  segments,
  runCount,
}: AnalyticsFilterBarProps) {
  const isDirty =
    filters.dateRange !== 'all' ||
    filters.category !== '' ||
    filters.brand !== '' ||
    filters.segment !== '';

  const set = (key: keyof AnalyticsFilters, value: string) =>
    onChange({ ...filters, [key]: value });

  const reset = () =>
    onChange({ dateRange: 'all', category: '', brand: '', segment: '' });

  return (
    <div className="analytics-filter-bar">
      <div className="analytics-filter-bar-left">
        <SlidersHorizontal size={14} style={{ color: 'var(--accent-primary)', flexShrink: 0 }} />
        <span className="analytics-filter-label">Filters</span>

        {/* Date Range */}
        <div className="analytics-filter-group">
          <Calendar size={12} style={{ color: 'var(--text-muted)' }} />
          <select
            id="filter-date-range"
            className="analytics-filter-select"
            value={filters.dateRange}
            onChange={(e) => set('dateRange', e.target.value)}
          >
            {DATE_RANGE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>

        {/* Category */}
        {categories.length > 0 && (
          <select
            id="filter-category"
            className="analytics-filter-select"
            value={filters.category}
            onChange={(e) => set('category', e.target.value)}
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        )}

        {/* Brand */}
        {brands.length > 0 && (
          <select
            id="filter-brand"
            className="analytics-filter-select"
            value={filters.brand}
            onChange={(e) => set('brand', e.target.value)}
          >
            <option value="">All Brands</option>
            {brands.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
        )}

        {/* Customer Segment */}
        {segments.length > 0 && (
          <select
            id="filter-segment"
            className="analytics-filter-select"
            value={filters.segment}
            onChange={(e) => set('segment', e.target.value)}
          >
            <option value="">All Segments</option>
            {segments.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="analytics-filter-bar-right">
        <span className="analytics-filter-count">
          {runCount} run{runCount !== 1 ? 's' : ''} in view
        </span>
        {isDirty && (
          <button className="analytics-filter-clear" onClick={reset}>
            <X size={12} />
            Clear Filters
          </button>
        )}
      </div>
    </div>
  );
}
