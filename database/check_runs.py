import sys
from pathlib import Path
from sqlalchemy import text

# Ensure backend imports resolve
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.database.connection import get_session

def check_failed_runs():
    try:
        with get_session() as session:
            # Query runs
            result = session.execute(text("SELECT id, filename, workflow_status, errors, validation_report FROM runs WHERE workflow_status = 'failed_validation' ORDER BY created_at DESC;"))
            rows = result.fetchall()
            print(f"Failed validation runs count: {len(rows)}")
            for row in rows:
                print("================================================================================")
                print(f"ID: {row[0]} | File: {row[1]} | Status: {row[2]}")
                print(f"Errors: {row[3]}")
                print(f"Validation Report: {row[4]}")
    except Exception as e:
        print(f"Failed to query database: {e}")

if __name__ == "__main__":
    check_failed_runs()
