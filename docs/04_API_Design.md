# 04 — API Design

## Internal API Layer

### Overview

The API layer mediates between the Streamlit frontend and the backend services. In the initial phase, this is implemented as direct Python function calls. In future phases, it may be exposed as a REST API (FastAPI) for external integrations.

### Endpoint Design (Planned)

---

#### File Management

| Endpoint | Method | Description |
|---|---|---|
| `/api/files/upload` | POST | Upload a CSV/Excel file |
| `/api/files/list` | GET | List all uploaded files |
| `/api/files/{id}` | GET | Get file metadata |
| `/api/files/{id}/preview` | GET | Preview first N rows |
| `/api/files/{id}` | DELETE | Delete an uploaded file |

---

#### Analysis Pipeline

| Endpoint | Method | Description |
|---|---|---|
| `/api/analysis/run` | POST | Trigger analysis on a file |
| `/api/analysis/{id}/status` | GET | Check pipeline status |
| `/api/analysis/{id}/results` | GET | Retrieve analysis results |
| `/api/analysis/list` | GET | List all analysis runs |

---

#### Reports

| Endpoint | Method | Description |
|---|---|---|
| `/api/reports/{id}` | GET | Download a generated report |
| `/api/reports/list` | GET | List all reports |

---

#### System

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | GET | System health check |
| `/api/config/status` | GET | Configuration validation |

### Response Format

All API responses will follow a consistent envelope:

```json
{
    "success": true,
    "data": { ... },
    "error": null,
    "timestamp": "2026-07-06T12:00:00Z"
}
```

Error responses:

```json
{
    "success": false,
    "data": null,
    "error": {
        "code": "FILE_NOT_FOUND",
        "message": "The requested file does not exist.",
        "details": {}
    },
    "timestamp": "2026-07-06T12:00:00Z"
}
```

### Authentication

- **Streamlit Local Application**: No authentication (single-user local mode).
- **FastAPI / n8n Automation API**: Header-based shared-secret webhook security. Calls to mutating endpoints must include the `X-N8N-Secret` HTTP header matching the `N8N_WEBHOOK_SECRET` environment variable.

---

## External n8n Integration API (FastAPI)

Implemented in Sprint 9 for n8n workflow integration.

### Endpoints

---

#### System

##### GET `/api/health`
Liveness check endpoint. Does not require authentication.
- **Response**:
  ```json
  {
    "success": true,
    "data": {
      "status": "ok",
      "environment": "development",
      "version": "0.8.0",
      "server": "Autonomous BI Agent — n8n Integration API"
    },
    "error": null,
    "timestamp": "2026-07-06T12:00:00Z"
  }
  ```

---

#### Pipeline

##### POST `/api/workflow/run`
Trigger the full multi-agent pipeline on an uploaded file sent as a base64 encoded string.
- **Headers**:
  - `X-N8N-Secret`: `<webhook_secret>`
- **Request Body**:
  ```json
  {
    "filename": "test_sales.csv",
    "file_base64": "<base64_encoded_contents>"
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "data": {
      "filename": "test_sales.csv",
      "workflow_status": "success",
      "analytics_report": { ... },
      "executive_report": { ... },
      "critic_report": { ... },
      "errors": [],
      "elapsed_seconds": 12.34
    },
    "error": null,
    "timestamp": "2026-07-06T12:00:00Z"
  }
  ```

---

#### Reports

##### POST `/api/report/generate`
Generates a PDF from the Executive Report.
- **Headers**:
  - `X-N8N-Secret`: `<webhook_secret>`
- **Request Body**:
  ```json
  {
    "filename": "test_sales.csv",
    "executive_report": { ... },
    "analytics_report": { ... }
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "data": {
      "report_filename": "20260706_180000_test_sales_executive_report.pdf",
      "report_path": "backend/reports/20260706_180000_test_sales_executive_report.pdf",
      "pdf_base64": "<base64_encoded_pdf>",
      "size_bytes": 124560
    },
    "error": null,
    "timestamp": "2026-07-06T12:00:00Z"
  }
  ```

---

#### System Logs

##### POST `/api/log/execution`
Logs execution run history metadata to a local JSON log file.
- **Headers**:
  - `X-N8N-Secret`: `<webhook_secret>`
- **Request Body**:
  ```json
  {
    "filename": "test_sales.csv",
    "workflow_status": "success",
    "executive_health_score": 85,
    "critic_approval": "approved",
    "report_filename": "20260706_180000_test_sales_executive_report.pdf",
    "errors": []
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "data": {
      "log_file": "backend/reports/execution_log.jsonl",
      "entry_id": "uuid-v4-string",
      "recorded_at": "2026-07-06T18:00:00Z"
    },
    "error": null,
    "timestamp": "2026-07-06T12:00:00Z"
  }
  ```

---

*Document version: 0.8.0 · Last updated: July 2026*
