import { useState, useMemo } from 'react';
import { X, Download, ChevronRight, ArrowUpDown } from 'lucide-react';

// ─── Types ───────────────────────────────────────────────────────────────────

export type DrillDownType = 'product' | 'category' | 'revenue' | 'customer' | null;

export interface DrillDownRow {
  [key: string]: string | number;
}

export interface DrillDownPayload {
  type: DrillDownType;
  key: string;
  title: string;
  rows: DrillDownRow[];
  columns: Array<{ key: string; label: string; numeric?: boolean }>;
  breadcrumb: string[];
}

interface DrillDownPanelProps {
  payload: DrillDownPayload | null;
  onClose: () => void;
}

// ─── CSV Export ───────────────────────────────────────────────────────────────

function exportToCsv(payload: DrillDownPayload) {
  const headers = payload.columns.map((c) => c.label).join(',');
  const rows = payload.rows.map((r) =>
    payload.columns.map((c) => {
      const val = r[c.key] ?? '';
      return typeof val === 'string' && val.includes(',') ? `"${val}"` : val;
    }).join(',')
  );
  const csv = [headers, ...rows].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `analytics-drilldown-${payload.key.replace(/\s+/g, '-').toLowerCase()}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// ─── Sortable Table ───────────────────────────────────────────────────────────

type SortDir = 'asc' | 'desc';

function SortableTable({
  rows,
  columns,
}: {
  rows: DrillDownRow[];
  columns: DrillDownPayload['columns'];
}) {
  const [sortKey, setSortKey] = useState<string>(columns[0]?.key ?? '');
  const [sortDir, setSortDir] = useState<SortDir>('desc');

  const handleSort = (key: string) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir('desc');
    }
  };

  const sorted = useMemo(() => {
    return [...rows].sort((a, b) => {
      const av = a[sortKey] ?? 0;
      const bv = b[sortKey] ?? 0;
      if (typeof av === 'number' && typeof bv === 'number') {
        return sortDir === 'asc' ? av - bv : bv - av;
      }
      return sortDir === 'asc'
        ? String(av).localeCompare(String(bv))
        : String(bv).localeCompare(String(av));
    });
  }, [rows, sortKey, sortDir]);

  return (
    <div className="table-container" style={{ maxHeight: 'calc(100vh - 260px)', overflowY: 'auto' }}>
      <table style={{ width: '100%', fontSize: 'var(--font-size-xs)' }}>
        <thead>
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                style={{ cursor: 'pointer', userSelect: 'none', textAlign: col.numeric ? 'right' : 'left', whiteSpace: 'nowrap' }}
                onClick={() => handleSort(col.key)}
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  {col.label}
                  <ArrowUpDown size={10} style={{ opacity: sortKey === col.key ? 1 : 0.3 }} />
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map((row, i) => (
            <tr key={i}>
              {columns.map((col) => {
                const val = row[col.key];
                return (
                  <td
                    key={col.key}
                    style={{
                      textAlign: col.numeric ? 'right' : 'left',
                      fontWeight: col.key === columns[0].key ? 600 : 400,
                      color: col.numeric ? 'var(--text-primary)' : undefined,
                    }}
                  >
                    {val != null ? String(val) : '—'}
                  </td>
                );
              })}
            </tr>
          ))}
          {sorted.length === 0 && (
            <tr>
              <td colSpan={columns.length} style={{ textAlign: 'center', color: 'var(--text-muted)', padding: 'var(--space-8)' }}>
                No rows match the current selection.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

// ─── Main Panel ───────────────────────────────────────────────────────────────

export default function DrillDownPanel({ payload, onClose }: DrillDownPanelProps) {
  if (!payload) return null;

  return (
    <div className="drilldown-overlay" role="dialog" aria-modal="true" aria-label="Drill-down detail panel">
      <div className="drilldown-panel">
        {/* Header */}
        <div className="drilldown-header">
          <div className="drilldown-breadcrumb">
            {payload.breadcrumb.map((crumb, i) => (
              <span key={i} style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                {i > 0 && <ChevronRight size={12} style={{ color: 'var(--text-muted)' }} />}
                <span
                  className={i === payload.breadcrumb.length - 1 ? 'drilldown-breadcrumb-active' : 'drilldown-breadcrumb-item'}
                >
                  {crumb}
                </span>
              </span>
            ))}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => exportToCsv(payload)}
              style={{ display: 'flex', alignItems: 'center', gap: 4 }}
            >
              <Download size={12} />
              Export CSV
            </button>
            <button
              className="drilldown-close"
              onClick={onClose}
              aria-label="Close drill-down panel"
            >
              <X size={16} />
            </button>
          </div>
        </div>

        {/* Title */}
        <div className="drilldown-title">
          <span className="drilldown-type-badge">{payload.type}</span>
          <h3>{payload.title}</h3>
        </div>

        {/* Row count */}
        <div className="drilldown-meta">
          {payload.rows.length} rows · Click a column header to sort · Click Export to save
        </div>

        {/* Table */}
        <SortableTable rows={payload.rows} columns={payload.columns} />
      </div>
    </div>
  );
}
