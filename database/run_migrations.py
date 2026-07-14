import sys
from pathlib import Path
from sqlalchemy import text

# Ensure backend imports resolve
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.database.connection import get_session

def run_migrations():
    print("Running migration to add validation_report and cleaning_report columns...")
    try:
        with get_session() as session:
            session.execute(text("ALTER TABLE runs ADD COLUMN IF NOT EXISTS validation_report JSONB;"))
            session.execute(text("ALTER TABLE runs ADD COLUMN IF NOT EXISTS cleaning_report JSONB;"))
            print("Successfully altered runs table!")
    except Exception as e:
        print(f"Migration failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_migrations()
