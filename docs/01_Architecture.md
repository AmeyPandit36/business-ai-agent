# 01 — Architecture

## System Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        PRESENTATION LAYER                       │
│                     Streamlit Frontend (app.py)                 │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                        SERVICE LAYER                            │
│     FileService · AnalysisService · ReportService · GeminiSvc   │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                         AGENT LAYER                             │
│  DataCleaner · Validator · Analyst · Recommender · Reporter     │
│                    ↕ Orchestrator (LangGraph)                   │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                      INFRASTRUCTURE LAYER                       │
│   PostgreSQL (SQLAlchemy) · Google Gemini API · File System     │
└─────────────────────────────────────────────────────────────────┘
```

### Design Principles

| Principle | Application |
|---|---|
| **Clean Architecture** | Dependency flows inward — UI → Services → Agents → Infra |
| **SOLID** | Single-responsibility agents, interface segregation, DI |
| **Separation of Concerns** | Each layer has a clear, bounded responsibility |
| **Configuration as Code** | All settings via `.env` and `Settings` dataclass |
| **Fail-Safe Defaults** | Graceful degradation when services are unavailable |

### Layer Responsibilities

#### Presentation Layer (`frontend/`)
- Streamlit-based UI
- Page routing and navigation
- User input collection
- Result display and file download

#### Service Layer (`backend/services/`)
- Orchestrates business workflows
- Mediates between UI and agents
- Handles file I/O and persistence
- Wraps external API calls (Gemini)

#### Agent Layer (`backend/agents/`)
- Autonomous AI agents with defined interfaces
- Each agent: receives input → processes → returns structured output
- Future: LangGraph state machine for multi-agent orchestration

#### Infrastructure Layer (`backend/database/`, `backend/config/`)
- PostgreSQL via SQLAlchemy ORM
- Google Gemini API client
- File system management
- Logging and monitoring

### Data Flow

```
User uploads file
       │
       ▼
  FileService (validate format, save to uploads/)
       │
       ▼
  DataCleaningAgent (handle nulls, types, duplicates)
       │
       ▼
  DataValidationAgent (schema checks, anomaly detection)
       │
       ▼
  AnalysisAgent (statistical analysis, trend detection)
       │
       ▼
  RecommendationAgent (Gemini-powered business advice)
       │
       ▼
  ReportAgent (PDF generation with charts)
       │
       ▼
  User downloads report
```

### Technology Mapping

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | Python 3.12+ |
| Database | PostgreSQL + SQLAlchemy |
| AI | Google Gemini (`google-generativeai`) |
| Data Processing | Pandas, NumPy |
| Visualisation | Matplotlib |
| Reports | ReportLab |
| Configuration | python-dotenv |
| Workflow Automation | n8n (future) |
| Agent Orchestration | LangGraph (future) |

---

*Document version: 0.1.0 · Last updated: July 2026*
