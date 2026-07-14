import sys
from pathlib import Path
from sqlalchemy import text
import json

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.database.connection import get_session

def check_run(run_id: str):
    print(f"=== CHECKING RUN: {run_id} ===")
    try:
        with get_session() as session:
            # Query the runs table
            query_run = text("""
                SELECT 
                    id, 
                    filename, 
                    created_at, 
                    workflow_status, 
                    business_health_score,
                    quality_score, 
                    critic_approval,
                    elapsed_seconds,
                    errors,
                    cleaning_report,
                    validation_report,
                    analytics_report,
                    executive_report,
                    critic_report
                FROM runs 
                WHERE id = :run_id
            """)
            run_row = session.execute(query_run, {"run_id": run_id}).fetchone()
            if not run_row:
                print("Error: Run not found in the database!")
                return
            
            # Unpack the fields
            (rid, fn, cat, ws, bhs, qs, ca, es, errs, cleaning_rep, val_rep, anal_rep, exec_rep, crit_rep) = run_row
            
            print(f"1. RUN METADATA:")
            print(f"   ID: {rid}")
            print(f"   Filename: {fn}")
            print(f"   Created At: {cat}")
            print(f"   Workflow Status: {ws}")
            print(f"   Business Health Score: {bhs}")
            print(f"   Quality Score: {qs}")
            print(f"   Critic Approval: {ca}")
            print(f"   Elapsed Seconds: {es}")
            print(f"   Errors: {errs}")
            print()
            
            print(f"2. CLEANING REPORT (Stored):")
            print(json.dumps(cleaning_rep, indent=2))
            print()
            
            print(f"3. VALIDATION REPORT (Stored):")
            print(json.dumps(val_rep, indent=2))
            print()
            
            print(f"4. ANALYTICS REPORT (Stored):")
            # Limit printing to avoid flooding if it is huge, or show structural keys and a preview
            if anal_rep:
                print(f"   Keys: {list(anal_rep.keys())}")
                if "kpis" in anal_rep:
                    print("   KPIs structure in analytics_report:")
                    print(json.dumps(anal_rep["kpis"], indent=2))
            else:
                print("   None")
            print()
            
            print(f"5. EXECUTIVE REPORT & RECOMMENDATIONS (Stored):")
            if exec_rep:
                print(f"   Keys: {list(exec_rep.keys())}")
                # Recommendations are typically in the executive report
                if "recommendations" in exec_rep:
                    print("   Recommendations in executive_report:")
                    print(json.dumps(exec_rep["recommendations"], indent=2))
                else:
                    print("   No 'recommendations' key found directly in executive_report keys. Showing executive_report content:")
                    print(json.dumps(exec_rep, indent=2))
            else:
                print("   None")
            print()
            
            print(f"6. CRITIC REPORT (Stored):")
            print(json.dumps(crit_rep, indent=2))
            print()
            
            print(f"7. RUN KPIs (Stored in run_kpis table):")
            query_kpis = text("""
                SELECT kpi_name, kpi_value 
                FROM run_kpis 
                WHERE run_id = :run_id
                ORDER BY kpi_name
            """)
            kpi_rows = session.execute(query_kpis, {"run_id": run_id}).fetchall()
            if kpi_rows:
                for kpi in kpi_rows:
                    print(f"   - {kpi[0]}: {kpi[1]}")
            else:
                print("   No KPI records found in run_kpis table.")
                
    except Exception as e:
        print(f"Failed to query database: {e}")

if __name__ == "__main__":
    import sys
    run_id = sys.argv[1] if len(sys.argv) > 1 else "83194616-6293-47de-8f72-9e0c3111651d"
    check_run(run_id)
