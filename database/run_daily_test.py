import requests
import json
import sys
from pathlib import Path

# Load settings to get webhook secret if configured
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# Let's inspect .env for webhook secret
webhook_secret = None
try:
    with open(_PROJECT_ROOT / ".env", "r") as f:
        for line in f:
            if line.startswith("N8N_WEBHOOK_SECRET="):
                webhook_secret = line.split("=", 1)[1].strip().strip('"').strip("'")
except Exception:
    pass

headers = {"Content-Type": "application/json"}
if webhook_secret:
    headers["X-N8N-Secret"] = webhook_secret
    print(f"Using X-N8N-Secret header from .env: {webhook_secret}")

# We will run for a specific target_date to make it deterministic (e.g. yesterday: 2026-07-12)
url = "http://localhost:8000/api/workflow/daily-run"
payload = {
    "target_date": "2026-07-12",
    "min_rows": 10
}

print(f"Triggering daily-run pipeline via POST {url}...")
try:
    response = requests.post(url, headers=headers, json=payload, timeout=120)
    print(f"Status Code: {response.status_code}")
    print("Response JSON:")
    print(json.dumps(response.json(), indent=2))
except Exception as e:
    print(f"Error calling endpoint: {e}")
