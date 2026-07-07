# CHANGELOG

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.8.0] — 2026-07-06

### Added

- **n8n Automation Integration** (`backend/api/server.py`, `backend/api/schemas.py`):
  - Implemented a complete FastAPI server exposing four endpoints (`/api/health`, `/api/workflow/run`, `/api/report/generate`, `/api/log/execution`) to serve as the integration layer with n8n.
  - Added header-based shared-secret authorization (`X-N8N-Secret`) for securing API access.
  - Encapsulated PDF generation logic in the newly created `ReportAgent` (`backend/agents/report_agent.py`).
  - Added JSON logging of execution runs in `execution_log.jsonl`.
- **n8n Workflow Artifacts** (`n8n/workflow.json`, `n8n/README.md`):
  - Created a complete importable 8-node n8n workflow template.
  - Authored a comprehensive n8n setup and deployment guide.
- **Tests** (`tests/test_api_server.py`, `tests/test_report_agent.py`):
  - Developed full unit test suites for FastAPI server and ReportAgent, resolving frozen Settings dataclass mocking via `object.__setattr__` bypasses.

## [0.7.0] — 2026-07-06

### Added

- **LangGraph Multi-Agent Orchestrator** (`backend/workflows/business_workflow.py`):
  - Declares pipeline-wide `WorkflowState` (uploaded_data, cleaned_data, validation_report, analytics_report, executive_report, workflow_status, errors, filename, retry_count, current_step, completed_steps).
  - Orchestrates sequential agent node execution (Cleaning -> Validation -> Analytics -> Executive Intelligence).
  - Configures a robust conditional router routing validation outputs: repeats cleaning node retry loop once on critical validation failures, halts pipeline on repeated validation checks, and proceeds to analytics on passing validation metrics.
  - Exposes single high-level endpoint `run_business_workflow` for orchestrating the multi-agent pipeline.
- **Streamlit page — Workflow Execution** (`frontend/app.py`):
  - Integrates **🔄 Workflow Execution** tab page allowing users to execute the unified LangGraph.
  - Displays interactive Mermaid workflow graphs and real-time execution statistics (Elapsed execution time, Workflow status, Current node).
  - Lists successfully completed execution node items.
  - Automatically propagates LangGraph outputs to separate app pages (Cleaning, Validation, Analytics, and CBO tabs), linking the tabs.
- **Tests** (`tests/test_business_workflow.py`) — 13 unit tests checking successful orchestration pipelines, validation retry paths, halts on repeated validation failures, node exceptions, and failed agent outcomes, achieving 100% test coverage.

---

## [0.6.0] — 2026-07-06

### Added

- **ExecutiveIntelligenceAgent** (`backend/agents/executive_intelligence_agent.py`) — Chief Business Officer agent:
  - Leverages Gemini API (e.g., `gemini-1.5-flash`) via structured JSON output configurations.
  - Receives only computed `BusinessAnalyticsReport` dictionaries, keeping the AI reasoning independent of raw Excel datasets or direct metrics calculation.
  - Compiles standard `ExecutiveReport` structures containing Business Health Score, Executive Summary, Revenue Analysis, Profit Analysis, Inventory Analysis, Customer Analysis, Growth Opportunities, Business Risks, Prioritized Actions list, Estimated Business Impact, Weekly Focus, Monthly Focus, and Confidence Score.
  - Gracefully cleans code fences from output and parses JSON content defensively.
- **Prompt Template** (`backend/prompts/executive_prompt.txt`) — Implements structured Chief Business Officer system prompt requesting deterministic format guidelines and strategic insight points.
- **Streamlit page — Executive Intelligence** (`frontend/app.py`):
  - Created **🧠 Executive Intelligence** dashboard menu page.
  - Displays color-coded Business Health Score badges and Confidence Score.
  - Showcases Executive Summary and dedicated expandable sections for Revenue, Profit, Inventory, and Customer portfolio analyses.
  - Highlights Weekly Focus, Monthly Focus, opportunities, risks, priority recommended actions, and business impact summaries.
- **Tests** (`tests/test_executive_intelligence_agent.py`) — 16 unit tests mocking Gemini execution responses. Evaluates JSON decoding errors, API exception fallbacks, missing config key scenarios, and prompt read-file failures, achieving 100% test coverage.

---

## [0.5.0] — 2026-07-06

### Added

- **BusinessAnalyticsAgent** (`backend/agents/business_analytics_agent.py`) — Business analytics calculator:
  - Performs deterministic sales, products, customers, financial, time-series, and inventory aggregates.
  - Computes basic sales metrics (total revenue, total transactions count, average transaction value, average selling price).
  - Computes product metrics (top selling products, worst selling products, product revenue contributions).
  - Computes customer metrics (customer counts, repeat customer figures, top customer spends).
  - Evaluates inventory metrics (total stock assets value, low stock warnings, overstock highlights).
  - Performs financial profit calculations (total sales, total cost, gross profit margin percentages).
  - Groups sales trends by daily, weekly, and monthly periods, computing month-over-month growth rates and daily slopes.
  - Compiles standard `BusinessAnalyticsReport` dataclass objects.
- **Streamlit page — Business Analytics** (`frontend/app.py`):
  - Created **📊 Business Analytics** navigation layout.
  - Showcases KPI metric cards mapping total revenue, transaction counts, ATV, ASP, costs, gross profit, and margin percentages.
  - Renders line charts mapping monthly sales trends, and bar charts mapping product revenues.
  - Features dataframes summarizing monthly sales totals, top products, worst products, top customers, and detailed time analysis.
- **Tests** (`tests/test_business_analytics_agent.py`) — 16 unit tests inspecting validation flows, calculations, fallbacks, and trend detections, achieving 100% test coverage.

---

## [0.4.0] — 2026-07-06

### Added

- **DataValidationAgent** (`backend/agents/data_validation_agent.py`) — Professional business validation:
  - Enforces 20 retail validation checks after the cleaning phase.
  - Implements dataset-level checks (empty dataframe, duplicate headers, missing business concepts, duplicate invoice anomalies).
  - Checks pricing parameters (negative unit price, zero selling rate, extremely high price points, cost > selling price logic).
  - Validates sold quantity boundaries (negative limits, transaction lines > 10,000).
  - Checks date timelines (chronological consistency, NaT instances, date span range checks > 10 years, historical stamps older than year 2000).
  - Audits revenue registers (negative amount, zero income rows).
  - Evaluates tax percentages (GST rate verification within 0% to 30%).
  - Identifies negative inventory counts.
  - Flags missing attributes (blank customer designations, missing supplier indicators).
  - Compiles structured `ValidationReport` with overall data quality score (0-100), errors list, warnings list, passed rules list, and failed rules detail.
- **Streamlit page — Business Validation** (`frontend/app.py`):
  - Shield page layout integrated with sidebar navigation options.
  - Color-coded quality score badge (Green/Orange/Red) with verbal status indicator.
  - Interactive rule metrics cards (rules checked, passed count, failures, errors count, warnings count).
  - Expandable panels for errors list, warnings detail, failed rules tables, and passed rules lists.
- **Tests** (`tests/test_data_validation_agent.py`) — 18 tests evaluating all validation rules, achieving 100% test coverage.

---

## [0.3.0] — 2026-07-06

### Added

- **BaseAgent** (`backend/agents/base_agent.py`) — Core agent interfaces:
  - `AgentInput` & `AgentOutput` frozen slots dataclasses for structured messaging.
  - `BaseAgent` abstract class for multi-agent architecture consistency.
- **DataCleaningAgent** (`backend/agents/data_cleaning_agent.py`) — Business-aware retail cleaning:
  - Column name standardisation to snake_case.
  - Automatic retail concept mapping for `Invoice`, `Product`, `Customer`, `Supplier`, `Price`, `Quantity`, `GST`, `Date`, `Amount` with variation support.
  - Text trimming, whitespace stripping, and Title Case normalization.
  - Obvious numeric column parsing (strips currency symbols/commas, parses floats, replaces NaNs/invalid inputs with `0.0` with warnings).
  - Date parsing to standard `datetime64` (unparseable values coerced to `NaT`).
  - Constraint violations logging (negative pricing/GST/qty, future-dated timestamps).
  - Cleaning report outputs (re-namings, values handled, conversions, invalid elements, warnings).
- **Streamlit page — Cleaning Report** (`frontend/app.py`):
  - Dashboard counts and navigation integration.
  - Visual metrics for row counts (original vs clean), duplicates, and dropped rows.
  - Expandable tables showing mapped concepts, datatype updates, null/invalid details.
  - Aggregated list of warning highlights.
  - Download cleaned CSV button.
- **Tests** (`tests/test_data_cleaning_agent.py`) — 27 tests hitting all logical paths and edge cases, achieving 100% test coverage.

---

## [0.2.0] — 2026-07-06

### Added

- **FileService** (`backend/services/file_service.py`) — Complete file upload service with:
  - `validate_file()` — Extension whitelist (`.csv`, `.xlsx`, `.xls`) and 100 MB size limit.
  - `save_file()` — Timestamp-prefixed disk persistence (bytes and stream modes).
  - `get_file_metadata()` — Returns immutable `FileMetadata` dataclass.
  - `FileService.upload()` — Orchestrates validate → save → metadata in one call.
  - `FileService.list_uploads()` — Lists all files in the upload directory.
  - Custom exceptions: `FileExtensionError`, `FileSizeError`, `FileSaveError`.
- **Streamlit Upload Page** — Upgraded from placeholder to functional:
  - Multi-file upload support (CSV, XLSX, XLS).
  - Per-file validation with detailed error messages.
  - Metadata table (filename, type, size, timestamp, status).
  - Session-state upload history with collapsible view.
  - Dashboard now shows dynamic file count.
- **Tests** (`tests/test_file_service.py`) — 22 unit tests covering validation, saving, metadata, formatting, and integration.

### Changed

- Updated `backend/services/__init__.py` to export `FileService`, `FileMetadata`, `FileValidationError`.
- Bumped sidebar version to v0.2.0.

---

## [0.1.0] — 2026-07-06

### Added

- **Project structure** — Complete folder hierarchy with all packages and modules.
- **Configuration** — `Settings` dataclass with environment variable loading via `python-dotenv`.
- **Database** — PostgreSQL connection placeholder with SQLAlchemy engine, session factory, and health check.
- **Logging** — Structured logging configuration with console and file handlers.
- **Frontend** — Streamlit application with sidebar navigation and 7 placeholder pages:
  - Dashboard, Upload Data, Data Preview, AI Analysis, Visualisations, Reports, Settings.
- **Backend entry point** — `main.py` with bootstrap and health check functions.
- **Documentation suite:**
  - `00_Project_Overview.md` — Problem, solution, target users
  - `01_Architecture.md` — Layered architecture, data flow
  - `02_Database_Design.md` — Planned table schemas and ER diagram
  - `03_Agent_Design.md` — Agent interface and 6 planned agents
  - `04_API_Design.md` — Planned endpoints and response format
  - `05_Workflow.md` — Pipeline flow, states, error recovery
  - `06_Roadmap.md` — 11-phase development roadmap
  - `07_Tasks.md` — Sprint task tracking
  - `08_Project_Context.md` — Full project context for developers
- **Dependencies** — `requirements.txt` with all core packages.
- **Environment** — `.env.example` template.
- **Git** — `.gitignore` for Python, IDEs, OS files, data directories.
- **Tests** — Initial `test_config.py` with settings smoke tests.

### Notes

- No business logic implemented — this is the project foundation.
- No database tables created — only the connection layer.
- No AI agents implemented — only the package structure and documentation.
