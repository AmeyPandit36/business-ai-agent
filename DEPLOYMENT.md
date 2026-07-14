# Deployment Guide — Autonomous Business Intelligence Agent

> **Production Stack**: GitHub → Render (Backend) · Vercel (Frontend) · Supabase (DB + Storage) · n8n Cloud (Scheduler)

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Deployment Order](#deployment-order)
3. [Step 1 — Push to GitHub](#step-1--push-to-github)
4. [Step 2 — Deploy Backend to Render](#step-2--deploy-backend-to-render)
5. [Step 3 — Deploy Frontend to Vercel](#step-3--deploy-frontend-to-vercel)
6. [Step 4 — Configure Supabase Storage](#step-4--configure-supabase-storage)
7. [Step 5 — Import Workflow to n8n Cloud](#step-5--import-workflow-to-n8n-cloud)
8. [Environment Variables Checklist](#environment-variables-checklist)
9. [End-to-End Verification](#end-to-end-verification)
10. [Rollback Procedure](#rollback-procedure)
11. [Troubleshooting](#troubleshooting)

---

## Architecture Overview

```
User Browser
     │
     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    Vercel (Frontend CDN)                            │
│           React SPA — business-ai-agent.vercel.app                 │
└───────────────────────────┬─────────────────────────────────────────┘
                            │ HTTPS API calls
                            ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  Render (Backend API)                               │
│      FastAPI + Uvicorn — business-ai-agent-api.onrender.com        │
│                                                                     │
│   ┌───────────────────────────┐  ┌───────────────────────────┐     │
│   │   Business Simulator      │  │   LangGraph AI Pipeline   │     │
│   │   (POS data generator)    │  │   (Multi-agent analysis)  │     │
│   └──────────┬────────────────┘  └──────────┬────────────────┘     │
└──────────────┼────────────────────────────────┼────────────────────┘
               │                                │
               ▼                                ▼
┌──────────────────────────────┐   ┌────────────────────────────────┐
│   Supabase                   │   │   Google Gemini API            │
│   PostgreSQL + Storage       │   │   (AI inference)               │
│   (lcepensntisxxcufuxcp)     │   └────────────────────────────────┘
└──────────────────────────────┘
               ▲
               │ HTTP POST (scheduled)
┌──────────────┴───────────────┐
│   n8n Cloud                  │
│   Daily 09:00 IST schedule   │
│   Simulator → Pipeline → Log │
└──────────────────────────────┘
```

---

## Deployment Order

**Execute in this exact sequence:**

1. Push latest code to GitHub  
2. Deploy Backend to Render  
3. Verify `/api/health`, `/api/system/status`, `/docs`  
4. Deploy Frontend to Vercel  
5. Verify Dashboard, Reports, Analytics, Advisor  
6. Configure Supabase Storage  
7. Import workflow into n8n Cloud  
8. Replace localhost URLs with Render URL  
9. Execute workflow manually  
10. Verify end-to-end data flow  
11. Enable automatic daily schedule  

---

## Step 1 — Push to GitHub

```bash
# From project root
git add .
git commit -m "Phase 7: Production deployment configuration"
git push origin main
```

**Repository**: https://github.com/AmeyPandit36/business-ai-agent

---

## Step 2 — Deploy Backend to Render

### 2.1 Create Web Service

1. Go to https://dashboard.render.com
2. Click **New → Web Service**
3. Connect GitHub → select `AmeyPandit36/business-ai-agent`
4. Configure:
   - **Name**: `business-ai-agent-api`
   - **Region**: `Singapore (Southeast Asia)` *(closest to IST)*
   - **Runtime**: `Docker`
   - **Dockerfile Path**: `./Dockerfile`
   - **Instance Type**: `Starter` (512 MB RAM, upgradeable)

### 2.2 Set Environment Variables

In Render Dashboard → Environment → Environment Variables, set **every** variable from the checklist below.

### 2.3 Verify Deployment

After first deploy completes (≈ 5–10 min):

```bash
# Health check
curl https://business-ai-agent-api.onrender.com/api/health

# System status
curl https://business-ai-agent-api.onrender.com/api/system/status

# Interactive API docs
open https://business-ai-agent-api.onrender.com/docs
```

Expected health response:
```json
{"success": true, "data": {"status": "ok", "environment": "production"}}
```

### 2.4 Render Service Settings

| Setting | Value |
|---|---|
| Auto-Deploy | Enabled (deploys on every push to `main`) |
| Health Check Path | `/api/health` |
| Start Command | `uvicorn backend.api.server:app --host 0.0.0.0 --port 8000` |

---

## Step 3 — Deploy Frontend to Vercel

### 3.1 Import Project

1. Go to https://vercel.com/new
2. **Import Git Repository** → select `AmeyPandit36/business-ai-agent`
3. Configure:
   - **Project Name**: `business-ai-agent`
   - **Framework Preset**: `Vite`
   - **Root Directory**: `frontend-react`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`

### 3.2 Set Environment Variables

In Vercel Dashboard → Project → Settings → Environment Variables:

| Variable | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://business-ai-agent-api.onrender.com` |
| `VITE_SUPABASE_URL` | `https://lcepensntisxxcufuxcp.supabase.co` |
| `VITE_SUPABASE_ANON_KEY` | *(from Supabase Dashboard → Settings → API)* |
| `VITE_N8N_WEBHOOK_SECRET` | *(same as `N8N_WEBHOOK_SECRET` on Render)* |

### 3.3 Verify Deployment

1. Open the Vercel URL (e.g. `https://business-ai-agent.vercel.app`)
2. Dashboard should load with real data
3. Reports page should show recent runs
4. AI Business Advisor should respond

---

## Step 4 — Configure Supabase Storage

### 4.1 Run Automation Logs Migration

1. Go to Supabase Dashboard → SQL Editor
2. Paste the contents of `database/supabase/supabase_004_automation_logs.sql`
3. Click **Run**
4. Verify the `automation_logs` table appears in Table Editor

### 4.2 Verify Reports Bucket

1. Go to Supabase Dashboard → Storage
2. Confirm bucket named `reports` exists
3. If not: **New Bucket** → Name: `reports` → **Private**

---

## Step 5 — Import Workflow to n8n Cloud

### 5.1 Import Workflow File

1. Go to https://app.n8n.cloud
2. **Workflows → New Workflow → Import from JSON**
3. Upload `n8n/workflow.json`

### 5.2 Set n8n Variables

In n8n Cloud → **Settings → Variables**, add:

| Variable | Value |
|---|---|
| `BACKEND_URL` | `https://business-ai-agent-api.onrender.com` |
| `N8N_WEBHOOK_SECRET` | *(same strong secret set on Render)* |

### 5.3 Manual Test Execution

Before activating the schedule:

1. Open the workflow in n8n
2. Click **Test Workflow** (top right)
3. Watch each node execute: Trigger → Simulator → Pipeline → Log
4. Check Render logs for activity
5. Check `GET /api/automation/history` for the new log entry

### 5.4 Activate Schedule

Once manual test passes:
1. Toggle the workflow **Active** (top right switch)
2. Schedule fires daily at **09:00 IST**

---

## Environment Variables Checklist

### Render (Backend)

| Variable | Required | Notes |
|---|---|---|
| `DATABASE_URL` | ✅ | Supabase Transaction Pooler URL (port 6543) |
| `SUPABASE_URL` | ✅ | `https://[project].supabase.co` |
| `SUPABASE_ANON_KEY` | ✅ | From Supabase API settings |
| `SUPABASE_SERVICE_ROLE_KEY` | ✅ | From Supabase API settings — keep secret |
| `GEMINI_API_KEY` | ✅ | From Google AI Studio |
| `APP_ENV` | ✅ | `production` |
| `LOG_LEVEL` | ✅ | `INFO` |
| `N8N_WEBHOOK_SECRET` | ✅ | Strong random string (32+ chars) |
| `API_HOST` | Optional | `0.0.0.0` (Render sets this automatically) |
| `API_PORT` | Optional | `8000` (Render maps to port 443 via proxy) |

### Vercel (Frontend)

| Variable | Required | Notes |
|---|---|---|
| `VITE_API_BASE_URL` | ✅ | `https://business-ai-agent-api.onrender.com` |
| `VITE_SUPABASE_URL` | ✅ | Same Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | ✅ | Anon key (safe for frontend) |
| `VITE_N8N_WEBHOOK_SECRET` | ✅ | Same secret as Render |

---

## End-to-End Verification

After all services are deployed and n8n manual test has run:

### Backend Health

```bash
# 1. Liveness
curl https://business-ai-agent-api.onrender.com/api/health

# 2. Detailed system status
curl https://business-ai-agent-api.onrender.com/api/system/status

# 3. Automation history (should show the test run)
curl https://business-ai-agent-api.onrender.com/api/automation/history?limit=5
```

### Database Verification

In Supabase Table Editor:
- `sales` table: new rows for the simulated business day
- `runs` table: a new successful run record
- `automation_logs` table: entry for the n8n test execution

### Frontend Verification

| Page | Verification |
|---|---|
| Dashboard | Latest KPIs match the new run |
| Reports | New executive report appears |
| Analytics | Charts include the new business day |
| AI Advisor | Responds using the latest run's data |

### Automation History API

```bash
curl "https://business-ai-agent-api.onrender.com/api/automation/history?limit=10"
# Should return JSON with simulator_status, pipeline_status, duration_seconds
```

---

## Rollback Procedure

### Backend (Render)
1. Go to Render Dashboard → `business-ai-agent-api`
2. **Deploys** tab → find the last good deploy
3. Click **Rollback to this deploy**

### Frontend (Vercel)
1. Go to Vercel Dashboard → `business-ai-agent`
2. **Deployments** tab → find the last good deployment
3. Click the `...` menu → **Promote to Production**

### Database
- The `automation_logs` table can be dropped safely (non-critical, monitoring only)
- Never drop `runs`, `sales`, `sale_items`, or other operational tables in production

---

## Troubleshooting

### Render: Container fails to start

**Symptom**: Deploy succeeds but service shows "Service Unavailable"  
**Check**:
1. Render Dashboard → Logs — look for startup errors
2. Verify `DATABASE_URL` is correct (Transaction Pooler, port 6543, not Direct Connection)
3. Verify `GEMINI_API_KEY` is set

### Vercel: Blank page / API 404s

**Symptom**: Frontend loads but all API calls return 404 or CORS errors  
**Check**:
1. `VITE_API_BASE_URL` must NOT have a trailing slash
2. Render service must be running (check `/api/health`)
3. Verify CORS origins in `create_app()` include the Vercel domain

### n8n: Workflow times out

**Symptom**: Step 2 (AI Pipeline) times out after 5 minutes  
**Check**:
1. The HTTP Request timeout is set to 300,000 ms (5 min) — increase if needed
2. Render Starter plan may be slow on cold start — upgrade to Standard if needed
3. Check Render logs for pipeline errors

### Supabase: Connection refused

**Symptom**: `psycopg2.OperationalError: connection refused`  
**Check**:
1. Use the **Transaction Pooler** connection string (port 6543), not Direct (port 5432)
2. Render instances cannot reach Supabase Direct from some regions

### automation_logs table missing

**Symptom**: `GET /api/automation/history` returns 500 with "no such table"  
**Fix**: Run `database/supabase/supabase_004_automation_logs.sql` in Supabase SQL Editor

---

## Common Issues at Each Stage

| Stage | Issue | Fix |
|---|---|---|
| Render deploy | `ModuleNotFoundError: psycopg2` | Already in requirements.txt — rebuild Docker |
| Render deploy | `No module named 'supabase'` | Check requirements.txt includes supabase |
| Vercel build | TypeScript errors | Run `npm run build` locally first |
| n8n import | Variables not found | Add `BACKEND_URL` and `N8N_WEBHOOK_SECRET` in n8n Variables |
| n8n execution | 403 Forbidden | `N8N_WEBHOOK_SECRET` mismatch between n8n and Render |
| n8n execution | Simulator returns 422 | Backend updated — re-deploy Render |
