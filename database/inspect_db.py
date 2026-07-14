import sys
from pathlib import Path
from sqlalchemy import text

# Ensure backend imports resolve
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.database.connection import get_session

def inspect_db():
    print("Inspecting public schema tables in the database...")
    try:
        with get_session() as session:
            # List tables
            res_tables = session.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE';
            """))
            tables = [r[0] for r in res_tables.fetchall()]
            print(f"Tables in public schema: {tables}")

            # List columns in runs table
            if 'runs' in tables:
                res_columns = session.execute(text("""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_schema = 'public' AND table_name = 'runs';
                """))
                print("\nColumns in 'runs' table:")
                for col in res_columns.fetchall():
                    print(f"  - {col[0]} ({col[1]})")
            else:
                print("\n'runs' table not found!")

            # List views
            res_views = session.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_type = 'VIEW';
            """))
            views = [r[0] for r in res_views.fetchall()]
            print(f"\nViews in public schema: {views}")

    except Exception as e:
        print(f"Failed to inspect database: {e}")

if __name__ == "__main__":
    inspect_db()
