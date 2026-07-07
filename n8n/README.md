# n8n Automation Integration Setup Guide

This guide describes how to run and automate the Autonomous Business Intelligence Agent pipeline using n8n.

---

## Prerequisites

Before starting, ensure you have:
1. **Python 3.12+** installed and requirements installed.
2. **Node.js** (v18+) installed to run n8n locally.
3. An active **SMTP Mail Server** (e.g., Gmail App Password) to send report PDFs.

---

## 1. Configure Environment Variables

Open `.env` (copy from `.env.example` if it doesn't exist) and configure the following parameters:

```env
# --- Web Server (n8n integration) ---
API_HOST=0.0.0.0
API_PORT=8000
N8N_WEBHOOK_SECRET=your_secure_webhook_secret_here

# --- Email Notification (SMTP) ---
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-gmail-app-password
SMTP_FROM_EMAIL=your-email@gmail.com
REPORT_RECIPIENT_EMAIL=owner-email@example.com
```

> [!WARNING]
> Keep `N8N_WEBHOOK_SECRET` secure. It prevents unauthorized parties from calling your backend endpoints and executing workflows.

---

## 2. Start the FastAPI Server

Launch the integration API server by running the following command in the `business-ai-agent` directory:

```bash
uvicorn backend.api.server:app --host 0.0.0.0 --port 8000 --reload
```

You can verify the server is running by opening a web browser and navigating to [http://localhost:8000/api/health](http://localhost:8000/api/health). You should see:
```json
{"success":true,"data":{"status":"ok","environment":"development","version":"0.8.0","server":"Autonomous BI Agent — n8n Integration API"}}
```

The interactive API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).

---

## 3. Install and Start n8n

If you do not have n8n installed, install it globally using npm:

```bash
npm install n8n -g
```

Start the local n8n instance:

```bash
n8n start
```

Open the n8n console in your browser (usually at [http://localhost:5678](http://localhost:5678)).

---

## 4. Import the n8n Workflow

1. In the n8n console, click **Workflows** in the sidebar.
2. Click **Add workflow** (top right) or open an existing one.
3. Click the three dots menu (top right) and select **Import from File**.
4. Select the [workflow.json](file:///c:/Users/Amey%20Ravindra%20Pandit/OneDrive/Pictures/%E6%96%87%E6%A1%A3/Notes/Autonomous%20BI%20Agent/business-ai-agent/n8n/workflow.json) file in this directory.
5. Save the workflow.

---

## 5. Configure the Workflow Nodes

Double-click on each of the following nodes to customize their parameters:

1. **Read CSV File**
   - Update the `File Path` parameter to point to the absolute path of your retail sales dataset (e.g. `c:/absolute/path/to/test_sales.csv`).

2. **HTTP Request: Run Workflow**
   - Under Headers, set the value of `X-N8N-Secret` to match the `N8N_WEBHOOK_SECRET` defined in your `.env` file.
   - If the FastAPI server is running on a port other than `8000` or a different host, update the URL.

3. **HTTP Request: Generate PDF**
   - Ensure the `X-N8N-Secret` header matches your configured secret.

4. **Write PDF File**
   - Stores the generated report PDF to disk. The path is retrieved dynamically from the API response. You can modify this selector if you prefer a static folder.

5. **Send Email**
   - Configure SMTP credentials or select your email service.
   - Set `To Email` to the business owner's email address.

6. **HTTP Request: Log Execution**
   - Updates the execution log on the backend. Ensure `X-N8N-Secret` matches.

---

## Workflow Execution Steps

Below is the detailed list of nodes in the automated workflow pipeline:

```
[When clicking 'Execute Workflow']
             │
             ▼
      [Read CSV File]        ◄ Reads spreadsheet binary from disk
             │
             ▼
 [HTTP Request: Run Workflow] ◄ Sends CSV to FastAPI → LangGraph Workflow
             │
             ▼
[HTTP Request: Generate PDF] ◄ Converts Executive Intelligence Report to PDF
             │
             ▼
  [Convert Base64 to PDF]    ◄ Re-encodes base64 response to binary file
             │
             ▼
     [Write PDF File]        ◄ Stores PDF file to reports/ directory
             │
             ▼
       [Send Email]          ◄ Sends email attaching the PDF to the business owner
             │
             ▼
 [HTTP Request: Log Execution]◄ Logs metadata to execution_log.jsonl on the server
```
