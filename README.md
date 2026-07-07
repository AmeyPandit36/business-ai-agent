# 📊 Autonomous Business Intelligence Agent

> **AI-powered business analysis for small retail businesses.**
> Upload your data. Let the agents do the rest.

---

## 🎯 Project Description

The **Autonomous Business Intelligence Agent** is a multi-agent AI system that acts as a virtual Business Analyst for small retail businesses. Business owners upload their data files (CSV or Excel), and the system autonomously:

1. **Understands** the data structure and schema
2. **Cleans** and pre-processes the data
3. **Validates** data quality and integrity
4. **Analyses** business performance and trends
5. **Generates** AI-powered recommendations
6. **Creates** professional PDF reports
7. **Automates** recurring workflows

This is **not a chatbot**. It is an autonomous pipeline of specialised AI agents, each responsible for a specific phase of the analysis workflow.

---

## ✨ Features (Planned)

| Feature | Status |
|---|---|
| File upload (CSV / Excel) | 🟡 Placeholder |
| Automatic schema detection | 🔲 Planned |
| Data cleaning agent | 🔲 Planned |
| Data validation agent | 🔲 Planned |
| Business analysis agent | 🔲 Planned |
| AI recommendations (Gemini) | 🔲 Planned |
| Visualisation generation | 🔲 Planned |
| PDF report generation | 🔲 Planned |
| PostgreSQL persistence | 🟡 Connection ready |
| Workflow automation (n8n) | 🔲 Future |
| LangGraph orchestration | 🔲 Future |

---

## 🏗️ Architecture Overview

```
┌──────────────┐     ┌──────────────────────────────────────────────┐
│   Streamlit  │     │              Backend (Python)                │
│   Frontend   │────▶│                                              │
│              │     │  ┌─────────┐  ┌───────────┐  ┌───────────┐  │
└──────────────┘     │  │ Agents  │  │ Services  │  │    API    │  │
                     │  └────┬────┘  └─────┬─────┘  └─────┬─────┘  │
                     │       │             │              │         │
                     │  ┌────▼─────────────▼──────────────▼─────┐  │
                     │  │           Database (PostgreSQL)        │  │
                     │  └───────────────────────────────────────┘  │
                     │                                              │
                     │  ┌───────────────┐  ┌────────────────────┐  │
                     │  │ Google Gemini │  │   ReportLab (PDF)  │  │
                     │  └───────────────┘  └────────────────────┘  │
                     └──────────────────────────────────────────────┘
```

---

## 📂 Folder Structure

```
business-ai-agent/
│
├── backend/                    # Core application logic
│   ├── agents/                 # Autonomous AI agents
│   ├── api/                    # API endpoints
│   ├── config/                 # Application settings
│   │   └── settings.py         # Centralised configuration
│   ├── database/               # Database layer
│   │   └── connection.py       # PostgreSQL connection
│   ├── models/                 # SQLAlchemy ORM models
│   ├── services/               # Business service layer
│   ├── prompts/                # Gemini prompt templates
│   ├── reports/                # Generated PDF reports
│   ├── workflows/              # n8n workflow definitions
│   ├── uploads/                # Uploaded user files
│   ├── utils/                  # Shared utilities
│   │   └── logging_config.py   # Logging setup
│   └── main.py                 # Backend entry point
│
├── frontend/                   # Streamlit UI
│   └── app.py                  # Main Streamlit application
│
├── data/                       # Data storage
│   ├── raw/                    # Original uploaded files
│   ├── cleaned/                # Processed data
│   └── generated/              # AI-generated outputs
│
├── tests/                      # Test suite
│   ├── test_config.py          # Configuration tests
│   └── ...
│
├── docs/                       # Project documentation
│   ├── 00_Project_Overview.md
│   ├── 01_Architecture.md
│   ├── 02_Database_Design.md
│   ├── 03_Agent_Design.md
│   ├── 04_API_Design.md
│   ├── 05_Workflow.md
│   ├── 06_Roadmap.md
│   ├── 07_Tasks.md
│   ├── 08_Project_Context.md
│   └── CHANGELOG.md
│
├── .env.example                # Environment variable template
├── .gitignore                  # Git ignore rules
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

---

## 🚀 Installation

### Prerequisites

- **Python 3.12+**
- **PostgreSQL 15+**
- **Git**

### Setup

```bash
# 1. Clone the repository
git clone <repository-url>
cd business-ai-agent

# 2. Create a virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your database URL and Gemini API key
```

---

## 📋 Requirements

| Dependency | Purpose |
|---|---|
| `streamlit` | Interactive web frontend |
| `sqlalchemy` | Database ORM |
| `psycopg2-binary` | PostgreSQL driver |
| `python-dotenv` | Environment variable management |
| `pandas` | Data manipulation and analysis |
| `numpy` | Numerical computing |
| `matplotlib` | Chart and visualisation generation |
| `reportlab` | PDF report generation |
| `google-generativeai` | Google Gemini AI integration |
| `openpyxl` | Excel file reading/writing |

---

## ▶️ Running

### Start the Streamlit Frontend

```bash
streamlit run frontend/app.py
```

The app will open at `http://localhost:8501`.

### Run the Backend (Smoke Test)

```bash
python -m backend.main
```

### Run Tests

```bash
pytest tests/ -v
```

---

## 🗺️ Future Roadmap

| Phase | Milestone |
|---|---|
| **Phase 1** | Project foundation, file upload, data preview |
| **Phase 2** | Data cleaning & validation agents |
| **Phase 3** | Business analysis agent with Gemini |
| **Phase 4** | Recommendation engine |
| **Phase 5** | PDF report generation |
| **Phase 6** | Visualisation dashboard |
| **Phase 7** | LangGraph multi-agent orchestration |
| **Phase 8** | n8n workflow automation |
| **Phase 9** | User authentication & multi-tenancy |
| **Phase 10** | Production deployment & monitoring |

---

## 📄 License

This project is proprietary. License terms to be determined.

---

## 🤝 Contributing

This is currently a private project. Contribution guidelines will be added when the repository is opened.

---

<p align="center">
  Built with ❤️ using Python, Streamlit, and Google Gemini
</p>
