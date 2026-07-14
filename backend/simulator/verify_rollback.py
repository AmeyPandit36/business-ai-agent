"""
Rollback Verification Test
===========================

Verifies that the simulator's atomic transaction guarantee works correctly:
if any stage of the simulation raises an exception, the ENTIRE day's worth
of inserts must be rolled back — leaving the database in its pre-simulation state.

Approach:
    1. Record baseline row counts for: sales, sale_items, purchases, expenses.
    2. Run a simulation that intentionally raises mid-flight inside ExpenseGenerator.
    3. Verify row counts match baseline (nothing was committed).
    4. Run a clean simulation to confirm normal operation still works.
    5. Verify row counts increased as expected.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from datetime import date
from sqlalchemy import select, func, text

from backend.database.connection import get_session
from backend.models.tables import Sale, SaleItem, Purchase, Expense
from backend.simulator.business_simulator import BusinessSimulator
from backend.simulator import expense_generator as _eg_module

# ─── helpers ──────────────────────────────────────────────────────────────────

def count_rows(session, model):
    return session.scalar(select(func.count()).select_from(model))

def snapshot(label: str) -> dict:
    with get_session() as session:
        counts = {
            "sales":      count_rows(session, Sale),
            "sale_items": count_rows(session, SaleItem),
            "purchases":  count_rows(session, Purchase),
            "expenses":   count_rows(session, Expense),
        }
    print(f"\n  [{label}] Row counts: {counts}")
    return counts

# ─── main ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("  ROLLBACK VERIFICATION TEST")
    print("=" * 70)

    # ── Step 1: Baseline ──────────────────────────────────────────────────────
    baseline = snapshot("BASELINE")

    # ── Step 2: Inject fault into ExpenseGenerator ────────────────────────────
    original_generate_expenses = _eg_module.ExpenseGenerator.generate_expenses_for_day

    def _faulty_expenses(session, target_date, active_event):
        """Raise a deliberate RuntimeError after generating some expenses."""
        result = original_generate_expenses(session, target_date, active_event)
        raise RuntimeError("[TEST] Deliberate mid-flight exception — triggering rollback!")

    _eg_module.ExpenseGenerator.generate_expenses_for_day = _faulty_expenses

    print("\n  [INJECT] Faulty ExpenseGenerator installed — simulation will raise mid-flight.")

    # Run faulty simulation
    error_caught = False
    try:
        BusinessSimulator.run_simulation(
            target_date_str="2025-09-01",
            random_seed=42
        )
    except Exception as e:
        error_caught = True
        print(f"\n  [CAUGHT] Exception raised as expected: {e!r}")
    finally:
        # Restore original
        _eg_module.ExpenseGenerator.generate_expenses_for_day = original_generate_expenses

    if not error_caught:
        print("\n  [FAIL] Expected an exception but none was raised. Rollback test inconclusive.")
        sys.exit(1)

    # ── Step 3: Verify rollback ───────────────────────────────────────────────
    after_fault = snapshot("AFTER FAULT")

    rollback_ok = (after_fault == baseline)
    if rollback_ok:
        print(f"\n  [PASS] PASS - Rollback verified -- all row counts match baseline.")
    else:
        print("\n  [FAIL] FAIL - Rollback FAILED - orphaned rows detected!")
        for key in baseline:
            if baseline[key] != after_fault[key]:
                print(f"         {key}: expected={baseline[key]}  actual={after_fault[key]}")
        sys.exit(1)

    # ── Step 4: Clean run to confirm normal operation ─────────────────────────
    print("\n  [CLEAN] Running normal simulation on 2025-09-01 ...")
    result = BusinessSimulator.run_simulation(
        target_date_str="2025-09-01",
        random_seed=42
    )
    print(
        f"  [OK]    Sales={result['converted_sales']}  "
        f"Revenue=₹{result['total_sales_amount']:,.2f}"
    )

    # ── Step 5: Verify inserts ────────────────────────────────────────────────
    after_clean = snapshot("AFTER CLEAN RUN")

    rows_ok = (
        after_clean["sales"] > baseline["sales"] and
        after_clean["sale_items"] > baseline["sale_items"]
    )
    if rows_ok:
        print("\n  [PASS] PASS - Normal simulation committed successfully.")
    else:
        print("\n  [FAIL] FAIL - Clean run did not insert rows as expected.")
        sys.exit(1)

    print("\n" + "=" * 70)
    print("  ALL ROLLBACK TESTS PASSED")
    print("=" * 70)


if __name__ == "__main__":
    main()
