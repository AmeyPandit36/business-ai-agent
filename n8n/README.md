# n8n Automation Integration — Sprint 2 Setup Guide

**Sprint 2 Architecture:** n8n is now a **pure orchestrator**. It fires a daily schedule trigger and makes exactly **one HTTP call** to FastAPI. All data fetching, AI pipeline execution, and persistence happens inside FastAPI — zero business logic in n8n.

---

## Architecture Overview

```
n8n Schedule Trigger  (daily @ 06:00 IST)
    ↓
HTTP POST /api/workflow/daily-run
    ↓  (inside FastAPI — n8n never touches this)
    ├── DailyDataService.fetch()   → query Supabase yesterday's sales
    ├── run_business_workflow()    → full LangGraph AI pipeline
    │       ├── DataCleaningAgent
    │       ├── DataValidationAgent
    │       ├── BusinessAnalyticsAgent
    │       ├── ExecutiveIntelligenceAgent
    │       └── CriticAgent
    └── _persist_run_results()     → writes Run + RunKpis to Supabase
    ↓
Response: { run_id, status, health_score, elapsed_seconds, ... }
    ↓
n8n checks success → sends email notification
```

---

## Prerequisites

1. **Python 3.12+** with `requirements.txt` installed.
2. **Node.js v18+** for n8n.
3. **SMTP credentials** configured in `.env` for email notifications.

---

## 1. Configure Environment Variables

```env
# --- Database (Supabase) ---
DATABASE_URL=postgresql://postgres.<project-ref>:<password>@...

# --- API Security ---
N8N_WEBHOOK_SECRET=your_secure_secret_here

# --- Email ---
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-gmail-app-password
SMTP_FROM_EMAIL=your-email@gmail.com
REPORT_RECIPIENT_EMAIL=owner@example.com
```

---

## 2. Start the FastAPI Server

```bash
uvicorn backend.api.server:app --host 0.0.0.0 --port 8000 --reload
```

Verify at [http://localhost:8000/api/health](http://localhost:8000/api/health).

Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 3. Test the Daily Run Endpoint Manually

### Default (yesterday's data):
```bash
curl -X POST http://localhost:8000/api/workflow/daily-run \
  -H "Content-Type: application/json" \
  -H "X-N8N-Secret: your_secure_secret_here" \
  -d "{}"
```

### Specific date backfill:
```bash
curl -X POST http://localhost:8000/api/workflow/daily-run \
  -H "Content-Type: application/json" \
  -H "X-N8N-Secret: your_secure_secret_here" \
  -d '{"target_date": "2026-07-12"}'
```

### Expected success response:
```json
{
  "success": true,
  "data": {
    "run_id": "f4a2c1b0-...",
    "filename": "daily_2026-07-12",
    "workflow_status": "success",
    "business_health_score": 74,
    "quality_score": 96.5,
    "critic_approval": "approved",
    "elapsed_seconds": 18.43,
    "date_range": { "from": "...", "to": "..." },
    "row_count": 67,
    "errors": [],
    "triggered_by": "manual",
    "pipeline_version": "2.0.0"
  }
}
```

---

## 4. Install and Start n8n

```bash
npm install n8n -g
n8n start
```

Open [http://localhost:5678](http://localhost:5678).

---

## 5. Import the Sprint 2 Workflow

1. In n8n, click **Workflows → Add workflow**.
2. Click the **⋮** menu → **Import from File**.
3. Select [`n8n/workflow.json`](./workflow.json).
4. Save.

---

## 6. Configure Workflow Nodes

### Schedule Trigger
- Already set to `0 6 * * *` (06:00 IST daily).
- Change cron expression if a different time is preferred.

### HTTP Request: Daily Run
- URL: `http://localhost:8000/api/workflow/daily-run`
- The `X-N8N-Secret` header uses `$env.N8N_WEBHOOK_SECRET` — set this in n8n's **Settings → Environment Variables**.

### Email Nodes
- Update `fromEmail` and `toEmail` to match your SMTP configuration.
- The success email includes: run_id, health score, quality score, critic approval, row count, elapsed time.
- The failure alert email includes the error message for quick diagnosis.

---

## 7. Workflow Nodes Explained

| Node | Purpose |
|------|---------|
| Schedule Trigger | Fires daily at 06:00 IST |
| HTTP Request: Daily Run | Single POST to FastAPI — all logic runs server-side |
| Check: Run Succeeded? | IF node: routes to success or failure email |
| Send Email: Success Report | Rich HTML email with KPIs and run metadata |
| Send Email: Failure Alert | Alert email with error message |

> **Why only 5 nodes?** Sprint 1 had 7 nodes including file read, PDF conversion, and file write — all business logic that belonged in FastAPI. Sprint 2 moves all of that server-side. n8n orchestrates; FastAPI executes.

---

## 8. CSV Upload (Manual Workflow)

The manual CSV upload path is **unchanged**:

```
POST /api/workflow/run   (multipart/form-data, file=<csv>)
```

This endpoint continues to work exactly as before. Use the React UI upload page to trigger it.

---

## 9. Activate for Scheduled Execution

1. After importing and configuring, click the **Active** toggle in the n8n workflow editor.
2. The schedule will fire at 06:00 IST every morning automatically.
3. Each run creates a new row in the Supabase `runs` table — React displays it automatically via Realtime subscription.
