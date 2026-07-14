const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const WEBHOOK_SECRET = import.meta.env.VITE_N8N_WEBHOOK_SECRET || '';

export interface APIResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp: string;
}

export interface WorkflowRunResult {
  filename: string;
  workflow_status: string;
  validation_report?: Record<string, any>;
  analytics_report?: Record<string, unknown>;
  executive_report?: Record<string, unknown>;
  critic_report?: Record<string, unknown>;
  errors: string[];
  elapsed_seconds: number;
  run_id?: string;
}

export interface ReportGenerateResult {
  report_filename: string;
  report_path: string;
  pdf_base64: string;
  storage_url?: string;
  size_bytes: number;
}

/**
 * Trigger the full multi-agent workflow pipeline via file upload.
 */
export async function runWorkflow(file: File): Promise<APIResponse<WorkflowRunResult>> {
  const formData = new FormData();
  formData.append('file', file);

  const headers: Record<string, string> = {};
  if (WEBHOOK_SECRET) {
    headers['X-N8N-Secret'] = WEBHOOK_SECRET;
  }

  const res = await fetch(`${API_BASE}/api/workflow/run`, {
    method: 'POST',
    headers,
    body: formData,
  });

  return res.json();
}

/**
 * Generate a PDF executive report from workflow results.
 */
export async function generateReport(
  filename: string,
  executiveReport: Record<string, unknown>,
  analyticsReport?: Record<string, unknown>
): Promise<APIResponse<ReportGenerateResult>> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (WEBHOOK_SECRET) {
    headers['X-N8N-Secret'] = WEBHOOK_SECRET;
  }

  const res = await fetch(`${API_BASE}/api/report/generate`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      filename,
      executive_report: executiveReport,
      analytics_report: analyticsReport,
    }),
  });

  return res.json();
}


/**
 * Health check for the FastAPI backend.
 */
export async function healthCheck(): Promise<APIResponse> {
  const res = await fetch(`${API_BASE}/api/health`);
  return res.json();
}

export interface RunChatResponse {
  answer: string;
}

/**
 * Ask Gemini a question about the run diagnostics.
 */
export async function runChat(
  runId: string,
  question: string,
  history: Array<{ role: string; content: string }> = []
): Promise<APIResponse<RunChatResponse>> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (WEBHOOK_SECRET) {
    headers['X-N8N-Secret'] = WEBHOOK_SECRET;
  }

  const res = await fetch(`${API_BASE}/api/runs/${runId}/chat`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ question, history }),
  });

  return res.json();
}

