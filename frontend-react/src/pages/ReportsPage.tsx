import { useRun } from '../lib/RunContext';
import ExecutiveSnapshot from '../components/reports/ExecutiveSnapshot';
import ExecutiveReportHero from '../components/reports/ExecutiveReportHero';
import BusinessTimeline from '../components/reports/BusinessTimeline';
import BusinessHealthBreakdown from '../components/reports/BusinessHealthBreakdown';
import RecommendationPanel from '../components/reports/RecommendationPanel';
import BusinessRiskPanel from '../components/reports/BusinessRiskPanel';
import DataQualityPanel from '../components/reports/DataQualityPanel';
import PreviousReports from '../components/reports/PreviousReports';
import ReportComparison from '../components/reports/ReportComparison';
import BusinessMemory from '../components/reports/BusinessMemory';
import { HelpCircle, AlertCircle } from 'lucide-react';

export default function ReportsPage() {
  const { selectedRun, runsList, loading, error } = useRun();

  if (loading && runsList.length === 0) {
    return (
      <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
        <div className="page-header">
          <h2>AI Intelligence Center</h2>
          <p>Analyzing and displaying active run reports.</p>
        </div>
        <ExecutiveSnapshot run={null} loading={true} />
        <ExecutiveReportHero run={null} loading={true} />
        <BusinessTimeline run={null} loading={true} />
        <BusinessHealthBreakdown run={null} loading={true} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="animate-fade-in card" style={{ borderColor: 'rgba(248,113,113,0.3)', background: 'rgba(248,113,113,0.05)', padding: 'var(--space-6)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
          <AlertCircle size={24} style={{ color: 'var(--danger)' }} />
          <div>
            <h3 style={{ color: 'var(--danger)' }}>Failed to load intelligence reports</h3>
            <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{error}</p>
          </div>
        </div>
      </div>
    );
  }

  if (!selectedRun) {
    return (
      <div className="empty-state">
        <HelpCircle size={48} style={{ color: 'var(--text-muted)' }} />
        <h3>No intelligence reports found</h3>
        <p>Please run a daily workflow first to generate business intelligence metrics.</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)', maxWidth: '1200px', margin: '0 auto', width: '100%' }}>
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-4)', borderBottom: '1px solid var(--glass-border)', paddingBottom: 'var(--space-4)' }}>
        <div>
          <h2 style={{ fontSize: 'var(--font-size-2xl)', fontWeight: 800 }}>AI Intelligence Center</h2>
          <p style={{ color: 'var(--text-muted)' }}>Chronological insights, prioritised actions, and quality audits prepared by your AI Business Analyst.</p>
        </div>
        <span style={{ fontSize: 'var(--font-size-xs)', fontWeight: 600, background: 'var(--info-bg)', color: 'var(--info)', padding: '4px 10px', borderRadius: '12px' }}>
          Selected Run: {selectedRun.filename}
        </span>
      </div>

      {/* 1. Executive Snapshot */}
      <ExecutiveSnapshot run={selectedRun} />

      {/* 2. Today's Executive Report (Hero) */}
      <ExecutiveReportHero run={selectedRun} />

      {/* 3. Business Timeline */}
      <BusinessTimeline run={selectedRun} />

      {/* 4. Business Health Breakdown */}
      <BusinessHealthBreakdown run={selectedRun} />

      {/* 5. AI Recommendations */}
      <RecommendationPanel run={selectedRun} />

      {/* 6. Business Risks */}
      <BusinessRiskPanel run={selectedRun} />

      {/* 7. Data Quality */}
      <DataQualityPanel run={selectedRun} />

      {/* 8. AI Business Memory (Surfaced above previous reports list for contrast) */}
      <BusinessMemory runsList={runsList} />

      {/* 9. Previous Reports */}
      <PreviousReports runsList={runsList} activeId={selectedRun.id} />

      {/* 10. Report Comparison */}
      <ReportComparison runsList={runsList} />
    </div>
  );
}
