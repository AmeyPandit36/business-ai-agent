import { useEffect, useState, useMemo } from 'react';
import { useParams, Link } from 'react-router-dom';
import { supabase } from '../lib/supabase';
import type { RunRecord } from '../lib/RunContext';
import ReaderHeader from '../components/report-reader/ReaderHeader';
import ReaderExecutiveSummary from '../components/report-reader/ReaderExecutiveSummary';
import ReaderHealthBreakdown from '../components/report-reader/ReaderHealthBreakdown';
import ReaderKPIs from '../components/report-reader/ReaderKPIs';
import ReaderCharts from '../components/report-reader/ReaderCharts';
import ReaderRecommendations from '../components/report-reader/ReaderRecommendations';
import ReaderBusinessRisks from '../components/report-reader/ReaderBusinessRisks';
import ReaderCleaningReport from '../components/report-reader/ReaderCleaningReport';
import ReaderValidationReport from '../components/report-reader/ReaderValidationReport';
import ReaderCriticReport from '../components/report-reader/ReaderCriticReport';
import ReaderPipeline from '../components/report-reader/ReaderPipeline';
import ReaderFooter from '../components/report-reader/ReaderFooter';
import { AlertCircle } from 'lucide-react';

export default function ReportReaderPage() {
  const { id } = useParams<{ id: string }>();
  const [run, setRun] = useState<RunRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchRunDetails = async () => {
      if (!id) return;
      try {
        setLoading(true);
        setError(null);
        const { data, error: err } = await supabase
          .from('runs')
          .select('*')
          .eq('id', id)
          .single();

        if (err) throw err;
        setRun(data as RunRecord);
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Failed to retrieve report data.');
      } finally {
        setLoading(false);
      }
    };

    fetchRunDetails();
  }, [id]);

  // Format Recharts Time Series Data for charts (same as detail page)
  const monthlySalesChartData = useMemo(() => {
    if (!run?.analytics_report?.charts_data?.monthly_sales) return [];
    return Object.entries(run.analytics_report.charts_data.monthly_sales).map(([month, rev]) => ({
      name: month,
      Revenue: rev as number,
    })).sort((a, b) => a.name.localeCompare(b.name));
  }, [run]);

  if (loading) {
    return (
      <div className="animate-pulse" style={{ maxWidth: '800px', margin: '0 auto', padding: 'var(--space-6) var(--space-4)' }}>
        <div style={{ height: '32px', background: 'var(--bg-input)', width: '40%', marginBottom: '20px', borderRadius: '4px' }} />
        <div style={{ height: '18px', background: 'var(--bg-input)', width: '60%', marginBottom: '30px', borderRadius: '4px' }} />
        <div style={{ height: '140px', background: 'var(--bg-input)', marginBottom: '20px', borderRadius: '8px' }} />
        <div style={{ height: '100px', background: 'var(--bg-input)', marginBottom: '20px', borderRadius: '8px' }} />
      </div>
    );
  }

  if (error || !run) {
    return (
      <div style={{ maxWidth: '800px', margin: '0 auto', padding: 'var(--space-6)' }}>
        <div className="card" style={{ borderColor: 'rgba(248,113,113,0.3)', background: 'rgba(248,113,113,0.05)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <AlertCircle size={24} style={{ color: 'var(--danger)' }} />
            <div>
              <h3 style={{ color: 'var(--danger)' }}>Error Loading Report</h3>
              <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{error || 'Report ID not found.'}</p>
              <Link to="/reports" className="btn btn-secondary btn-sm" style={{ marginTop: '12px' }}>
                ← Back to Reports
              </Link>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const kpis = run.analytics_report?.kpis || {};
  const customerCount = kpis.customer_count || 0;
  const repeatCustomers = kpis.repeat_customers || 0;
  const repeatRate = customerCount > 0 ? ((repeatCustomers / customerCount) * 100).toFixed(1) : '0.0';

  return (
    <div style={{
      maxWidth: '800px',
      margin: '0 auto',
      background: 'var(--bg-secondary)',
      padding: 'var(--space-8) var(--space-6)',
      boxShadow: 'var(--shadow-md)',
      borderRadius: 'var(--radius-lg)',
      border: '1px solid var(--glass-border)',
      minHeight: '80vh',
    }}>
      <ReaderHeader filename={run.filename} runId={run.id} />

      {/* 1. Executive Summary */}
      {run.executive_report?.executive_summary && (
        <ReaderExecutiveSummary
          summary={run.executive_report.executive_summary}
          confidence={run.executive_report.confidence_score || 85}
        />
      )}

      {/* 2. Health score breakdown */}
      {run.executive_report?.health_score_breakdown && (
        <ReaderHealthBreakdown
          score={run.business_health_score || 0}
          factors={run.executive_report.health_score_breakdown}
        />
      )}

      {/* 3. KPIs */}
      <ReaderKPIs
        totalRevenue={kpis.total_revenue}
        totalCost={kpis.total_cost}
        profitMargin={kpis.profit_margin_pct}
        customerCount={customerCount}
        repeatRate={repeatRate}
      />

      {/* 4. Charts */}
      <ReaderCharts data={monthlySalesChartData} />

      {/* 5. Recommendations */}
      {run.executive_report?.actions_checklist && (
        <ReaderRecommendations items={run.executive_report.actions_checklist} />
      )}

      {/* 6. Critical Business Risks */}
      {run.executive_report?.anomalies && (
        <ReaderBusinessRisks anomalies={run.executive_report.anomalies} />
      )}

      {/* 7. Ingestion & Cleaning */}
      {run.cleaning_report && (
        <ReaderCleaningReport report={run.cleaning_report} />
      )}

      {/* 8. Validation */}
      {run.validation_report && (
        <ReaderValidationReport report={run.validation_report} />
      )}

      {/* 9. Critic Audit */}
      {run.critic_report && (
        <ReaderCriticReport report={run.critic_report} />
      )}

      {/* 10. Pipeline Progress */}
      <ReaderPipeline elapsedSeconds={run.elapsed_seconds || undefined} />

      {/* 11. Footer actions (Copy, PDF print/download) */}
      <ReaderFooter
        filename={run.filename}
        summaryText={run.executive_report?.executive_summary || ''}
      />
    </div>
  );
}
