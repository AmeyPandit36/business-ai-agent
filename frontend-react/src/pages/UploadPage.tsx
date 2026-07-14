import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileSpreadsheet, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import FileDropzone from '../components/FileDropzone';
import KpiCard from '../components/KpiCard';
import RunStatusBadge from '../components/RunStatusBadge';
import { runWorkflow, type WorkflowRunResult } from '../lib/api';

const PIPELINE_STEPS = [
  'Cleaning',
  'Validation',
  'Analytics',
  'Executive Intelligence',
  'Critic Review',
];

export default function UploadPage() {
  const navigate = useNavigate();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState(-1);
  const [result, setResult] = useState<WorkflowRunResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileSelect = (file: File) => {
    setSelectedFile(file);
    setResult(null);
    setError(null);
    setCurrentStep(-1);
  };

  const handleRunWorkflow = async () => {
    if (!selectedFile) return;

    setIsRunning(true);
    setError(null);
    setResult(null);

    // Simulate step progress (since the API is a single call)
    const stepInterval = setInterval(() => {
      setCurrentStep((prev) => {
        if (prev < PIPELINE_STEPS.length - 1) return prev + 1;
        return prev;
      });
    }, 2000);

    try {
      const response = await runWorkflow(selectedFile);

      clearInterval(stepInterval);
      setCurrentStep(PIPELINE_STEPS.length - 1);

      if (response.success && response.data) {
        setResult(response.data);
      } else {
        setError(response.error || 'Workflow failed with an unknown error.');
      }
    } catch (err) {
      clearInterval(stepInterval);
      setError(err instanceof Error ? err.message : 'Failed to connect to the backend.');
    } finally {
      setIsRunning(false);
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h2>Upload & Analyze</h2>
        <p>Upload a transactional sales file to run the AI-powered BI pipeline.</p>
      </div>

      {/* Dropzone */}
      <FileDropzone onFileSelect={handleFileSelect} disabled={isRunning} />

      {/* File Info & Run Button */}
      {selectedFile && (
        <div className="card" style={{ marginTop: 'var(--space-4)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
              <FileSpreadsheet size={20} style={{ color: 'var(--accent-primary)' }} />
              <div>
                <div style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>
                  {selectedFile.name}
                </div>
                <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
                  {formatBytes(selectedFile.size)}
                </div>
              </div>
            </div>
            <button
              className="btn btn-primary"
              onClick={handleRunWorkflow}
              disabled={isRunning}
            >
              {isRunning ? (
                <>
                  <Loader2 size={16} className="spinner" style={{ border: 'none', animation: 'spin 0.8s linear infinite' }} />
                  Running Pipeline…
                </>
              ) : (
                'Run BI Pipeline'
              )}
            </button>
          </div>
        </div>
      )}

      {/* Pipeline Progress */}
      {(isRunning || result) && (
        <div className="card" style={{ marginTop: 'var(--space-4)' }}>
          <div className="card-header">
            <span className="card-title">Pipeline Progress</span>
            {result && <RunStatusBadge status={result.workflow_status} />}
          </div>
          <div className="steps">
            {PIPELINE_STEPS.map((step, i) => {
              let stepState = 'pending';
              if (isRunning) {
                if (i < currentStep) stepState = 'completed';
                else if (i === currentStep) stepState = 'active';
              } else if (result) {
                const status = result.workflow_status;
                if (status === 'success') {
                  stepState = 'completed';
                } else if (status === 'failed_validation') {
                  if (i === 0) stepState = 'completed'; // Cleaning succeeded
                  else if (i === 1) stepState = 'failed';    // Validation failed
                  else stepState = 'pending';                 // Others skipped
                } else {
                  // General failures
                  const hasAnalytics = !!result.analytics_report;
                  const hasExecutive = !!result.executive_report;

                  if (i === 0 || i === 1) stepState = 'completed';
                  else if (i === 2) stepState = hasAnalytics ? 'completed' : 'failed';
                  else if (i === 3) {
                    if (hasExecutive) stepState = 'completed';
                    else if (hasAnalytics) stepState = 'failed';
                    else stepState = 'pending';
                  } else if (i === 4) {
                    if (hasExecutive) stepState = 'failed';
                    else stepState = 'pending';
                  }
                }
              }

              return (
                <div key={step} className={`step ${stepState}`}>
                  <div className="step-indicator">
                    {stepState === 'completed' ? (
                      <CheckCircle2 size={16} />
                    ) : stepState === 'failed' ? (
                      <AlertCircle size={16} />
                    ) : stepState === 'active' ? (
                      <div className="spinner" style={{ width: 16, height: 16 }} />
                    ) : (
                      i + 1
                    )}
                  </div>
                  <span className="step-label">{step}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Validation Issues Panel */}
      {result && result.validation_report && (result.validation_report.errors?.length > 0 || result.validation_report.warnings?.length > 0) && (
        <div className="card" style={{
          marginTop: 'var(--space-4)',
          borderColor: result.validation_report.errors?.length > 0 ? 'rgba(220, 38, 38, 0.2)' : 'rgba(217, 119, 6, 0.2)',
          background: result.validation_report.errors?.length > 0 ? 'rgba(220, 38, 38, 0.02)' : 'rgba(217, 119, 6, 0.02)',
        }}>
          <div className="card-header" style={{ marginBottom: 'var(--space-3)' }}>
            <span className="card-title" style={{ color: result.validation_report.errors?.length > 0 ? 'var(--danger)' : 'var(--warning)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <AlertCircle size={18} />
              Data Validation Report (Quality Score: {result.validation_report.quality_score}%)
            </span>
          </div>
          
          {result.validation_report.errors?.length > 0 && (
            <div style={{ marginBottom: 'var(--space-4)' }}>
              <h4 style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, color: 'var(--danger)', marginBottom: 'var(--space-2)' }}>
                Critical Errors (Halted Pipeline)
              </h4>
              <ul style={{ paddingLeft: 'var(--space-5)', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
                {result.validation_report.errors.map((err: string, i: number) => (
                  <li key={i} style={{ marginBottom: 'var(--space-1)' }}>{err}</li>
                ))}
              </ul>
            </div>
          )}

          {result.validation_report.warnings?.length > 0 && (
            <div>
              <h4 style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, color: 'var(--warning)', marginBottom: 'var(--space-2)' }}>
                Warnings (Non-blocking anomalies)
              </h4>
              <ul style={{ paddingLeft: 'var(--space-5)', fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
                {result.validation_report.warnings.map((warn: string, i: number) => (
                  <li key={i} style={{ marginBottom: 'var(--space-1)' }}>{warn}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Results */}
      {result && result.workflow_status === 'success' && (
        <div style={{ marginTop: 'var(--space-4)' }}>
          <div className="kpi-grid">
            <KpiCard
              label="Health Score"
              value={result.executive_report?.business_health_score as number || '—'}
            />
            <KpiCard
              label="Elapsed Time"
              value={`${result.elapsed_seconds}s`}
            />
            <KpiCard
              label="Status"
              value={result.workflow_status}
            />
            <KpiCard
              label="Critic"
              value={result.critic_report?.approval_status as string || '—'}
            />
          </div>
          <button
            className="btn btn-primary"
            onClick={() => navigate(result.run_id ? `/runs/${result.run_id}` : '/history')}
          >
            View Detailed Analytics & Advice →
          </button>
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="card" style={{
          marginTop: 'var(--space-4)',
          borderColor: 'rgba(248, 113, 113, 0.3)',
          background: 'rgba(248, 113, 113, 0.05)',
        }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: 'var(--space-3)' }}>
            <AlertCircle size={20} style={{ color: 'var(--danger)', flexShrink: 0, marginTop: 2 }} />
            <div>
              <div style={{ fontWeight: 600, color: 'var(--danger)', marginBottom: 'var(--space-1)' }}>
                Pipeline Error
              </div>
              <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
                {error}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
