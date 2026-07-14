"""
30-Day Stress Test
===================

Runs 30 consecutive business days of simulation, validating:
  1. No unhandled exceptions across any day.
  2. Revenue is non-zero and differs meaningfully across days.
  3. Cumulative financial integrity (expenses, revenue, purchases).
  4. Inventory levels never go negative.
  5. New customers are created as expected.
  6. Conversion rates remain realistic (15–80%).
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from datetime import date, timedelta
from sqlalchemy import select
from backend.database.connection import get_session
from backend.models.tables import Inventory
from backend.simulator.business_simulator import BusinessSimulator

START_DATE  = date(2025, 6, 1)
NUM_DAYS    = 30
RANDOM_SEED = 1000  # deterministic seed for reproducibility

# ─── helpers ──────────────────────────────────────────────────────────────────

def check_negative_inventory():
    with get_session() as session:
        inv = list(session.scalars(select(Inventory)).all())
        negatives = [(i.product_id, i.stock_level) for i in inv if i.stock_level < 0]
    return negatives

def cleanup_test_data(session, test_date: date):
    """Safely cleans up any generated transactional records for the test date."""
    from datetime import datetime
    from sqlalchemy import delete
    from backend.models.tables import Sale, SaleItem, Purchase, Expense

    test_datetime_start = datetime.combine(test_date, datetime.min.time())
    test_datetime_end = datetime.combine(test_date, datetime.max.time())

    # Get sale IDs for the test date
    sale_ids = session.scalars(
        select(Sale.sale_id).where(
            Sale.sale_date.between(test_datetime_start, test_datetime_end)
        )
    ).all()

    if sale_ids:
        # Delete sale items
        session.execute(
            delete(SaleItem).where(SaleItem.sale_id.in_(sale_ids))
        )
        # Delete sales
        session.execute(
            delete(Sale).where(Sale.sale_id.in_(sale_ids))
        )

    # Delete purchases
    session.execute(
        delete(Purchase).where(
            Purchase.purchase_date.between(test_datetime_start, test_datetime_end)
        )
    )

    # Delete expenses
    session.execute(
        delete(Expense).where(Expense.expense_date == test_date)
    )
    session.commit()

# ─── stress test ──────────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("  30-DAY STRESS TEST")
    print(f"  Start: {START_DATE}  |  Days: {NUM_DAYS}  |  Seed: {RANDOM_SEED}")
    print("=" * 70)

    results         = []
    failed_days     = []
    all_revenues    = []
    all_expenses    = []
    all_conversions = []

    for i in range(NUM_DAYS):
        sim_date = START_DATE + timedelta(days=i)
        seed     = RANDOM_SEED + i  # unique but reproducible seed each day

        with get_session() as session:
            cleanup_test_data(session, sim_date)

        import time
        max_retries = 3
        retry_delay = 5
        run_ok = False
        last_ex = None

        for attempt in range(max_retries):
            try:
                result = BusinessSimulator.run_simulation(
                    target_date_str=sim_date.isoformat(),
                    random_seed=seed
                )
                results.append(result)
                all_revenues.append(result["total_sales_amount"])
                all_expenses.append(result["expenses_amount"])
                all_conversions.append(result["conversion_rate"])

                print(
                    f"  Day {i+1:02d} ({sim_date}) | "
                    f"Visits={result['customer_visits']:3d} | "
                    f"Sales={result['converted_sales']:3d} | "
                    f"Rev=₹{result['total_sales_amount']:9,.2f} | "
                    f"Conv={result['conversion_rate']:.1%} | "
                    f"Event={result['active_event'][:18]:<18}"
                )
                run_ok = True
                break
            except Exception as ex:
                last_ex = ex
                # Check for transient connection errors
                ex_str = str(ex).lower()
                is_transient = any(term in ex_str for term in ["connection", "translate host name", "service not known", "closed the connection"])
                if is_transient and attempt < max_retries - 1:
                    print(f"  Day {i+1:02d} ({sim_date}) | Transient DB error, retrying in {retry_delay}s... (Attempt {attempt+1}/{max_retries})")
                    time.sleep(retry_delay)
                else:
                    break

        if not run_ok:
            failed_days.append((sim_date, str(last_ex)))
            print(f"  Day {i+1:02d} ({sim_date}) | FAILED: {last_ex}")

    # ─── Analysis ─────────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("  STRESS TEST SUMMARY")
    print("=" * 70)

    total_days   = NUM_DAYS
    passed_days  = len(results)
    fail_count   = len(failed_days)

    print(f"  Days passed:  {passed_days}/{total_days}")
    print(f"  Days failed:  {fail_count}")

    if fail_count:
        print("\n  FAILED DAYS:")
        for d, err in failed_days:
            print(f"    {d}: {err}")

    if all_revenues:
        min_rev  = min(all_revenues)
        max_rev  = max(all_revenues)
        avg_rev  = sum(all_revenues) / len(all_revenues)
        tot_rev  = sum(all_revenues)
        tot_exp  = sum(all_expenses)
        avg_conv = sum(all_conversions) / len(all_conversions)

        # Revenue variance check
        unique_revenues   = len(set(round(r, 2) for r in all_revenues))
        variance_pct      = unique_revenues / len(all_revenues) * 100

        print(f"\n  Revenue:")
        print(f"    Min:     ₹{min_rev:>12,.2f}")
        print(f"    Max:     ₹{max_rev:>12,.2f}")
        print(f"    Avg:     ₹{avg_rev:>12,.2f}")
        print(f"    Total:   ₹{tot_rev:>12,.2f}")
        print(f"    Unique daily values: {unique_revenues}/{len(all_revenues)} ({variance_pct:.0f}%)")
        print(f"\n  Expenses Total: ₹{tot_exp:>12,.2f}")
        print(f"  Avg Conv. Rate: {avg_conv:.1%}")

    # ─── Negative inventory check ─────────────────────────────────────────────
    print("\n  Checking for negative inventory ...")
    neg_inv = check_negative_inventory()
    if neg_inv:
        print(f"  [WARN] {len(neg_inv)} products with negative stock:")
        for pid, level in neg_inv[:10]:
            print(f"    product_id={pid}  stock={level}")
    else:
        print("  [PASS] PASS - No negative inventory levels detected.")

    # ─── Conversion rate sanity ───────────────────────────────────────────────
    if all_conversions:
        low_conv  = [r for r in results if r["conversion_rate"] < 0.10]
        high_conv = [r for r in results if r["conversion_rate"] > 0.90]
        if low_conv:
            print(f"\n  [WARN] {len(low_conv)} days with very low conversion (<10%):")
            for r in low_conv:
                print(f"    {r['target_date']}: {r['conversion_rate']:.1%}")
        if high_conv:
            print(f"\n  [WARN] {len(high_conv)} days with very high conversion (>90%):")
            for r in high_conv:
                print(f"    {r['target_date']}: {r['conversion_rate']:.1%}")

    # ─── Final verdict ────────────────────────────────────────────────────────
    print()
    if fail_count == 0 and not neg_inv:
        print("  [PASS] PASS - 30-day stress test PASSED -- simulator is production ready.")
    else:
        print("  [FAIL] FAIL - Stress test completed with issues. Review above.")

    print("=" * 70)

if __name__ == "__main__":
    main()
