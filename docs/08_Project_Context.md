# 08 — Project Context

## Full Project Context for AI Assistants & Developers

> This document provides comprehensive context for anyone (human or AI) working on this project. Read this first.

---

## Project Objective

Build an **Autonomous Business Intelligence Agent** — a multi-agent AI application that serves as a virtual Business Analyst for small retail businesses.

The system autonomously processes uploaded business data (CSV/Excel) through a pipeline of specialised AI agents that clean, validate, analyse, and generate actionable recommendations with professional PDF reports.

**This is NOT a chatbot.** It is an autonomous pipeline that runs end-to-end after a single user action (file upload).

---

## Target Users

| User Type | Context | Technical Level |
|---|---|---|
| **Small retail shop owners** | 1–50 employees, sell physical products, track sales/inventory in spreadsheets | Basic — can use a web browser |
| **Freelance bookkeepers** | Manage financial data for multiple small business clients | Intermediate — comfortable with Excel |
| **Startup founders** | Need quick business health assessments from their data | Intermediate — technically inclined |

### User Expectations
- Upload a file and get results — no technical configuration
- Clear, jargon-free recommendations
- Downloadable PDF reports they can share with partners/accountants
- Works on a standard laptop browser

---

## Tech Stack

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| **Frontend** | Streamlit | 1.36+ | Interactive web UI |
| **Language** | Python | 3.12+ | Core application language |
| **Database** | PostgreSQL | 15+ | Persistent data storage |
| **ORM** | SQLAlchemy | 2.0+ | Database abstraction |
| **AI** | Google Gemini | latest | LLM for insights & recommendations |
| **Data** | Pandas | 2.2+ | Data manipulation |
| **Data** | NumPy | 1.26+ | Numerical computing |
| **Visualisation** | Matplotlib | 3.9+ | Chart generation |
| **Reports** | ReportLab | 4.2+ | PDF generation |
| **Config** | python-dotenv | 1.0+ | Environment management |
| **Orchestration** | LangGraph | — | Multi-agent coordination (future) |
| **Automation** | n8n | — | Workflow automation (future) |

---

## Architecture

### Layered Architecture

```
Presentation  →  Service  →  Agent  →  Infrastructure
(Streamlit)     (Python)   (AI/Logic)  (DB, APIs, FS)
```

### Key Architectural Decisions

1. **Clean Architecture** — Dependencies point inward. The UI depends on services, services depend on agents, agents depend on infrastructure. Never the reverse.

2. **Agent-Per-Task** — Each agent has one responsibility. No god-agents.

3. **Structured I/O** — All agents use `AgentInput`/`AgentOutput` dataclasses. No free-form data passing.

4. **Configuration Centralisation** — All config in `Settings` dataclass, loaded from `.env`. No `os.getenv()` calls scattered in code.

5. **Database as Record** — The database stores metadata and results, not raw data files. Files stay on the filesystem.

---

## Coding Principles

### SOLID Principles

- **S** — Single Responsibility: Each module/class does one thing
- **O** — Open/Closed: Agents extend `BaseAgent` without modifying it
- **L** — Liskov Substitution: Any agent is interchangeable via the base interface
- **I** — Interface Segregation: Small, focused interfaces
- **D** — Dependency Inversion: High-level modules don't depend on low-level details

### Code Standards

| Standard | Rule |
|---|---|
| **Type hints** | All function signatures must have type annotations |
| **Docstrings** | All public functions, classes, and modules |
| **Naming** | `snake_case` for functions/variables, `PascalCase` for classes |
| **Imports** | `from __future__ import annotations` in all modules |
| **Constants** | `UPPER_SNAKE_CASE`, defined at module level |
| **Error handling** | Explicit exception types, never bare `except:` |
| **Comments** | Explain *why*, not *what* — code should be self-documenting |
| **No duplication** | DRY — extract shared logic into utils |
| **No magic numbers** | All constants named and documented |

### Testing Standards

- Unit tests in `tests/` using `pytest`
- Test file naming: `test_<module>.py`
- Minimum coverage target: 80% (enforced in CI, future)
- Test data stored in `tests/fixtures/`

---

## Future Roadmap

| Phase | Description | Status |
|---|---|---|
| 1 | Project foundation & scaffolding | ✅ Complete |
| 2 | Data ingestion (upload, parse, preview) | 🔲 Next |
| 3 | Data cleaning agent | 🔲 Planned |
| 4 | Data validation agent | 🔲 Planned |
| 5 | Analysis agent + Gemini integration | 🔲 Planned |
| 6 | Recommendation agent | 🔲 Planned |
| 7 | PDF report generation | 🔲 Planned |
| 8 | Visualisation dashboard | 🔲 Planned |
| 9 | LangGraph orchestration | 🔲 Future |
| 10 | n8n workflow automation | 🔲 Future |
| 11 | Production hardening & deployment | 🔲 Future |

---

## Current Sprint

**Sprint 1 — Foundation** (✅ Complete)

All scaffolding, configuration, database connection, logging, Streamlit skeleton, and documentation have been created. The project is ready for Phase 2 development.

**Sprint 2 — Data Ingestion** (Next)

Focus: Implement file upload, parsing, and data preview functionality.

Key deliverables:
- `FileService` with CSV/Excel validation
- Pandas-based data parsing and schema detection
- Streamlit data preview page (interactive table)
- `uploaded_files` database model
- Alembic migration infrastructure

---

*Document version: 0.1.0 · Last updated: July 2026*
