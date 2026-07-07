# 06 — Roadmap

## Development Roadmap

### Phase 1 — Foundation ✅ (Current)

**Goal:** Professional project scaffolding and infrastructure.

- [x] Project folder structure
- [x] Configuration management (`settings.py`, `.env`)
- [x] Database connection placeholder (PostgreSQL + SQLAlchemy)
- [x] Logging configuration
- [x] Streamlit frontend skeleton (sidebar, placeholder pages)
- [x] Documentation suite
- [x] Requirements and dependency management
- [x] Git setup (`.gitignore`)

---

### Phase 2 — Data Ingestion

**Goal:** Upload, parse, and preview business data files.

- [ ] File upload service (CSV/Excel validation, storage)
- [ ] Data parsing with Pandas (auto-detect schema)
- [ ] Data preview page in Streamlit (table, column info, stats)
- [ ] Database models (`uploaded_files` table)
- [ ] Alembic migration setup

---

### Phase 3 — Data Cleaning Agent

**Goal:** Autonomous data cleaning pipeline.

- [ ] `BaseAgent` abstract class
- [ ] `DataCleaningAgent` implementation
- [ ] Null handling strategies
- [ ] Type detection and conversion
- [ ] Duplicate removal
- [ ] Cleaning report generation
- [ ] Unit tests for cleaning operations

---

### Phase 4 — Data Validation Agent

**Goal:** Rule-based data quality validation.

- [ ] `DataValidationAgent` implementation
- [ ] Configurable validation rules
- [ ] Data quality score calculation
- [ ] Validation report with pass/fail per rule
- [ ] Integration with cleaning pipeline

---

### Phase 5 — Analysis Agent

**Goal:** Statistical and business analysis.

- [ ] `AnalysisAgent` implementation
- [ ] Descriptive statistics computation
- [ ] Trend detection (time series)
- [ ] Product/category performance ranking
- [ ] Gemini integration for natural-language insights

---

### Phase 6 — Recommendation Agent

**Goal:** AI-generated business advice.

- [ ] `RecommendationAgent` implementation
- [ ] Gemini prompt engineering for retail context
- [ ] Structured recommendation output
- [ ] Confidence scoring
- [ ] Recommendation display in Streamlit

---

### Phase 7 — Report Generation

**Goal:** Professional PDF reports.

- [ ] `ReportAgent` implementation
- [ ] ReportLab PDF template
- [ ] Chart embedding (Matplotlib → PDF)
- [ ] Executive summary (Gemini)
- [ ] Report download from Streamlit

---

### Phase 8 — Visualisation Dashboard

**Goal:** Interactive charts in Streamlit.

- [ ] Revenue trend charts
- [ ] Product performance charts
- [ ] Expense breakdown charts
- [ ] Seasonal pattern visualisation
- [ ] Chart export functionality

---

### Phase 9 — Agent Orchestration (LangGraph)

**Goal:** Multi-agent coordination with state management.

- [ ] LangGraph integration
- [ ] State machine for pipeline stages
- [ ] Retry and error handling logic
- [ ] Pipeline monitoring dashboard
- [ ] Agent execution logging

---

### Phase 10 — Workflow Automation (n8n)

**Goal:** Automated recurring workflows.

- [ ] n8n connection setup
- [ ] Scheduled analysis workflows
- [ ] Email notification workflows
- [ ] Webhook triggers
- [ ] Slack integration

---

### Phase 11 — Production Hardening

**Goal:** Production-ready deployment.

- [ ] User authentication (JWT)
- [ ] Role-based access control
- [ ] Rate limiting
- [ ] Comprehensive error handling
- [ ] Performance optimisation
- [ ] Docker containerisation
- [ ] CI/CD pipeline
- [ ] Monitoring and alerting

---

*Document version: 0.1.0 · Last updated: July 2026*
