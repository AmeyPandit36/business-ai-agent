import sys
from pathlib import Path
from sqlalchemy import text

# Ensure backend imports resolve
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.database.connection import get_session

def check_run_timestamps():
    try:
        with get_session() as session:
            # Query runs
            result = session.execute(text("SELECT id, filename, created_at, workflow_status FROM runs ORDER BY created_at DESC;"))
            rows = result.fetchall()
            for row in rows:
                print(f"ID: {row[0]} | File: {row[1]} | Created: {row[2]} | Status: {row[3]}")
    except Exception as e:
        print(f"Failed to query database: {e}")

if __name__ == "__main__":
    check_run_timestamps()
