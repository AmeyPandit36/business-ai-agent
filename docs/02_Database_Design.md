# 02 — Database Design

## PostgreSQL Schema Design

### Overview

The database stores metadata about uploaded files, analysis runs, agent execution logs, and generated reports. Raw data files are stored on the file system; the database holds references and structured results.

### Planned Tables

> **Note:** Tables are not yet implemented. This document serves as the design specification.

---

### `uploaded_files`

Tracks every file uploaded by a user.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, default gen | Unique file identifier |
| `filename` | VARCHAR(255) | NOT NULL | Original file name |
| `file_path` | TEXT | NOT NULL | Server-side storage path |
| `file_type` | VARCHAR(10) | NOT NULL | `csv`, `xlsx`, `xls` |
| `file_size_bytes` | BIGINT | NOT NULL | File size in bytes |
| `row_count` | INTEGER | NULL | Number of rows (after parsing) |
| `column_count` | INTEGER | NULL | Number of columns |
| `uploaded_at` | TIMESTAMP | NOT NULL, default NOW | Upload timestamp |
| `status` | VARCHAR(20) | NOT NULL, default 'pending' | `pending`, `processing`, `completed`, `failed` |

---

### `analysis_runs`

Tracks each autonomous analysis pipeline execution.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Unique run identifier |
| `file_id` | UUID | FK → uploaded_files | Associated file |
| `started_at` | TIMESTAMP | NOT NULL | Pipeline start time |
| `completed_at` | TIMESTAMP | NULL | Pipeline completion time |
| `status` | VARCHAR(20) | NOT NULL | `running`, `completed`, `failed` |
| `summary` | TEXT | NULL | AI-generated analysis summary |

---

### `agent_logs`

Records individual agent executions within an analysis run.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Unique log identifier |
| `run_id` | UUID | FK → analysis_runs | Parent analysis run |
| `agent_name` | VARCHAR(50) | NOT NULL | Agent identifier |
| `started_at` | TIMESTAMP | NOT NULL | Agent start time |
| `completed_at` | TIMESTAMP | NULL | Agent completion time |
| `status` | VARCHAR(20) | NOT NULL | `running`, `success`, `failed` |
| `input_summary` | TEXT | NULL | Description of input data |
| `output_summary` | TEXT | NULL | Description of output/results |
| `error_message` | TEXT | NULL | Error details if failed |

---

### `reports`

Tracks generated PDF reports.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | Unique report identifier |
| `run_id` | UUID | FK → analysis_runs | Associated analysis run |
| `file_path` | TEXT | NOT NULL | Path to generated PDF |
| `generated_at` | TIMESTAMP | NOT NULL | Generation timestamp |
| `page_count` | INTEGER | NULL | Number of PDF pages |

---

### Entity Relationship Diagram

```
uploaded_files  1 ──── * analysis_runs
                              │
                        1 ──── * agent_logs
                              │
                        1 ──── 1 reports
```

### Indexing Strategy

- Primary keys on all `id` columns (UUID)
- Foreign key indexes on `file_id`, `run_id`
- Index on `uploaded_files.uploaded_at` for chronological queries
- Index on `analysis_runs.status` for pipeline monitoring

### Migration Strategy

- **Tool:** Alembic (to be configured)
- **Approach:** Version-controlled migrations, never auto-generate in production
- **Naming:** `YYYY_MM_DD_description.py`

---

*Document version: 0.1.0 · Last updated: July 2026*
