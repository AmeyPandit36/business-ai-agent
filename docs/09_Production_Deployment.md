# Production Cloud Deployment Guide

This document outlines the hosting target architecture, configuration settings, and deployment procedures for the production release of the Autonomous Business Intelligence Agent.

## Hosting Architecture & Cloud Targets

The application is split into four decoupled cloud services:

```
┌────────────────────────────────┐       ┌────────────────────────────────┐
│      Vercel (Frontend)         │ ◄───► │      Render (Backend API)      │
│  React App (Tailored Dark UI)  │       │     FastAPI Python Server      │
└────────────────────────────────┘       └──────────────┬─────────────────┘
                                                        │
                                                        ▼
┌────────────────────────────────┐       ┌────────────────────────────────┐
│          n8n Cloud             │ ◄─────┤      Supabase (DB & Storage)   │
│   Automation Orchestrator      │       │     PostgreSQL + PDF Bucket    │
└────────────────────────────────┘       └────────────────────────────────┘
```

1. **Backend API**: **Render** (Web Service)
   - Runs the FastAPI Docker container.
   - Automatically handles SSL/TLS termination.
   - Automatically processes Docker builds using the multi-stage `Dockerfile`.
2. **Frontend UI**: **Vercel**
   - Hosts the React Single Page Application (SPA).
   - Deploys static build outputs with Global CDN.
3. **Database & Object Storage**: **Supabase**
   - **Database**: PostgreSQL with row-level security (RLS) configured.
   - **Storage**: Private `reports` bucket for storing generated PDFs.
4. **Orchestrator**: **n8n Cloud**
   - Handles Cron triggers and emails. Calls FastAPI API.

---

## 1. Supabase (Database & Storage) Setup

1. **Create a Production Project** on Supabase.
2. **Run Schema Migrations**:
   - Apply migrations using your migration tool or directly run the scripts inside `database/` (`02_lookup_data.sql`, `03_create_views.sql`, `seed_database.py`).
3. **Configure Storage Bucket**:
   - Go to **Supabase Dashboard → Storage → Create New Bucket**.
   - Name the bucket `reports`.
   - Set it to **Private** (reports contain sensitive customer/financial details).
4. **Obtain Keys**:
   - Note the connection string under **Settings → Database → Connection string → Transaction Pooler** (port `6543`).
   - Copy the service role API key under **Settings → API → service_role**. This key is required for Render backend configuration to bypass RLS for run persistence and file uploads.

---

## 2. Render (Backend API) Deployment

1. **Create a Render Web Service**:
   - Connect your GitHub repository.
   - Select the `business-ai-agent` repository.
2. **Configure Build & Run**:
   - **Runtime**: `Docker` (Render automatically detects the root `Dockerfile`).
   - **Instance Type**: `Starter` (or higher, since ReportLab and pandas require sufficient memory).
3. **Environment Variables**:
   Configure the following variables in the Render dashboard:
   - `DATABASE_URL`: Your Supabase PostgreSQL Transaction Pooler URL (with password).
   - `SUPABASE_URL`: Your production Supabase URL.
   - `SUPABASE_SERVICE_ROLE_KEY`: Your Supabase service_role key.
   - `GEMINI_API_KEY`: Production Google Gemini API key.
   - `APP_ENV`: `production`
   - `LOG_LEVEL`: `INFO`
   - `N8N_WEBHOOK_SECRET`: A secure random password (must match the secret stored in n8n headers).
   - `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `REPORT_RECIPIENT_EMAIL`: Configured production SMTP credentials.

---

## 3. Vercel (Frontend UI) Deployment

1. **Import Project** on Vercel Dashboard.
2. **Build Settings**:
   - **Framework Preset**: `Vite` (or custom React CLI setup).
   - **Root Directory**: `frontend-react`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
3. **Environment Variables**:
   - `VITE_API_URL`: Set to the Render backend service domain (e.g. `https://business-bi-backend.onrender.com`).

---

## 4. n8n Cloud (Orchestration) Configuration

1. **Import Workflow**:
   - Import `n8n/workflow.json` into n8n Cloud.
2. **Configure API Webhook Credentials**:
   - Set the `X-N8N-Secret` header in the HTTP Request node to match the `N8N_WEBHOOK_SECRET` environment variable configured on Render.
   - Change the HTTP Request node URL target to your Render domain: `https://[render-backend]/api/workflow/daily-run`.
3. **Activate**:
   - Activate the daily scheduler. The trigger will now run daily at 06:00 IST, query Supabase via Render, execute the LangGraph pipeline, update database run history, save the deterministic PDF report, and send a summary email to the business owner.
