# 📊 Autonomous Business Intelligence Agent

> **Autonomous AI-powered BI platform for retail businesses.**  
> Simulates business data · Runs multi-agent analysis · Delivers daily intelligence reports.

[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%2B%20Render-009688?style=flat-square)](https://business-ai-agent-api.onrender.com/api/health)
[![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20Vercel-000000?style=flat-square)](https://business-ai-agent.vercel.app)
[![Database](https://img.shields.io/badge/Database-Supabase%20PostgreSQL-3ECF8E?style=flat-square)](https://supabase.com)
[![Automation](https://img.shields.io/badge/Automation-n8n%20Cloud-EA4B71?style=flat-square)](https://n8n.io)

---

## 🏗️ Production Architecture

```mermaid
graph TD
    User["👤 Business Owner"] -->|"HTTPS"| Vercel["React SPA\n(Vercel)"]
    Vercel -->|"REST API"| Render["FastAPI Backend\n(Render)"]

    n8n["n8n Cloud\nScheduler\n09:00 IST daily"] -->|"POST /api/simulator/generate-day"| Render
    n8n -->|"POST /api/workflow/daily-run"| Render

    Render -->|"SQL + Storage"| Supabase["Supabase\nPostgreSQL + Object Storage"]
    Render -->|"AI inference"| Gemini["Google Gemini 2.5 Flash\n(LLM)"]

    Render --> Sim["Business Simulator\n(POS Data Generator)"]
    Render --> Pipeline["LangGraph AI Pipeline"]

    Pipeline --> Clean["Data Cleaning Agent"]
    Pipeline --> Validate["Data Validation Agent"]
    Pipeline --> Analytics["Business Analytics Agent"]
    Pipeline --> Exec["Executive Intelligence Agent\n(Gemini)"]
    Pipeline --> Critic["Critic Agent\n(Gemini)"]

    Exec -->|"PDF Report"| Supabase
    Supabase -->|"Dashboard data"| Vercel

    Vercel --> Dashboard["📊 Dashboard\n(Live KPIs)"]
    Vercel --> Reports["📄 Reports\n(PDF Viewer)"]
    Vercel --> AnalyticsUI["📈 Analytics\n(Charts)"]
    Vercel --> Advisor["🤖 AI Business Advisor\n(Chat)"]

    Sim -->|"Sales, inventory,\nexpenses"| Supabase
    n8n -->|"Execution log"| AutoLog["automation_logs\n(Monitoring)"]
```

---

## ✅ Current Status — Production Ready

| Component | Status | Service |
|---|---|---|
| Business Simulator (POS) | ✅ Live | Render |
| Data Cleaning Agent | ✅ Live | Render |
| Data Validation Agent | ✅ Live | Render |
| Business Analytics Agent | ✅ Live | Render |
| Executive Intelligence (Gemini) | ✅ Live | Render + Gemini API |
| Critic Agent | ✅ Live | Render |
| PDF Report Generation | ✅ Live | Render + Supabase Storage |
| Dashboard UI | ✅ Live | Vercel |
| Reports Viewer | ✅ Live | Vercel |
| Analytics Charts | ✅ Live | Vercel |
| AI Business Advisor | ✅ Live | Vercel + Gemini |
| Daily Automation | ✅ Live | n8n Cloud (09:00 IST) |
| Operational Monitoring | ✅ Live | automation_logs table |

---

## 🚀 Quick Start — Local Development

### Prerequisites

- Python 3.12+
- Node.js 20+
- A Supabase project (free tier works)
- Google Gemini API key

### Backend

```bash
# 1. Clone repository
git clone https://github.com/AmeyPandit36/business-ai-agent.git
cd business-ai-agent

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate   # Windows
source .venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.production.example .env
# Edit .env with your Supabase + Gemini credentials

# 5. Start backend
uvicorn backend.api.server:app --host 0.0.0.0 --port 8000 --reload
# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### Frontend

```bash
cd frontend-react
cp .env.example .env   # already configured for localhost
npm install
npm run dev
# UI at http://localhost:5173
```

### Run Tests

```bash
pytest tests/ -v
# 202 tests — all pass
```

---

## 📂 Project Structure

```
business-ai-agent/
├── backend/
│   ├── agents/                 # AI agent implementations
│   │   ├── data_cleaning_agent.py
│   │   ├── data_validation_agent.py
│   │   ├── business_analytics_agent.py
│   │   ├── executive_intelligence_agent.py
│   │   ├── critic_agent.py
│   │   └── report_agent.py     # PDF generation + Supabase upload
│   ├── api/
│   │   ├── server.py           # FastAPI application
│   │   └── schemas.py          # Pydantic request/response models
│   ├── config/
│   │   └── settings.py         # Environment-based configuration
│   ├── database/
│   │   └── connection.py       # SQLAlchemy engine + session factory
│   ├── models/
│   │   └── tables.py           # ORM models (Run, Sale, AutomationLog, ...)
│   ├── services/
│   │   └── daily_data_service.py  # Supabase data fetch service
│   ├── simulator/              # POS Business Simulator
│   │   ├── business_simulator.py
│   │   ├── sales_generator.py
│   │   ├── customer_generator.py
│   │   └── ...
│   ├── utils/
│   │   └── logging_config.py   # Structured logging + correlation IDs
│   └── workflows/
│       └── business_workflow.py  # LangGraph pipeline orchestration
│
├── frontend-react/             # React + Vite SPA
│   ├── src/
│   │   ├── components/         # UI components
│   │   ├── pages/              # Route pages
│   │   └── lib/                # API client + Supabase client
│   └── vercel.json             # Vercel SPA routing config
│
├── database/
│   └── supabase/               # SQL migrations
│       ├── supabase_001_schema.sql
│       ├── supabase_002_lookup_data.sql
│       ├── supabase_003_views.sql
│       └── supabase_004_automation_logs.sql
│
├── n8n/
│   └── workflow.json           # Production n8n workflow
│
├── docs/                       # Architecture and design docs
├── tests/                      # 202 unit tests
├── Dockerfile                  # Multi-stage production Docker build
├── docker-compose.yml          # Local development only
├── DEPLOYMENT.md               # Step-by-step deployment guide
├── .env.production.example     # Environment variable template
└── requirements.txt
```

---

## 🔑 API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Liveness check |
| `GET` | `/api/system/status` | Full system health |
| `POST` | `/api/simulator/generate-day` | Simulate a business day |
| `POST` | `/api/workflow/daily-run` | Run AI analysis pipeline |
| `GET` | `/api/automation/history` | Execution monitoring history |
| `POST` | `/api/report/generate` | Generate PDF report |
| `GET` | `/docs` | Interactive API documentation |

---

## 🌐 Production URLs

| Service | URL |
|---|---|
| Backend API | `https://business-ai-agent-api.onrender.com` |
| API Docs | `https://business-ai-agent-api.onrender.com/docs` |
| Frontend | `https://business-ai-agent.vercel.app` |
| Health Check | `https://business-ai-agent-api.onrender.com/api/health` |

---

## 📖 Documentation

- [DEPLOYMENT.md](./DEPLOYMENT.md) — Complete deployment guide
- [docs/09_Production_Deployment.md](./docs/09_Production_Deployment.md) — Cloud architecture details
- [docs/04_API_Design.md](./docs/04_API_Design.md) — API specification
- [docs/01_Architecture.md](./docs/01_Architecture.md) — System architecture

---

<p align="center">
  Built with Python · FastAPI · LangGraph · Google Gemini · React · Supabase · n8n
</p>
