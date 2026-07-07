# 07 — Tasks

## Current Sprint Tasks

### Sprint 1 — Foundation (Phase 1) ✅

- [x] Create project directory structure
- [x] Set up `requirements.txt`
- [x] Create `.env.example`
- [x] Create `.gitignore`
- [x] Implement `settings.py` (configuration management)
- [x] Implement `connection.py` (database connection placeholder)
- [x] Implement `logging_config.py` (structured logging)
- [x] Implement `main.py` (backend entry point)
- [x] Create all `__init__.py` with proper docstrings
- [x] Build Streamlit `app.py` (sidebar, placeholder pages)
- [x] Create `README.md`
- [x] Create documentation suite (docs/)
- [x] Create initial test file (`test_config.py`)

---

### Sprint 2 — Data Ingestion (Phase 2) ✅

- [x] Implement `FileService` in `backend/services/`
- [x] Add file type validation (CSV, Excel)
- [x] Add file size limits (100 MB)
- [x] Parse uploaded files with Pandas
- [x] Display data preview in Streamlit (Dataset Summary, Datatypes, Head)
- [ ] Create `uploaded_files` database model (deferred per client request)
- [ ] Set up Alembic for migrations (deferred per client request)
- [x] Write tests for file upload and preview services

---

### Sprint 3 — Data Cleaning Agent (Phase 3) ✅

- [x] Define `BaseAgent` abstract class in `backend/agents/`
- [x] Implement `DataCleaningAgent` (deterministic, business-aware retail columns)
- [x] Integrate with Streamlit (Cleaning Report page with original vs clean rows, renames, warnings, download)
- [x] Write unit tests for agent (achieving 100% code coverage)

### Sprint 4 — Business Validation Agent (Phase 4) ✅

- [x] Implement `DataValidationAgent` inheriting from `BaseAgent`
- [x] Enforce 20 retail validation checks (dataset-level and business rules)
- [x] Integrate with Streamlit (Business Validation page showing overall score, errors, warnings, rule tables)
- [x] Write unit tests for validation agent (achieving 100% code coverage)

### Sprint 5 — Business Analytics Engine (Phase 5) ✅

- [x] Implement `BusinessAnalyticsAgent` inheriting from `BaseAgent`
- [x] Compute sales, financial, product, customer, time, and inventory metrics
- [x] Integrate with Streamlit (Business Analytics page showing KPI cards, trend lines, contribution bar charts, tables)
- [x] Write unit tests for analytics agent (achieving 100% code coverage)

### Sprint 6 — Executive Intelligence Agent (Phase 6) ✅

- [x] Implement `ExecutiveIntelligenceAgent` CBO agent inheriting from `BaseAgent`
- [x] Create structured prompt template in `backend/prompts/executive_prompt.txt`
- [x] Integrate with Streamlit (Executive Intelligence page displaying score, opportunities, risks, actions, and focus details)
- [x] Write unit tests mocking Gemini (achieving 100% code coverage)

### Sprint 7 — LangGraph Orchestrator (Phase 7) ✅

- [x] Create orchestrator workflow (`backend/workflows/business_workflow.py`) with standard states, nodes, and router
- [x] Configure linear sequence (Cleaning -> Validation -> Analytics -> Executive CBO -> END)
- [x] Implement routing loop retry once on critical errors, and gracefully halt/fail validation if errors persist
- [x] Integrate with Streamlit (Workflow Execution page showing flowchart, status metrics, elapsed execution time, and step logs)
- [x] Propagate graph outputs to page session states so all tabs populate seamlessly on workflow runs
- [x] Write orchestrator unit tests (`tests/test_business_workflow.py`) achieving 100% code coverage

---

### Sprint 9 — n8n Integration (Phase 9) ✅

- [x] Create FastAPI endpoint `/api/workflow/run` to trigger the multi-agent pipeline
- [x] Create FastAPI endpoint `/api/report/generate` to generate PDFs via ReportAgent
- [x] Create FastAPI endpoint `/api/log/execution` to write run history logs
- [x] Implement API auth validation using configurable `X-N8N-Secret` headers
- [x] Create importable `n8n/workflow.json` with 8 connected nodes
- [x] Create n8n integration guide (`n8n/README.md`)
- [x] Implement FastAPI server unit tests in `tests/test_api_server.py`
- [x] Implement ReportAgent unit tests in `tests/test_report_agent.py`

---

### Backlog

- [ ] Set up Gemini API wrapper service (deferred/unified)
- [ ] PDF report template
- [ ] Visualisation charts
- [ ] Docker setup
- [ ] CI/CD pipeline

---

*Document version: 0.8.0 · Last updated: July 2026*
