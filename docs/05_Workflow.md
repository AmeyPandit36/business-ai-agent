# 05 — Workflow

## Data Processing Workflow

### End-to-End Pipeline

```
┌─────────────┐
│  User opens  │
│  Streamlit   │
└──────┬──────┘
       │
       ▼
┌──────────────┐     ┌──────────────┐
│ Upload File  │────▶│ FileService  │
│ (CSV/Excel)  │     │  • Validate  │
└──────────────┘     │  • Save      │
                     │  • Parse     │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ DataCleaning │
                     │    Agent     │
                     │  • Nulls     │
                     │  • Types     │
                     │  • Dupes     │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │   Validation │
                     │    Agent     │
                     │  • Rules     │
                     │  • Quality   │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  Analysis    │
                     │    Agent     │
                     │  • Stats     │
                     │  • Trends    │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ Recommend.   │
                     │    Agent     │
                     │  • Gemini    │
                     │  • Advice    │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │   Report     │
                     │    Agent     │
                     │  • PDF       │
                     │  • Charts    │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  User views  │
                     │  & downloads │
                     │   report     │
                     └──────────────┘
```

### Workflow States

Each analysis run transitions through these states:

```
PENDING → CLEANING → VALIDATING → ANALYSING → RECOMMENDING → REPORTING → COMPLETED
   │          │           │            │             │             │
   └──────────┴───────────┴────────────┴─────────────┴─────────────┘
                                   │
                                FAILED
```

### Error Recovery

| Scenario | Recovery Strategy |
|---|---|
| Agent timeout | Retry up to 3 times with exponential backoff |
| Gemini API error | Queue for retry, continue with cached response if available |
| Data parsing error | Mark file as failed, notify user with specific error |
| Database unavailable | Log to file, retry connection on next request |

### Future: n8n Integration

Planned n8n workflows for automation:

1. **Scheduled Analysis** — Auto-run analysis on new uploads
2. **Email Reports** — Send PDF reports to configured recipients
3. **Webhook Triggers** — Trigger analysis from external systems
4. **Slack Notifications** — Alert on pipeline completion or failure

---

*Document version: 0.1.0 · Last updated: July 2026*
