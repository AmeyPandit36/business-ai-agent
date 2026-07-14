#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
db_executor.py
==============
Runs the full database reset and rebuild sequence:
  1. supabase_000_reset.sql
  2. supabase_001_schema.sql
  3. supabase_002_lookup_data.sql
  4. seed_database.py (via subprocess)
  5. supabase_003_views.sql
  6. Row count verification
"""
import sys
import io
import subprocess
from pathlib import Path

# Force UTF-8 stdout to avoid cp1252 issues on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ── Resolve project root ───────────────────────────────────────────────────────
_PROJECT_ROOT = Path(__file__).resolve().parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import psycopg2
from backend.config.settings import settings

# ── Setup ─────────────────────────────────────────────────────────────────────
SUPABASE_DIR = _PROJECT_ROOT / "database" / "supabase"

db_url = settings.DATABASE_URL
if not db_url:
    print("ERROR: DATABASE_URL is not set. Check your .env file.")
    sys.exit(1)

if db_url.startswith("postgresql+psycopg2://"):
    db_url = db_url.replace("postgresql+psycopg2://", "postgresql://", 1)

db_host = db_url.split("@")[-1] if "@" in db_url else db_url
print(f"[DB] Target database: {db_host}")


def run_sql_file(conn, filepath: Path, label: str):
    """Execute a SQL file against the connected database."""
    print(f"\n{'='*60}")
    print(f">>  {label}")
    print(f"    File: {filepath.name}")
    print(f"{'='*60}")
    sql = filepath.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
    print(f"[OK] {label} -- DONE")


def verify_row_counts(conn):
    """Print row counts for all major tables."""
    tables = [
        "categories", "brands", "products", "customers",
        "employees", "suppliers", "inventory", "sales",
        "sale_items", "purchases", "expenses", "runs", "run_kpis",
    ]
    print(f"\n{'='*60}")
    print("ROW COUNT VERIFICATION")
    print(f"{'='*60}")
    print(f"  {'Table':<20} {'Row Count':>12}")
    print(f"  {'-'*20} {'-'*12}")
    total = 0
    any_empty = False
    with conn.cursor() as cur:
        for table in tables:
            try:
                cur.execute(f"SELECT COUNT(*) FROM public.{table};")
                count = cur.fetchone()[0]
                total += count
                status = "WARN" if count == 0 else " OK "
                if count == 0:
                    any_empty = True
                print(f"  [{status}] {table:<18} {count:>12,}")
            except Exception as e:
                print(f"  [ERR] {table:<18} ERROR: {e}")
    print(f"  {'='*34}")
    print(f"  {'TOTAL':<20} {total:>12,}")
    if any_empty:
        print("\n  [WARNING] Some tables have zero rows.")
    print()


# ── Main sequence ─────────────────────────────────────────────────────────────
try:
    print("\nConnecting to Supabase...")
    conn = psycopg2.connect(db_url)
    conn.autocommit = False
    print("[OK] Connection established.\n")

    # Step 1: Reset
    run_sql_file(
        conn,
        SUPABASE_DIR / "supabase_000_reset.sql",
        "STEP 1 -- Reset: Drop all public schema objects"
    )

    # Step 2: Base Schema
    run_sql_file(
        conn,
        SUPABASE_DIR / "supabase_001_schema.sql",
        "STEP 2 -- Schema: Create all tables, indexes, RLS policies"
    )

    # Step 3: Lookup Data
    run_sql_file(
        conn,
        SUPABASE_DIR / "supabase_002_lookup_data.sql",
        "STEP 3 -- Lookup: Insert categories and brands"
    )

    conn.close()
    print("\n[DB] Connection closed before seeder (seeder opens its own connection).")

    # Step 4/5: Seed Database
    print(f"\n{'='*60}")
    print(">> STEP 4/5 -- Seed: Running seed_database.py")
    print(f"{'='*60}")
    result = subprocess.run(
        [sys.executable, "database/seed_database.py"],
        cwd=str(_PROJECT_ROOT),
    )
    if result.returncode != 0:
        print(f"[ERROR] Seeder exited with code {result.returncode}")
        sys.exit(result.returncode)
    print("[OK] Seeder -- DONE")

    # Step 6: Views
    print("\nRe-connecting for views and verification...")
    conn = psycopg2.connect(db_url)
    conn.autocommit = False

    run_sql_file(
        conn,
        SUPABASE_DIR / "supabase_003_views.sql",
        "STEP 6 -- Views: Create all analytical views"
    )

    # Step 7: Row Counts
    verify_row_counts(conn)
    conn.close()

    print("[DONE] All steps completed successfully. Database is ready.")
    print("       Next: Verify FastAPI backend:")
    print("         uvicorn backend.api.server:app --host 0.0.0.0 --port 8000 --reload\n")

except psycopg2.Error as e:
    print(f"\n[ERROR] Database error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"\n[ERROR] Unexpected error: {e}")
    sys.exit(1)
