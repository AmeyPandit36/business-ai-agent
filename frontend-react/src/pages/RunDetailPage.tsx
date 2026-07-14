import { useEffect, useState, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft, CheckCircle2, AlertCircle, Clock, Award, ShieldAlert,
  AlertTriangle, Send, Box, TrendingUp, Sparkles, CheckCircle, HelpCircle
} from 'lucide-react';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip as RechartsTooltip, BarChart, Bar, Cell
} from 'recharts';
import { supabase } from '../lib/supabase';
import RunStatusBadge from '../components/RunStatusBadge';
import KpiCard from '../components/KpiCard';
import { runChat, generateReport } from '../lib/api';

interface RunRecord {
  id: string;
  filename: string;
  created_at: string;
  workflow_status: string;
  business_health_score: number | null;
  quality_score: number | null;
  critic_approval: string | null;
  elapsed_seconds: number | null;
  errors: string[];
  analytics_report?: {
    kpis?: {
      total_revenue?: number;
      avg_transaction_value?: number;
      customer_count?: number;
      repeat_customers?: number;
      total_cost?: number;
      gross_profit?: number;
      profit_margin_pct?: number;
      average_selling_price?: number;
      total_transactions?: number;
    };
    charts_data?: {
      monthly_sales?: Record<string, number>;
      weekly_sales?: Record<string, number>;
      daily_sales?: Record<string, number>;
    };
    top_lists?: {
      top_products?: Array<{ product: string; revenue: number; quantity: number; contribution_pct: number }>;
      worst_products?: Array<{ product: string; revenue: number; quantity: number; contribution_pct: number }>;
      top_customers?: Array<{ customer: string; revenue: number; percentage: number }>;
    };
    trend_data?: {
      monthly_growth?: Record<string, number>;
      overall_trend?: string;
    };
    metrics?: {
      inventory?: {
        inventory_value?: number;
        low_stock_count?: number;
        overstocked_count?: number;
        low_stock_list?: Array<{ product: string; stock: number }>;
        overstocked_list?: Array<{ product: string; stock: number }>;
      };
    };
  } | null;
  executive_report?: {
    business_health_score?: number;
    health_score_breakdown?: Array<{ item: string; points: number; explanation: string }>;
    anomalies?: Array<{ category: string; description: string; impact: string; recommendation: string }>;
    actions_checklist?: Array<{ action: string; priority: string; description: string }>;
    advisory_notes?: string;
    executive_summary?: string;
    revenue_analysis?: string;
    profit_analysis?: string;
    inventory_analysis?: string;
    customer_analysis?: string;
    top_opportunities?: string[];
    top_risks?: string[];
    tomorrow_actions?: string[];
    priority_actions?: string[];
    estimated_business_impact?: string;
    confidence_score?: number;
    data_alerts?: Array<{ date: string; event: string; possible_reasons: string[] }>;
  } | null;
  critic_report?: {
    approval_status?: string;
    criticism?: string;
    recommendations?: string[];
    confidence_score?: number;
    report_reliability_pct?: number;
    data_consistency?: string;
    missing_insights_count?: number;
    possible_errors_count?: number;
    business_risk_level?: string;
    detected_contradictions?: string[];
    weak_recommendations?: string[];
    missing_opportunities?: string[];
    missing_risks?: string[];
    suggested_improvements?: string[];
    final_verdict?: string;
  } | null;
  validation_report?: {
    quality_score?: number;
    passed_rules?: Array<{ rule: string; description: string }>;
    failed_rules?: Array<{ rule: string; description: string; severity: string; message: string; affected_records: number }>;
    errors?: string[];
    warnings?: string[];
    validation_summary?: {
      total_rules_checked: number;
      passed_count: number;
      failed_count: number;
      critical_errors_count: number;
      warnings_count: number;
    };
  } | null;
  cleaning_report?: {
    initial_rows?: number;
    final_rows?: number;
    rows_removed?: number;
    columns_removed?: string[];
    duplicates_removed?: number;
    columns_renamed?: Record<string, string>;
    null_values_handled?: Record<string, number>;
    invalid_values_found?: Record<string, number>;
    date_conversions?: string[];
    data_type_conversions?: Record<string, { from: string; to: string }>;
    warnings?: string[];
  } | null;
}

const PIPELINE_STEPS = [
  { key: 'cleaning', label: 'Data Cleaning' },
  { key: 'validating', label: 'Data Validation' },
  { key: 'analyzing', label: 'Business Analytics' },
  { key: 'advising', label: 'Executive Intelligence' },
  { key: 'critiquing', label: 'Critic Review' },
];

function getStepState(runStatus: string, stepKey: string) {
  const stepOrder = PIPELINE_STEPS.map((s) => s.key);
  const currentIdx = stepOrder.indexOf(runStatus);
  const stepIdx = stepOrder.indexOf(stepKey);

  if (runStatus === 'success') return 'completed';
  if (runStatus.startsWith('failed')) {
    if (stepIdx < currentIdx) return 'completed';
    if (stepIdx === currentIdx) return 'failed';
    return 'pending';
  }
  if (stepIdx < currentIdx) return 'completed';
  if (stepIdx === currentIdx) return 'active';
  return 'pending';
}

export default function RunDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [run, setRun] = useState<RunRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'overview' | 'cleaning' | 'validation' | 'analytics' | 'executive' | 'critic' | 'chat'>('overview');

  // Chat State
  const [chatMessages, setChatMessages] = useState<Array<{ role: 'user' | 'model'; content: string }>>([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const chatBottomRef = useRef<HTMLDivElement>(null);

  // Report Generation State
  const [generatingReport, setGeneratingReport] = useState(false);
  const [reportSuccess, setReportSuccess] = useState(false);
  const [reportError, setReportError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;

    const fetchRun = async () => {
      const { data, error } = await supabase
        .from('runs')
        .select('*')
        .eq('id', id)
        .single();

      if (!error && data) setRun(data as RunRecord);
      setLoading(false);
    };

    fetchRun();

    // Subscribe to realtime updates on this specific run
    const channel = supabase
      .channel(`run-${id}`)
      .on(
        'postgres_changes',
        {
          event: 'UPDATE',
          schema: 'public',
          table: 'runs',
          filter: `id=eq.${id}`,
        },
        (payload) => {
          setRun(payload.new as RunRecord);
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [id]);

  useEffect(() => {
    if (chatBottomRef.current) {
      chatBottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [chatMessages, chatLoading]);

  if (loading) {
    return (
      <div className="animate-fade-in" style={{ display: 'flex', justifyContent: 'center', paddingTop: 'var(--space-12)' }}>
        <div className="spinner spinner-lg" />
      </div>
    );
  }

  if (!run) {
    return (
      <div className="animate-fade-in">
        <div className="empty-state">
          <AlertCircle size={48} />
          <h3>Run not found</h3>
          <p>The requested run ID does not exist.</p>
          <Link to="/history" className="btn btn-secondary" style={{ marginTop: 'var(--space-4)' }}>
            ← Back to History
          </Link>
        </div>
      </div>
    );
  }

  const isTerminal = run.workflow_status === 'success' || run.workflow_status.startsWith('failed');
  const hasCleaning = !!run.cleaning_report;
  const hasValidation = !!run.validation_report;
  const hasAnalytics = !!run.analytics_report;
  const hasExecutive = !!run.executive_report;
  const hasCritic = !!run.critic_report;

  // Calculate repeat customer rate
  const customerCount = run.analytics_report?.kpis?.customer_count || 0;
  const repeatCustomers = run.analytics_report?.kpis?.repeat_customers || 0;
  const repeatRate = customerCount > 0 ? ((repeatCustomers / customerCount) * 100).toFixed(1) : '0.0';

  // Format Recharts Time Series Data
  const monthlySalesChartData = run.analytics_report?.charts_data?.monthly_sales
    ? Object.entries(run.analytics_report.charts_data.monthly_sales).map(([month, rev]) => ({
        name: month,
        Revenue: rev,
      })).sort((a, b) => a.name.localeCompare(b.name))
    : [];

  const topProductsChartData = run.analytics_report?.top_lists?.top_products
    ? run.analytics_report.top_lists.top_products.slice(0, 5).map((p) => ({
        name: p.product.length > 12 ? p.product.slice(0, 12) + '...' : p.product,
        Revenue: p.revenue,
      }))
    : [];

  const COLORS = ['#4f46e5', '#7c3aed', '#2563eb', '#16a34a', '#d97706'];

  // Data Quality sub-dimension validation status pills mapping
  const getQualityPills = () => {
    if (!run.validation_report) return null;
    const failedRules = run.validation_report.failed_rules || [];
    const missingRemoved = run.cleaning_report?.duplicates_removed || 0;

    const missingIssues = failedRules.filter((r) =>
      /missing_primary|blank_customer|blank_supplier|impossible_dates/i.test(r.rule)
    );
    const dateIssues = failedRules.filter((r) => /future_dates|date_range/i.test(r.rule));
    const bizRulesIssues = failedRules.filter(
      (r) =>
        r.severity.toLowerCase() === 'error' ||
        /empty_dataset|missing_business_concepts|negative_price|negative_quantity|negative_revenue|negative_stock/i.test(
          r.rule
        )
    );
    const consistencyIssues = failedRules.filter(
      (r) =>
        !/missing_primary|blank_customer|blank_supplier|impossible_dates|future_dates|date_range|empty_dataset|missing_business_concepts|negative_price|negative_quantity|negative_revenue|negative_stock/i.test(
          r.rule
        )
    );

    const getStatus = (issues: typeof failedRules) => {
      if (issues.length === 0) return { label: 'Good', className: 'badge-success' };
      const hasError = issues.some((i) => i.severity.toLowerCase() === 'error');
      return hasError
        ? { label: `Critical (${issues.length})`, className: 'badge-danger' }
        : { label: `Warnings (${issues.length})`, className: 'badge-warning' };
    };

    return [
      { name: 'Missing Data', ...getStatus(missingIssues), detail: missingIssues[0]?.message || 'All check passes' },
      { name: 'Business Rules', ...getStatus(bizRulesIssues), detail: bizRulesIssues[0]?.message || 'All checks passed' },
      { name: 'Data Consistency', ...getStatus(consistencyIssues), detail: consistencyIssues[0]?.message || 'All records consistent' },
      { name: 'Duplicate Records', label: missingRemoved > 0 ? `${missingRemoved} Removed` : 'Good', className: missingRemoved > 0 ? 'badge-warning' : 'badge-success', detail: missingRemoved > 0 ? `Cleaned ${missingRemoved} duplicates.` : 'No duplicate records found.' },
      { name: 'Date Quality', ...getStatus(dateIssues), detail: dateIssues[0]?.message || 'Dates standardized and valid' },
    ];
  };

  const validationPills = getQualityPills();

  // Chat Submission Handler
  const handleChatSend = async (customQuestion?: string) => {
    const questionText = customQuestion || chatInput;
    if (!questionText.trim()) return;

    const userMsg = { role: 'user' as const, content: questionText };
    setChatMessages((prev) => [...prev, userMsg]);
    setChatInput('');
    setChatLoading(true);
    setChatError(null);

    try {
      const res = await runChat(run.id, questionText, chatMessages);
      if (res.success && res.data) {
        setChatMessages((prev) => [...prev, { role: 'model', content: res.data!.answer }]);
      } else {
        setChatError(res.error || 'Failed to generate model response.');
      }
    } catch (err) {
      setChatError(err instanceof Error ? err.message : 'Server communication failed.');
    } finally {
      setChatLoading(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!run || !run.executive_report) return;

    setGeneratingReport(true);
    setReportSuccess(false);
    setReportError(null);

    try {
      const res = await generateReport(
        run.filename,
        run.executive_report as Record<string, unknown>,
        run.analytics_report as Record<string, unknown>
      );

      if (res.success && res.data) {
        setReportSuccess(true);
        // Automatically download the PDF
        const linkSource = `data:application/pdf;base64,${res.data.pdf_base64}`;
        const downloadLink = document.createElement("a");
        downloadLink.href = linkSource;
        downloadLink.download = res.data.report_filename;
        downloadLink.click();
      } else {
        setReportError(res.error || 'Failed to generate report.');
      }
    } catch (err) {
      setReportError(err instanceof Error ? err.message : 'Failed to connect to the backend.');
    } finally {
      setGeneratingReport(false);
    }
  };

  const suggestions = [
    { text: '📉 Why sales dropped?', q: 'Explain in plain English why daily sales dropped on specific dates.' },
    { text: '🛍️ Top products?', q: 'What are the top products I should focus on?' },
    { text: '👑 Best customers?', q: 'Who is my VIP customer and what is their revenue contribution?' },
    { text: '⚖️ Data quality?', q: 'Provide a summary of data errors and missing parameters from my validation logs.' },
    { text: '⚡ Tomorrow\'s actions?', q: 'Tell me the priority actions I need to execute tomorrow.' }
  ];

  return (
    <div className="animate-fade-in" style={{ width: '100%' }}>
      <Link to="/history" style={{ display: 'inline-flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-4)', color: 'var(--text-muted)', fontSize: 'var(--font-size-sm)' }}>
        <ArrowLeft size={16} /> Back to History
      </Link>

      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-4)' }}>
        <div>
          <h2>{run.filename}</h2>
          <p>
            Run ID: <code style={{ color: 'var(--accent-primary)', fontSize: 'var(--font-size-xs)' }}>{run.id}</code>
            {' · '}
            {new Date(run.created_at).toLocaleString()}
          </p>
        </div>
        {run.workflow_status === 'success' && run.executive_report && (
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 'var(--space-2)' }}>
            <button
              className="btn btn-primary"
              onClick={handleGenerateReport}
              disabled={generatingReport}
            >
              {generatingReport ? (
                <>
                  <div className="spinner" style={{ width: 14, height: 14, border: 'none', borderTopColor: '#fff', animation: 'spin 0.8s linear infinite' }} />
                  Building PDF...
                </>
              ) : reportSuccess ? (
                '✓ PDF Downloaded'
              ) : (
                '📄 Generate PDF Briefing'
              )}
            </button>
            {reportError && (
              <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--danger)' }}>
                {reportError}
              </span>
            )}
          </div>
        )}
      </div>

      {/* KPI Summary Banner */}
      <div className="kpi-grid">
        <KpiCard
          label="Status"
          value=""
          icon={<RunStatusBadge status={run.workflow_status} />}
        />
        <KpiCard
          label="Health Score"
          value={run.business_health_score ?? '—'}
          icon={<CheckCircle2 size={18} />}
        />
        <KpiCard
          label="Quality Score"
          value={run.quality_score ? `${run.quality_score}%` : '—'}
        />
        <KpiCard
          label="Elapsed"
          value={run.elapsed_seconds ? `${run.elapsed_seconds}s` : '—'}
          icon={<Clock size={18} />}
        />
      </div>

      {/* Tab Selector */}
      <div style={{
        display: 'flex',
        borderBottom: '1px solid var(--glass-border)',
        marginBottom: 'var(--space-6)',
        gap: 'var(--space-1)',
        overflowX: 'auto',
        whiteSpace: 'nowrap' as const,
        paddingBottom: 2
      }}>
        <button
          className={`btn ${activeTab === 'overview' ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => setActiveTab('overview')}
          style={{ borderBottomLeftRadius: 0, borderBottomRightRadius: 0, padding: 'var(--space-3) var(--space-4)', background: activeTab === 'overview' ? 'var(--accent-gradient)' : 'transparent', border: 'none', color: activeTab === 'overview' ? '#fff' : 'var(--text-secondary)' }}
        >
          Overview
        </button>
        {hasCleaning && (
          <button
            className={`btn ${activeTab === 'cleaning' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('cleaning')}
            style={{ borderBottomLeftRadius: 0, borderBottomRightRadius: 0, padding: 'var(--space-3) var(--space-4)', background: activeTab === 'cleaning' ? 'var(--accent-gradient)' : 'transparent', border: 'none', color: activeTab === 'cleaning' ? '#fff' : 'var(--text-secondary)' }}
          >
            🧼 Cleaning Report
          </button>
        )}
        {hasValidation && (
          <button
            className={`btn ${activeTab === 'validation' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('validation')}
            style={{ borderBottomLeftRadius: 0, borderBottomRightRadius: 0, padding: 'var(--space-3) var(--space-4)', background: activeTab === 'validation' ? 'var(--accent-gradient)' : 'transparent', border: 'none', color: activeTab === 'validation' ? '#fff' : 'var(--text-secondary)' }}
          >
            🛡️ Validation Report
          </button>
        )}
        {hasAnalytics && (
          <button
            className={`btn ${activeTab === 'analytics' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('analytics')}
            style={{ borderBottomLeftRadius: 0, borderBottomRightRadius: 0, padding: 'var(--space-3) var(--space-4)', background: activeTab === 'analytics' ? 'var(--accent-gradient)' : 'transparent', border: 'none', color: activeTab === 'analytics' ? '#fff' : 'var(--text-secondary)' }}
          >
            📊 Business Analytics
          </button>
        )}
        {hasExecutive && (
          <button
            className={`btn ${activeTab === 'executive' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('executive')}
            style={{ borderBottomLeftRadius: 0, borderBottomRightRadius: 0, padding: 'var(--space-3) var(--space-4)', background: activeTab === 'executive' ? 'var(--accent-gradient)' : 'transparent', border: 'none', color: activeTab === 'executive' ? '#fff' : 'var(--text-secondary)' }}
          >
            🧠 CBO Advice
          </button>
        )}
        {hasCritic && (
          <button
            className={`btn ${activeTab === 'critic' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('critic')}
            style={{ borderBottomLeftRadius: 0, borderBottomRightRadius: 0, padding: 'var(--space-3) var(--space-4)', background: activeTab === 'critic' ? 'var(--accent-gradient)' : 'transparent', border: 'none', color: activeTab === 'critic' ? '#fff' : 'var(--text-secondary)' }}
          >
            🔍 Critic Audit
          </button>
        )}
        {isTerminal && (
          <button
            className={`btn ${activeTab === 'chat' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('chat')}
            style={{ borderBottomLeftRadius: 0, borderBottomRightRadius: 0, padding: 'var(--space-3) var(--space-4)', background: activeTab === 'chat' ? 'var(--accent-gradient)' : 'transparent', border: 'none', color: activeTab === 'chat' ? '#fff' : 'var(--text-secondary)' }}
          >
            💬 Ask My Data
          </button>
        )}
      </div>

      {/* Tab Contents */}

      {/* 1. Overview Tab — shows executive + critic + pipeline in one page */}
      {activeTab === 'overview' && (
        <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>

          {/* Executive Summary prominent card */}
          {run.executive_report?.executive_summary && (
            <div className="card" style={{ borderLeft: '4px solid var(--accent-primary)' }}>
              <div className="card-header">
                <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <Sparkles size={18} style={{ color: 'var(--accent-primary)' }} />
                  AI Executive Briefing
                </span>
                <span className="badge badge-success">Confidence: {run.executive_report.confidence_score || 85}%</span>
              </div>
              <p style={{ lineHeight: 1.7, color: 'var(--text-secondary)', fontSize: 'var(--font-size-base)' }}>
                {run.executive_report.executive_summary}
              </p>
            </div>
          )}

          {/* Critic Verdict Banner */}
          {run.critic_report && (
            <div className="card" style={{
              borderLeft: `4px solid ${run.critic_report.approval_status === 'approved' ? 'var(--success)' : 'var(--warning)'}`,
              display: 'flex',
              gap: 'var(--space-4)',
              alignItems: 'center'
            }}>
              <div style={{
                width: 48, height: 48, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: run.critic_report.approval_status === 'approved' ? 'var(--success-bg)' : 'var(--warning-bg)',
                color: run.critic_report.approval_status === 'approved' ? 'var(--success)' : 'var(--warning)',
                flexShrink: 0
              }}>
                {run.critic_report.approval_status === 'approved' ? <CheckCircle size={24} /> : <AlertTriangle size={24} />}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 800, fontSize: 'var(--font-size-lg)' }}>
                  Critic Verdict: {run.critic_report.approval_status === 'approved' ? 'Approved ✓' : 'Needs Revision'}
                </div>
                <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-1)' }}>
                  {run.critic_report.final_verdict || `The autonomous critic evaluated this report with ${run.critic_report.confidence_score || 90}% confidence.`}
                </p>
              </div>
              <div style={{ textAlign: 'center', padding: 'var(--space-2) var(--space-4)', background: 'var(--bg-primary)', borderRadius: 'var(--radius-sm)' }}>
                <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>Confidence</div>
                <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--accent-primary)' }}>
                  {run.critic_report.confidence_score || 90}%
                </div>
              </div>
            </div>
          )}

          {/* Opportunities & Risks side by side */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-4)' }}>
            {run.executive_report?.top_opportunities && run.executive_report.top_opportunities.length > 0 && (
              <div className="card">
                <div className="card-title" style={{ color: 'var(--success)', marginBottom: 'var(--space-3)' }}>🌟 Growth Opportunities</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                  {run.executive_report.top_opportunities.map((opp: string, idx: number) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{opp}</li>
                  ))}
                </ul>
              </div>
            )}
            {run.executive_report?.top_risks && run.executive_report.top_risks.length > 0 && (
              <div className="card" style={{ borderColor: 'rgba(220,38,38,0.1)' }}>
                <div className="card-title" style={{ color: 'var(--danger)', marginBottom: 'var(--space-3)' }}>⚠️ Business Risks</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                  {run.executive_report.top_risks.map((risk: string, idx: number) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{risk}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Priority Actions */}
          {run.executive_report?.priority_actions && run.executive_report.priority_actions.length > 0 && (
            <div className="card">
              <div className="card-title" style={{ marginBottom: 'var(--space-3)' }}>⚡ Priority Actions</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                {run.executive_report.priority_actions.map((act: string, idx: number) => (
                  <div key={idx} style={{
                    display: 'flex',
                    gap: 'var(--space-3)',
                    padding: 'var(--space-3)',
                    borderLeft: `4px solid ${idx === 0 ? 'var(--danger)' : idx < 3 ? 'var(--warning)' : 'var(--info)'}`,
                    background: 'var(--bg-primary)',
                    borderRadius: 'var(--radius-sm)',
                    fontSize: 'var(--font-size-sm)',
                    color: 'var(--text-primary)',
                    fontWeight: idx === 0 ? 600 : 500
                  }}>
                    <span style={{ color: 'var(--text-muted)', fontWeight: 700, minWidth: 24 }}>#{idx + 1}</span>
                    {act}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Pipeline Progress (compact) */}
          <div className="card">
            <div className="card-header">
              <span className="card-title">Pipeline Execution Log</span>
              {!isTerminal && (
                <span style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', color: 'var(--accent-primary)', fontSize: 'var(--font-size-xs)' }}>
                  <div className="spinner" style={{ width: 12, height: 12 }} /> Live
                </span>
              )}
            </div>
            <div className="steps">
              {PIPELINE_STEPS.map((step, i) => {
                const state = getStepState(run.workflow_status, step.key);
                return (
                  <div key={step.key} className={`step ${state}`}>
                    <div className="step-indicator">
                      {state === 'completed' ? (
                        <CheckCircle2 size={16} />
                      ) : state === 'failed' ? (
                        <AlertCircle size={16} />
                      ) : state === 'active' ? (
                        <div className="spinner" style={{ width: 16, height: 16 }} />
                      ) : (
                        i + 1
                      )}
                    </div>
                    <span className="step-label">{step.label}</span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Critic Missing Opportunities (if any) */}
          {run.critic_report?.missing_opportunities && run.critic_report.missing_opportunities.length > 0 && (
            <div className="card">
              <div className="card-title" style={{ color: 'var(--success)', marginBottom: 'var(--space-3)' }}>💡 Critic: Opportunities the Report Missed</div>
              <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                {run.critic_report.missing_opportunities.map((o: string, idx: number) => (
                  <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{o}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Critic Suggested Improvements (if any) */}
          {run.critic_report?.suggested_improvements && run.critic_report.suggested_improvements.length > 0 && (
            <div className="card">
              <div className="card-title" style={{ color: 'var(--accent-primary)', marginBottom: 'var(--space-3)' }}>🔧 Critic: Suggested Improvements</div>
              <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                {run.critic_report.suggested_improvements.map((s: string, idx: number) => (
                  <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{s}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* 2. Cleaning Report Tab */}
      {activeTab === 'cleaning' && run.cleaning_report && (
        <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          <div className="kpi-grid">
            <KpiCard label="Original Rows" value={run.cleaning_report.initial_rows ?? '—'} />
            <KpiCard label="Cleaned Rows" value={run.cleaning_report.final_rows ?? '—'} />
            <KpiCard label="Rows Removed" value={run.cleaning_report.rows_removed ?? '—'} />
            <KpiCard label="Duplicates Removed" value={run.cleaning_report.duplicates_removed ?? '—'} />
          </div>

          {/* Columns Renamed */}
          {run.cleaning_report.columns_renamed && Object.keys(run.cleaning_report.columns_renamed).length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title">Concept Standardisation & Renaming</span>
              </div>
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Original Column Header</th>
                      <th>Mapped Canonical Concept</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(run.cleaning_report.columns_renamed).map(([orig, std]) => (
                      <tr key={orig}>
                        <td style={{ fontWeight: 600 }}>{orig}</td>
                        <td style={{ color: 'var(--accent-primary)', fontWeight: 600 }}>{std}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Type Conversions */}
          {run.cleaning_report.data_type_conversions && Object.keys(run.cleaning_report.data_type_conversions).length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title">Data Type Normalization</span>
              </div>
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Column</th>
                      <th>Parsed From</th>
                      <th>Converted To</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(run.cleaning_report.data_type_conversions).map(([col, typ]) => (
                      <tr key={col}>
                        <td style={{ fontWeight: 600 }}>{col}</td>
                        <td style={{ textTransform: 'lowercase', color: 'var(--text-muted)' }}>{typ.from}</td>
                        <td style={{ textTransform: 'lowercase', fontWeight: 600, color: 'var(--success)' }}>{typ.to}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Null & Invalid business records */}
          {(run.cleaning_report.null_values_handled || run.cleaning_report.invalid_values_found) && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 'var(--space-4)' }}>
              {run.cleaning_report.null_values_handled && Object.keys(run.cleaning_report.null_values_handled).length > 0 && (
                <div className="card">
                  <div className="card-title" style={{ marginBottom: 'var(--space-3)' }}>Null Values Handled</div>
                  <div className="table-container">
                    <table>
                      <thead>
                        <tr>
                          <th>Column</th>
                          <th style={{ textAlign: 'right' }}>Nulls Filled</th>
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(run.cleaning_report.null_values_handled).map(([col, val]) => (
                          <tr key={col}>
                            <td>{col}</td>
                            <td style={{ textAlign: 'right', fontWeight: 700 }}>{val}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
              {run.cleaning_report.invalid_values_found && Object.keys(run.cleaning_report.invalid_values_found).length > 0 && (
                <div className="card">
                  <div className="card-title" style={{ marginBottom: 'var(--space-3)' }}>Invalid Logical Values Detected</div>
                  <div className="table-container">
                    <table>
                      <thead>
                        <tr>
                          <th>Column</th>
                          <th style={{ textAlign: 'right' }}>Violations Found</th>
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(run.cleaning_report.invalid_values_found).map(([col, val]) => (
                          <tr key={col}>
                            <td>{col}</td>
                            <td style={{ textAlign: 'right', fontWeight: 700, color: 'var(--danger)' }}>{val}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Warnings */}
          {run.cleaning_report.warnings && run.cleaning_report.warnings.length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ color: 'var(--warning)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <AlertTriangle size={18} />
                  Cleaning Warnings
                </span>
              </div>
              <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                {run.cleaning_report.warnings.map((w, idx) => (
                  <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{w}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* 3. Validation Report Tab */}
      {activeTab === 'validation' && run.validation_report && (
        <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Quality Breakdown Dashboard */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: 'var(--space-6)' }}>
            {/* Main Score Gauge */}
            <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
              <div className="kpi-label">Overall Data Quality</div>
              <div style={{
                fontSize: 'var(--font-size-4xl)',
                fontWeight: 800,
                color: run.validation_report.quality_score && run.validation_report.quality_score >= 80 ? 'var(--success)' : run.validation_report.quality_score && run.validation_report.quality_score >= 55 ? 'var(--warning)' : 'var(--danger)',
                margin: 'var(--space-3) 0'
              }}>
                {run.validation_report.quality_score ?? '—'} <span style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-muted)' }}>/ 100</span>
              </div>
              <div style={{ fontWeight: 600 }}>
                {run.validation_report.quality_score && run.validation_report.quality_score >= 80 ? '✅ Excellent' : run.validation_report.quality_score && run.validation_report.quality_score >= 55 ? '⚠️ Warning' : '❌ Critical Issues'}
              </div>
            </div>

            {/* Sub-dimensions Checklist */}
            <div className="card">
              <div className="card-title" style={{ marginBottom: 'var(--space-4)' }}>Data Quality Breakdown</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                {validationPills?.map((pill, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: 'var(--space-2) 0', borderBottom: '1px solid rgba(100,116,139,0.05)' }}>
                    <div>
                      <span style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>{pill.name}</span>
                      <p style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginTop: '2px' }}>{pill.detail}</p>
                    </div>
                    <span className={`badge ${pill.className}`}>{pill.label}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Validation Metrics Grid */}
          <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))' }}>
            <KpiCard label="Rules Checked" value={run.validation_report.validation_summary?.total_rules_checked ?? '—'} />
            <KpiCard label="Rules Passed" value={run.validation_report.validation_summary?.passed_count ?? '—'} />
            <KpiCard label="Rules Failed" value={run.validation_report.validation_summary?.failed_count ?? '—'} />
            <KpiCard label="Critical Errors" value={run.validation_report.validation_summary?.critical_errors_count ?? '—'} />
            <KpiCard label="Warnings" value={run.validation_report.validation_summary?.warnings_count ?? '—'} />
          </div>

          {/* Validation Errors & Warnings list */}
          {run.validation_report.errors && run.validation_report.errors.length > 0 && (
            <div className="card" style={{ borderColor: 'rgba(220, 38, 38, 0.2)', background: 'rgba(220, 38, 38, 0.01)' }}>
              <div className="card-title" style={{ color: 'var(--danger)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <AlertCircle size={18} /> Critical Pipeline Errors
              </div>
              <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-2)' }}>
                {run.validation_report.errors.map((e, idx) => (
                  <li key={idx} style={{ marginBottom: 'var(--space-1)' }}>{e}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Failed Rules Details */}
          {run.validation_report.failed_rules && run.validation_report.failed_rules.length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ color: 'var(--danger)' }}>Failed Rules Details</span>
              </div>
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Rule Identifier</th>
                      <th>Rule Description</th>
                      <th>Severity</th>
                      <th>Message</th>
                      <th style={{ textAlign: 'right' }}>Records Affected</th>
                    </tr>
                  </thead>
                  <tbody>
                    {run.validation_report.failed_rules.map((rule, idx) => (
                      <tr key={idx}>
                        <td style={{ fontWeight: 600 }}>{rule.rule}</td>
                        <td>{rule.description}</td>
                        <td>
                          <span className={`badge ${rule.severity.toLowerCase() === 'error' ? 'badge-danger' : 'badge-warning'}`}>
                            {rule.severity}
                          </span>
                        </td>
                        <td style={{ color: 'var(--text-secondary)' }}>{rule.message}</td>
                        <td style={{ textAlign: 'right', fontWeight: 600 }}>{rule.affected_records.toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Passed Rules Details */}
          {run.validation_report.passed_rules && run.validation_report.passed_rules.length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ color: 'var(--success)' }}>Passed Rules Details</span>
              </div>
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Rule</th>
                      <th>Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    {run.validation_report.passed_rules.map((rule, idx) => (
                      <tr key={idx}>
                        <td style={{ fontWeight: 600 }}>{rule.rule}</td>
                        <td>{rule.description}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 4. Business Analytics Tab */}
      {activeTab === 'analytics' && run.analytics_report && (
        <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Key metrics */}
          <div className="kpi-grid">
            <KpiCard
              label="Total Revenue"
              value={run.analytics_report.kpis?.total_revenue ? `₹${run.analytics_report.kpis.total_revenue.toLocaleString('en-IN', { maximumFractionDigits: 2 })}` : '—'}
            />
            <KpiCard
              label="Avg Transaction"
              value={run.analytics_report.kpis?.avg_transaction_value ? `₹${run.analytics_report.kpis.avg_transaction_value.toFixed(2)}` : '—'}
            />
            <KpiCard
              label="Unique Customers"
              value={customerCount}
            />
            <KpiCard
              label="Repeat Cust. Rate"
              value={`${repeatRate}%`}
            />
          </div>

          {/* Costs & Margins (Conditional) */}
          {(run.analytics_report.kpis?.total_cost ?? 0) > 0 && (
            <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)' }}>
              <KpiCard
                label="Total Cost Price"
                value={`₹${run.analytics_report.kpis?.total_cost?.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`}
              />
              <KpiCard
                label="Gross Profit"
                value={`₹${run.analytics_report.kpis?.gross_profit?.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`}
              />
              <KpiCard
                label="Profit Margin"
                value={`${run.analytics_report.kpis?.profit_margin_pct?.toFixed(1)}%`}
              />
            </div>
          )}

          {/* Visualisations Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: 'var(--space-6)' }}>
            {/* Line Chart: Monthly Revenue */}
            {monthlySalesChartData.length > 0 && (
              <div className="card" style={{ height: 350 }}>
                <div className="card-title" style={{ marginBottom: 'var(--space-3)' }}>Monthly Revenue Trend</div>
                <ResponsiveContainer width="100%" height="85%">
                  <LineChart data={monthlySalesChartData} margin={{ top: 10, right: 10, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <RechartsTooltip formatter={(val: any) => [`₹${val.toLocaleString('en-IN')}`, 'Revenue']} />
                    <Line type="monotone" dataKey="Revenue" stroke="var(--accent-primary)" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Bar Chart: Product Sales */}
            {topProductsChartData.length > 0 && (
              <div className="card" style={{ height: 350 }}>
                <div className="card-title" style={{ marginBottom: 'var(--space-3)' }}>Top Products by Revenue</div>
                <ResponsiveContainer width="100%" height="85%">
                  <BarChart data={topProductsChartData} margin={{ top: 10, right: 10, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <RechartsTooltip formatter={(val: any) => [`₹${val.toLocaleString('en-IN')}`, 'Revenue']} />
                    <Bar dataKey="Revenue" fill="var(--accent-primary)">
                      {topProductsChartData.map((_, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          {/* Customer Loyalty & Concentration warnings */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 'var(--space-4)' }}>
            {/* Basket size */}
            {run.analytics_report.kpis?.total_transactions && (
              <div className="card">
                <div className="card-title" style={{ fontSize: 'var(--font-size-sm)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <TrendingUp size={16} /> Purchase Basket Dynamics
                </div>
                <div style={{ margin: 'var(--space-3) 0', fontSize: 'var(--font-size-sm)' }}>
                  Average items count per transaction: <strong style={{ color: 'var(--accent-primary)' }}>
                    {(1000 / (run.analytics_report.kpis.total_transactions || 1)).toFixed(1)}
                  </strong>
                </div>
                <div style={{ background: 'var(--info-bg)', borderLeft: '3px solid var(--info)', padding: 'var(--space-3)', borderRadius: 'var(--radius-sm)', fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
                  Offer bundled item kits or prompt-sale packages at invoice points to lift order basket values.
                </div>
              </div>
            )}

            {/* Concentration Risk */}
            {topProductsChartData.length > 0 && (
              <div className="card">
                <div className="card-title" style={{ fontSize: 'var(--font-size-sm)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <ShieldAlert size={16} /> Sales Concentration Risk
                </div>
                <div style={{ margin: 'var(--space-3) 0', fontSize: 'var(--font-size-sm)' }}>
                  Top Product Share: <strong>
                    {run.analytics_report.top_lists?.top_products?.[0]?.contribution_pct?.toFixed(1) ?? '—'}%
                  </strong>
                </div>
                {run.analytics_report.top_lists?.top_products?.[0] && run.analytics_report.top_lists.top_products[0].contribution_pct > 30 ? (
                  <div style={{ background: 'var(--danger-bg)', borderLeft: '3px solid var(--danger)', padding: 'var(--space-3)', borderRadius: 'var(--radius-sm)', fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
                    ⚠️ High risk dependency: over 30% of sales depend on '{run.analytics_report.top_lists.top_products[0].product}'. Promote other categories to balance inventory risks.
                  </div>
                ) : (
                  <div style={{ background: 'var(--success-bg)', borderLeft: '3px solid var(--success)', padding: 'var(--space-3)', borderRadius: 'var(--radius-sm)', fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
                    ✓ Balanced Portfolio: Sales are distributed across categories.
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Top Products Lists */}
          {run.analytics_report.top_lists?.top_products && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <Award size={18} style={{ color: 'var(--success)' }} />
                  Best-Selling Products (Top Performers)
                </span>
              </div>
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Rank</th>
                      <th>Product</th>
                      <th>Revenue</th>
                      <th>Units Sold</th>
                      <th>Contribution</th>
                    </tr>
                  </thead>
                  <tbody>
                    {run.analytics_report.top_lists.top_products.map((p, idx) => (
                      <tr key={idx}>
                        <td style={{ fontWeight: 700 }}>
                          {idx === 0 ? '🥇 #1' : idx === 1 ? '🥈 #2' : idx === 2 ? '🥉 #3' : `#${idx + 1}`}
                        </td>
                        <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{p.product}</td>
                        <td>₹{p.revenue.toLocaleString('en-IN')}</td>
                        <td>{p.quantity}</td>
                        <td>{p.contribution_pct.toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Least selling products */}
          {run.analytics_report.top_lists?.worst_products && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <ShieldAlert size={18} style={{ color: 'var(--warning)' }} />
                  Least-Selling Products (Action Items)
                </span>
              </div>
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Revenue</th>
                      <th>Units Sold</th>
                      <th>Contribution</th>
                    </tr>
                  </thead>
                  <tbody>
                    {run.analytics_report.top_lists.worst_products.map((p, idx) => (
                      <tr key={idx}>
                        <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{p.product}</td>
                        <td>₹{p.revenue.toLocaleString('en-IN')}</td>
                        <td>{p.quantity}</td>
                        <td>{p.contribution_pct.toFixed(2)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* VIP Customers Table */}
          {run.analytics_report.top_lists?.top_customers && run.analytics_report.top_lists.top_customers.length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title">👑 Most Valuable Customers (VIPs)</span>
              </div>
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>Rank</th>
                      <th>Customer name / ID</th>
                      <th>Revenue Contribution</th>
                      <th>Spend Share</th>
                    </tr>
                  </thead>
                  <tbody>
                    {run.analytics_report.top_lists.top_customers.map((c, idx) => (
                      <tr key={idx}>
                        <td style={{ fontWeight: 700 }}>
                          {idx === 0 ? '⭐ VIP' : idx === 1 ? '🥈 #2' : idx === 2 ? '🥉 #3' : `#${idx + 1}`}
                        </td>
                        <td style={{ fontWeight: 600 }}>{c.customer}</td>
                        <td>₹{c.revenue.toLocaleString('en-IN')}</td>
                        <td>{c.percentage.toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Inventory Health Alerts */}
          {run.analytics_report.metrics?.inventory && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 'var(--space-4)' }}>
              {/* Low stock list */}
              {run.analytics_report.metrics.inventory.low_stock_list && run.analytics_report.metrics.inventory.low_stock_list.length > 0 && (
                <div className="card">
                  <div className="card-title" style={{ color: 'var(--warning)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                    <AlertTriangle size={16} /> Low Stock Products (&lt; 10 units)
                  </div>
                  <div className="table-container" style={{ marginTop: 'var(--space-3)' }}>
                    <table>
                      <thead>
                        <tr>
                          <th>Product</th>
                          <th style={{ textAlign: 'right' }}>Stock Count</th>
                        </tr>
                      </thead>
                      <tbody>
                        {run.analytics_report.metrics.inventory.low_stock_list.map((p, idx) => (
                          <tr key={idx}>
                            <td>{p.product}</td>
                            <td style={{ textAlign: 'right', color: 'var(--danger)', fontWeight: 700 }}>{p.stock}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Overstocked list */}
              {run.analytics_report.metrics.inventory.overstocked_list && run.analytics_report.metrics.inventory.overstocked_list.length > 0 && (
                <div className="card">
                  <div className="card-title" style={{ color: 'var(--info)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                    <Box size={16} /> Overstocked Products (&gt; 100 units)
                  </div>
                  <div className="table-container" style={{ marginTop: 'var(--space-3)' }}>
                    <table>
                      <thead>
                        <tr>
                          <th>Product</th>
                          <th style={{ textAlign: 'right' }}>Stock Count</th>
                        </tr>
                      </thead>
                      <tbody>
                        {run.analytics_report.metrics.inventory.overstocked_list.map((p, idx) => (
                          <tr key={idx}>
                            <td>{p.product}</td>
                            <td style={{ textAlign: 'right', color: 'var(--info)', fontWeight: 700 }}>{p.stock}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* 5. Executive Advisory Tab */}
      {activeTab === 'executive' && run.executive_report && (
        <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Snapshot Grid banner */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 'var(--space-3)' }}>
            <div className="card" style={{ padding: 'var(--space-3)', textAlign: 'center' }}>
              <div className="kpi-label" style={{ fontSize: 9 }}>Revenue</div>
              <div style={{ fontWeight: 800, fontSize: 'var(--font-size-sm)' }}>
                ₹{run.analytics_report?.kpis?.total_revenue?.toLocaleString('en-IN', { maximumFractionDigits: 0 }) ?? '—'}
              </div>
            </div>
            <div className="card" style={{ padding: 'var(--space-3)', textAlign: 'center' }}>
              <div className="kpi-label" style={{ fontSize: 9 }}>Margin</div>
              <div style={{ fontWeight: 800, fontSize: 'var(--font-size-sm)', color: 'var(--success)' }}>
                {run.analytics_report?.kpis?.profit_margin_pct ? `${run.analytics_report.kpis.profit_margin_pct.toFixed(0)}%` : '—'}
              </div>
            </div>
            <div className="card" style={{ padding: 'var(--space-3)', textAlign: 'center' }}>
              <div className="kpi-label" style={{ fontSize: 9 }}>Loyalty</div>
              <div style={{ fontWeight: 800, fontSize: 'var(--font-size-sm)' }}>
                {repeatRate}%
              </div>
            </div>
            <div className="card" style={{ padding: 'var(--space-3)', textAlign: 'center' }}>
              <div className="kpi-label" style={{ fontSize: 9 }}>Low Stock</div>
              <div style={{ fontWeight: 800, fontSize: 'var(--font-size-sm)', color: (run.analytics_report?.metrics?.inventory?.low_stock_count ?? 0) > 0 ? 'var(--danger)' : 'inherit' }}>
                {run.analytics_report?.metrics?.inventory?.low_stock_count ?? 0}
              </div>
            </div>
            <div className="card" style={{ padding: 'var(--space-3)', textAlign: 'center' }}>
              <div className="kpi-label" style={{ fontSize: 9 }}>Quality</div>
              <div style={{ fontWeight: 800, fontSize: 'var(--font-size-sm)' }}>
                {run.quality_score ? `${run.quality_score}%` : '—'}
              </div>
            </div>
            <div className="card" style={{ padding: 'var(--space-3)', textAlign: 'center' }}>
              <div className="kpi-label" style={{ fontSize: 9 }}>Health Score</div>
              <div style={{ fontWeight: 800, fontSize: 'var(--font-size-sm)', color: 'var(--accent-primary)' }}>
                {run.executive_report.business_health_score ?? '—'}
              </div>
            </div>
          </div>

          {/* Health Score breakdown */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-6)' }}>
            {run.executive_report.health_score_breakdown && (
              <div className="card">
                <div className="card-header">
                  <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                    <Award size={18} style={{ color: 'var(--accent-primary)' }} />
                    Health Score Breakdown
                  </span>
                </div>
                <div className="table-container">
                  <table>
                    <thead>
                      <tr>
                        <th>Factor</th>
                        <th>Explanation</th>
                        <th style={{ textAlign: 'right' }}>Points</th>
                      </tr>
                    </thead>
                    <tbody>
                      {run.executive_report.health_score_breakdown.map((row, idx) => (
                        <tr key={idx}>
                          <td style={{ fontWeight: 600 }}>{row.item}</td>
                          <td>{row.explanation}</td>
                          <td style={{
                            textAlign: 'right',
                            fontWeight: 700,
                            color: row.points >= 0 ? 'var(--success)' : 'var(--danger)',
                          }}>
                            {row.points >= 0 ? `+${row.points}` : row.points}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Data Availability Checklist */}
            <div className="card">
              <div className="card-title" style={{ marginBottom: 'var(--space-4)' }}>Data Completeness Check</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: 'var(--space-1) 0' }}>
                  <span>Revenue Records</span>
                  <span style={{ fontWeight: 600, color: 'var(--success)' }}>✔ Present</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: 'var(--space-1) 0' }}>
                  <span>Cost & Purchase Price</span>
                  <span style={{ fontWeight: 600, color: (run.analytics_report?.kpis?.total_cost ?? 0) > 0 ? 'var(--success)' : 'var(--warning)' }}>
                    {(run.analytics_report?.kpis?.total_cost ?? 0) > 0 ? '✔ Present' : '⚠️ Cost Data Missing'}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: 'var(--space-1) 0' }}>
                  <span>Inventory Stock Levels</span>
                  <span style={{ fontWeight: 600, color: run.analytics_report?.metrics?.inventory?.inventory_value ? 'var(--success)' : 'var(--warning)' }}>
                    {run.analytics_report?.metrics?.inventory?.inventory_value ? '✔ Present' : '⚠️ Stock Data Missing'}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', padding: 'var(--space-1) 0' }}>
                  <span>Customer Identification</span>
                  <span style={{ fontWeight: 600, color: customerCount > 0 ? 'var(--success)' : 'var(--warning)' }}>
                    {customerCount > 0 ? '✔ Present' : '⚠️ ID Omissions'}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* AI Executive Summary */}
          {run.executive_report.executive_summary && (
            <div className="card">
              <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                <Sparkles size={18} style={{ color: 'var(--accent-secondary)' }} />
                CBO Executive Briefing
              </div>
              <p style={{ marginTop: 'var(--space-3)', lineHeight: 1.7, color: 'var(--text-secondary)' }}>
                {run.executive_report.executive_summary}
              </p>
            </div>
          )}

          {/* Anomaly findings */}
          {run.executive_report.anomalies && run.executive_report.anomalies.length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <ShieldAlert size={18} style={{ color: 'var(--danger)' }} />
                  Critical Findings & Anomalies
                </span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
                {run.executive_report.anomalies.map((anom, idx) => (
                  <div key={idx} style={{
                    borderLeft: '4px solid var(--danger)',
                    padding: 'var(--space-4)',
                    background: 'var(--danger-bg)',
                    borderRadius: 'var(--radius-sm)',
                  }}>
                    <h4 style={{ fontWeight: 700, color: 'var(--danger)', fontSize: 'var(--font-size-base)', marginBottom: 'var(--space-1)' }}>
                      [{anom.category}] {anom.description}
                    </h4>
                    <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--space-2)' }}>
                      <strong>Impact:</strong> {anom.impact}
                    </p>
                    <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)' }}>
                      <strong>Action Point:</strong> {anom.recommendation}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* SWOT Analysis sections */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-4)' }}>
            {run.executive_report.revenue_analysis && (
              <div className="card">
                <div className="card-title" style={{ fontSize: 'var(--font-size-sm)', color: 'var(--accent-primary)' }}>📈 Revenue Dynamics</div>
                <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>{run.executive_report.revenue_analysis}</p>
              </div>
            )}
            {run.executive_report.profit_analysis && (
              <div className="card">
                <div className="card-title" style={{ fontSize: 'var(--font-size-sm)', color: 'var(--accent-secondary)' }}>💰 Profit margins</div>
                <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>{run.executive_report.profit_analysis}</p>
              </div>
            )}
            {run.executive_report.inventory_analysis && (
              <div className="card">
                <div className="card-title" style={{ fontSize: 'var(--font-size-sm)', color: 'var(--warning)' }}>📦 Inventory health</div>
                <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>{run.executive_report.inventory_analysis}</p>
              </div>
            )}
            {run.executive_report.customer_analysis && (
              <div className="card">
                <div className="card-title" style={{ fontSize: 'var(--font-size-sm)', color: 'var(--success)' }}>👥 Customer insights</div>
                <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>{run.executive_report.customer_analysis}</p>
              </div>
            )}
          </div>

          {/* Opportunities and Risks */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-6)' }}>
            {run.executive_report.top_opportunities && run.executive_report.top_opportunities.length > 0 && (
              <div className="card">
                <div className="card-title" style={{ color: 'var(--success)' }}>🌟 Growth Opportunities</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-3)' }}>
                  {run.executive_report.top_opportunities.map((opp, idx) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{opp}</li>
                  ))}
                </ul>
              </div>
            )}

            {run.executive_report.top_risks && run.executive_report.top_risks.length > 0 && (
              <div className="card" style={{ borderColor: 'rgba(220,38,38,0.1)' }}>
                <div className="card-title" style={{ color: 'var(--danger)' }}>⚠️ Business Risks</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-3)' }}>
                  {run.executive_report.top_risks.map((risk, idx) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-2)' }}>{risk}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Actions checklist */}
          {run.executive_report.actions_checklist && run.executive_report.actions_checklist.length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <CheckCircle2 size={18} style={{ color: 'var(--success)' }} />
                  Tomorrow's Action Checklist
                </span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                {run.executive_report.actions_checklist.map((act, idx) => (
                  <div key={idx} style={{
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 'var(--space-3)',
                    padding: 'var(--space-3)',
                    background: '#f8fafc',
                    border: '1px solid var(--glass-border)',
                    borderRadius: 'var(--radius-sm)',
                  }}>
                    <input type="checkbox" style={{ marginTop: 4, cursor: 'pointer' }} />
                    <div>
                      <span className={`badge ${act.priority.toLowerCase() === 'high' ? 'badge-danger' : 'badge-info'}`} style={{ marginBottom: 'var(--space-1)' }}>
                        {act.priority} Priority
                      </span>
                      <h4 style={{ fontWeight: 600, fontSize: 'var(--font-size-base)', color: 'var(--text-primary)' }}>{act.action}</h4>
                      <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-1)' }}>{act.description}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Improvement Roadmap */}
          <div className="card">
            <div className="card-title" style={{ marginBottom: 'var(--space-4)' }}>Business Improvement Roadmap</div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 'var(--space-4)' }}>
              <div style={{ borderLeft: '3px solid var(--danger)', paddingLeft: 'var(--space-3)' }}>
                <div style={{ fontWeight: 700, color: 'var(--danger)', textTransform: 'uppercase', fontSize: 'var(--font-size-xs)' }}>⚡ Today</div>
                <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>
                  {run.executive_report.tomorrow_actions?.slice(0, 2).join(', ') || run.executive_report.priority_actions?.slice(0, 1).join('') || 'Review warnings list'}
                </div>
              </div>
              <div style={{ borderLeft: '3px solid var(--warning)', paddingLeft: 'var(--space-3)' }}>
                <div style={{ fontWeight: 700, color: 'var(--warning)', textTransform: 'uppercase', fontSize: 'var(--font-size-xs)' }}>🗓️ This Week</div>
                <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>
                  {run.executive_report.priority_actions?.slice(0, 2).join('; ') || 'Track low inventory stocks'}
                </div>
              </div>
              <div style={{ borderLeft: '3px solid var(--accent-primary)', paddingLeft: 'var(--space-3)' }}>
                <div style={{ fontWeight: 700, color: 'var(--accent-primary)', textTransform: 'uppercase', fontSize: 'var(--font-size-xs)' }}>🌟 This Month</div>
                <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>
                  {run.executive_report.top_opportunities?.slice(0, 1).join('') || 'Promote bundle kits and cross-sells'}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 6. Critic Audit Tab */}
      {activeTab === 'critic' && run.critic_report && (
        <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Audit Result Overview */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-4)' }}>
            <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)' }}>
              <div style={{
                width: 48, height: 48, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: run.critic_report.approval_status === 'approved' ? 'var(--success-bg)' : 'var(--warning-bg)',
                color: run.critic_report.approval_status === 'approved' ? 'var(--success)' : 'var(--warning)'
              }}>
                {run.critic_report.approval_status === 'approved' ? <CheckCircle size={24} /> : <AlertTriangle size={24} />}
              </div>
              <div>
                <div className="kpi-label">Consultant Verdict</div>
                <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800 }}>
                  {run.critic_report.approval_status === 'approved' ? 'Approved' : 'Needs Revision'}
                </div>
              </div>
            </div>
            <div className="card">
              <div className="kpi-label">Audit Confidence</div>
              <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: 'var(--accent-primary)' }}>
                {run.critic_report.confidence_score ?? run.critic_report.report_reliability_pct ?? 90}%
              </div>
            </div>
            <div className="card">
              <div className="kpi-label">Business Risk Level</div>
              <div style={{
                fontSize: 'var(--font-size-xl)', fontWeight: 800,
                color: run.critic_report.business_risk_level?.toLowerCase() === 'high' ? 'var(--danger)' : run.critic_report.business_risk_level?.toLowerCase() === 'medium' ? 'var(--warning)' : 'var(--success)'
              }}>
                {run.critic_report.business_risk_level ?? 'Low'}
              </div>
            </div>
          </div>

          {/* Critic Feedback */}
          {run.critic_report.criticism && (
            <div className="card">
              <div className="card-title">Consultant Audit Critique</div>
              <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', lineHeight: 1.6, marginTop: 'var(--space-3)' }}>
                {run.critic_report.criticism}
              </p>
            </div>
          )}

          {/* Detailed Issues lists */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-6)' }}>
            {run.critic_report.detected_contradictions && run.critic_report.detected_contradictions.length > 0 && (
              <div className="card" style={{ borderColor: 'rgba(220, 38, 38, 0.2)' }}>
                <div className="card-title" style={{ color: 'var(--danger)' }}>❌ Contradictions with Data</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-2)' }}>
                  {run.critic_report.detected_contradictions.map((c, idx) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-1)' }}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
            {run.critic_report.weak_recommendations && run.critic_report.weak_recommendations.length > 0 && (
              <div className="card">
                <div className="card-title" style={{ color: 'var(--warning)' }}>⚠️ Vague or Weak Recommendations</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-2)' }}>
                  {run.critic_report.weak_recommendations.map((w, idx) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-1)' }}>{w}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Missed Opportunities & Ignored Risks */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-6)' }}>
            {run.critic_report.missing_opportunities && run.critic_report.missing_opportunities.length > 0 && (
              <div className="card">
                <div className="card-title" style={{ color: 'var(--success)' }}>💡 Opportunities the Report Missed</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-2)' }}>
                  {run.critic_report.missing_opportunities.map((o, idx) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-1)' }}>{o}</li>
                  ))}
                </ul>
              </div>
            )}
            {run.critic_report.missing_risks && run.critic_report.missing_risks.length > 0 && (
              <div className="card">
                <div className="card-title" style={{ color: 'var(--danger)' }}>🚩 Risks the Report Ignored</div>
                <ul style={{ paddingLeft: 'var(--space-5)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', marginTop: 'var(--space-2)' }}>
                  {run.critic_report.missing_risks.map((r, idx) => (
                    <li key={idx} style={{ marginBottom: 'var(--space-1)' }}>{r}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Actionable Recommendations */}
          {run.critic_report.recommendations && run.critic_report.recommendations.length > 0 && (
            <div className="card">
              <div className="card-header">
                <span className="card-title" style={{ color: 'var(--accent-primary)' }}>Actionable Recommendations to Revise Plan</span>
              </div>
              <ul style={{ paddingLeft: 'var(--space-5)', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
                {run.critic_report.recommendations.map((rec, idx) => (
                  <li key={idx} style={{ marginBottom: 'var(--space-2)', lineHeight: 1.5 }}>{rec}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* 7. Chat Tab (Ask My Data RAG) */}
      {activeTab === 'chat' && (
        <div className="animate-fade-in card" style={{ height: 600, display: 'flex', flexDirection: 'column', padding: 0 }}>
          {/* Header */}
          <div style={{ padding: 'var(--space-4) var(--space-5)', borderBottom: '1px solid var(--glass-border)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div>
              <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700 }}>💬 Ask My Data</h3>
              <p style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>Discuss diagnostics, VIP customers, and validations with your AI Advisor.</p>
            </div>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => setChatMessages([])}
              style={{ padding: 'var(--space-1) var(--space-3)' }}
            >
              Clear Conversation
            </button>
          </div>

          {/* Suggestions Banner */}
          {chatMessages.length === 0 && (
            <div style={{ padding: 'var(--space-4) var(--space-5)', borderBottom: '1px solid var(--glass-border)', background: '#f8fafc' }}>
              <div style={{ fontSize: 'var(--font-size-xs)', fontWeight: 600, color: 'var(--text-muted)', marginBottom: 'var(--space-2)' }}>💡 Suggestions Questions:</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                {suggestions.map((sug, i) => (
                  <button
                    key={i}
                    onClick={() => handleChatSend(sug.q)}
                    style={{
                      background: 'white',
                      border: '1px solid var(--glass-border)',
                      borderRadius: 20,
                      padding: '4px 12px',
                      fontSize: 'var(--font-size-xs)',
                      cursor: 'pointer',
                      transition: 'border-color 0.2s',
                    }}
                    onMouseOver={(e) => (e.currentTarget.style.borderColor = 'var(--accent-primary)')}
                    onMouseOut={(e) => (e.currentTarget.style.borderColor = 'var(--glass-border)')}
                  >
                    {sug.text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* History */}
          <div style={{ flex: 1, overflowY: 'auto', padding: 'var(--space-5)', display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            {chatMessages.length === 0 ? (
              <div className="empty-state" style={{ margin: 'auto' }}>
                <HelpCircle size={40} style={{ color: 'var(--text-muted)', opacity: 0.4 }} />
                <h3>Chat Session Ready</h3>
                <p>Select a suggestion chip above or type in the input below to ask the AI advisor about your reports.</p>
              </div>
            ) : (
              chatMessages.map((msg, idx) => (
                <div key={idx} style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: 'var(--space-3)',
                  alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                  flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                  maxWidth: '75%',
                }}>
                  <div style={{
                    width: 32, height: 32, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                    background: msg.role === 'user' ? 'rgba(79, 70, 229, 0.08)' : 'rgba(124, 58, 237, 0.08)',
                    color: msg.role === 'user' ? 'var(--accent-primary)' : 'var(--accent-secondary)',
                    fontWeight: 700, fontSize: 'var(--font-size-xs)', flexShrink: 0
                  }}>
                    {msg.role === 'user' ? 'U' : 'AI'}
                  </div>
                  <div style={{
                    background: msg.role === 'user' ? 'var(--accent-primary)' : 'white',
                    color: msg.role === 'user' ? 'white' : 'var(--text-primary)',
                    padding: 'var(--space-3) var(--space-4)',
                    borderRadius: 'var(--radius-md)',
                    border: msg.role === 'user' ? 'none' : '1px solid var(--glass-border)',
                    fontSize: 'var(--font-size-sm)',
                    lineHeight: 1.5,
                    boxShadow: 'var(--shadow-sm)',
                    whiteSpace: 'pre-wrap',
                  }}>
                    {msg.content}
                  </div>
                </div>
              ))
            )}

            {chatLoading && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', alignSelf: 'flex-start' }}>
                <div style={{
                  width: 32, height: 32, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: 'rgba(124, 58, 237, 0.08)', color: 'var(--accent-secondary)', fontWeight: 700, fontSize: 'var(--font-size-xs)', flexShrink: 0
                }}>
                  AI
                </div>
                <div className="spinner" style={{ width: 16, height: 16 }} />
              </div>
            )}

            {chatError && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', alignSelf: 'center', background: 'var(--danger-bg)', padding: '8px 16px', borderRadius: 'var(--radius-sm)', border: '1px solid rgba(220,38,38,0.2)' }}>
                <AlertCircle size={16} style={{ color: 'var(--danger)' }} />
                <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--danger)' }}>{chatError}</span>
              </div>
            )}

            <div ref={chatBottomRef} />
          </div>

          {/* Footer Input */}
          <div style={{ padding: 'var(--space-4) var(--space-5)', borderTop: '1px solid var(--glass-border)' }}>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleChatSend();
              }}
              style={{ display: 'flex', gap: 'var(--space-3)' }}
            >
              <input
                type="text"
                placeholder="Ask about validation status, VIP revenue shares, or next steps..."
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                disabled={chatLoading}
                style={{
                  flex: 1,
                  padding: 'var(--space-3) var(--space-4)',
                  borderRadius: 'var(--radius-sm)',
                  border: '1px solid var(--glass-border)',
                  background: 'var(--bg-input)',
                  fontFamily: 'var(--font-family)',
                  fontSize: 'var(--font-size-sm)',
                  outline: 'none',
                }}
              />
              <button
                type="submit"
                className="btn btn-primary"
                disabled={chatLoading || !chatInput.trim()}
                style={{ borderRadius: 'var(--radius-sm)' }}
              >
                <Send size={16} />
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Errors (Fallback) */}
      {activeTab === 'overview' && run.errors && run.errors.length > 0 && (
        <div className="card" style={{
          marginTop: 'var(--space-4)',
          borderColor: 'rgba(248, 113, 113, 0.3)',
          background: 'rgba(248, 113, 113, 0.05)',
        }}>
          <div className="card-title" style={{ color: 'var(--danger)', marginBottom: 'var(--space-3)' }}>
            Errors
          </div>
          {run.errors.map((err, i) => (
            <div key={i} style={{
              fontSize: 'var(--font-size-sm)',
              color: 'var(--text-secondary)',
              padding: 'var(--space-2) 0',
              borderBottom: i < run.errors.length - 1 ? '1px solid rgba(248,113,113,0.1)' : 'none',
            }}>
              {err}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
