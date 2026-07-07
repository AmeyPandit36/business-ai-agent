# 03 — Agent Design

## Multi-Agent Architecture

### Design Philosophy

Each agent is a **single-responsibility autonomous unit** that:
- Receives structured input
- Performs one well-defined task
- Returns structured output
- Logs its execution for auditability

Agents do **not** call each other directly. An **Orchestrator** manages the pipeline sequence and data flow between agents.

### Agent Interface (Base Class)

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

@dataclass
class AgentInput:
    """Standardised input envelope for all agents."""
    data: Any
    metadata: dict[str, Any]

@dataclass
class AgentOutput:
    """Standardised output envelope for all agents."""
    data: Any
    metadata: dict[str, Any]
    status: str          # "success" | "failed"
    errors: list[str]

class BaseAgent(ABC):
    """Abstract base class for all autonomous agents."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable agent identifier."""
        ...

    @abstractmethod
    async def execute(self, input: AgentInput) -> AgentOutput:
        """Run the agent's primary task."""
        ...

    @abstractmethod
    async def validate_input(self, input: AgentInput) -> bool:
        """Verify that the input meets the agent's requirements."""
        ...
```

### Planned Agents

---

#### 1. DataCleaningAgent

| Property | Value |
|---|---|
| **Purpose** | Clean raw data — handle nulls, fix types, remove duplicates |
| **Input** | Raw pandas DataFrame |
| **Output** | Cleaned DataFrame + cleaning report |
| **AI Usage** | Optional — Gemini for ambiguous type inference |

**Cleaning Operations:**
- Remove fully empty rows and columns
- Standardise column names (lowercase, underscores)
- Detect and convert data types
- Handle missing values (strategy per column type)
- Remove exact duplicate rows
- Trim whitespace from string columns

---

#### 2. DataValidationAgent

| Property | Value |
|---|---|
| **Purpose** | Validate data quality and flag anomalies |
| **Input** | Cleaned DataFrame |
| **Output** | Validation report (pass/fail per rule, quality score) |
| **AI Usage** | None — rule-based |

**Validation Rules:**
- Column completeness thresholds
- Value range checks (numeric columns)
- Date format consistency
- Categorical value frequency (flag rare values)
- Cross-column consistency rules

---

#### 3. AnalysisAgent

| Property | Value |
|---|---|
| **Purpose** | Perform statistical and business analysis |
| **Input** | Validated DataFrame |
| **Output** | Analysis results (metrics, trends, segments) |
| **AI Usage** | Gemini for natural-language insight generation |

**Analysis Types:**
- Descriptive statistics (mean, median, std, quartiles)
- Revenue and margin trends
- Top/bottom product performance
- Seasonal patterns
- Customer segmentation (if applicable)

---

#### 4. RecommendationAgent

| Property | Value |
|---|---|
| **Purpose** | Generate actionable business recommendations |
| **Input** | Analysis results |
| **Output** | Prioritised list of recommendations |
| **AI Usage** | Core — Gemini generates recommendations from analysis context |

**Recommendation Categories:**
- Revenue growth opportunities
- Cost reduction strategies
- Inventory optimisation
- Pricing adjustments
- Operational improvements

---

#### 5. ReportAgent

| Property | Value |
|---|---|
| **Purpose** | Generate a professional PDF report |
| **Input** | All upstream outputs (cleaning, validation, analysis, recommendations) |
| **Output** | PDF file path |
| **AI Usage** | Gemini for executive summary generation |

**Report Sections:**
- Executive summary
- Data quality overview
- Key metrics and KPIs
- Charts and visualisations
- Detailed analysis
- Recommendations

---

#### 6. OrchestratorAgent (Future — LangGraph)

| Property | Value |
|---|---|
| **Purpose** | Coordinate the multi-agent pipeline |
| **Input** | Uploaded file reference |
| **Output** | Final report + all intermediate results |
| **AI Usage** | LangGraph state machine |

**Orchestration Flow:**

```
START → DataCleaning → DataValidation → Analysis → Recommendations → Report → END
              │              │              │              │
              ▼              ▼              ▼              ▼
          (retry/fail)  (retry/fail)   (retry/fail)   (retry/fail)
```

### Error Handling Strategy

- Each agent catches its own exceptions
- Failed agents return `AgentOutput(status="failed", errors=[...])`
- Orchestrator decides: retry, skip, or abort pipeline
- All failures are logged to `agent_logs` table

---

*Document version: 0.1.0 · Last updated: July 2026*
