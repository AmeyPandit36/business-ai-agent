"""
Autonomous Business Intelligence Agent — Expense Generator
===========================================================

Generates daily miscellaneous costs and monthly lease/payroll/utility
expenses mapped directly to the active date context.
"""

from __future__ import annotations

import random
from datetime import date
from decimal import Decimal
from typing import Dict, Any, List
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from backend.models.tables import Employee, Expense
import backend.simulator.simulation_config as config


class ExpenseGenerator:
    """Simulates monthly operational payroll, lease rent, utility bills, and daily costs."""

    @staticmethod
    def generate_expenses_for_day(
        session: Session,
        target_date: date,
        active_event: str
    ) -> List[Expense]:
        """
        Generates and saves expense records for a given date.
        - Rent/Salaries: 1st of month
        - Utilities (Internet/Water): 5th of month
        - Electricity: 10th of month
        - Daily Maintenance/Misc: Daily (15% chance, or higher if stockout/damage event)
        """
        expenses_to_insert = []
        day = target_date.day

        # 1. Monthly Payroll & Commercial Lease Rent (1st of the month)
        if day == 1:
            # Query sum of employee salaries for dynamic payroll expenses
            stmt_salary = select(func.sum(Employee.salary))
            salary_total = session.scalar(stmt_salary)
            if not salary_total or salary_total <= 0:
                # Default fallback payroll if employee table is empty
                salary_total = Decimal("185000.00")

            expenses_to_insert.append(Expense(
                expense_date=target_date,
                category="Salaries",
                amount=salary_total,
                description=f"Monthly payroll for store employees"
            ))

            expenses_to_insert.append(Expense(
                expense_date=target_date,
                category="Rent",
                amount=Decimal("3500.00"),
                description="Store commercial property lease rent"
            ))

        # 2. Broadband Internet & Water utility (5th of the month)
        if day == 5:
            expenses_to_insert.append(Expense(
                expense_date=target_date,
                category="Internet",
                amount=Decimal("2500.00"),
                description="High-speed commercial broadband internet subscription"
            ))

            expenses_to_insert.append(Expense(
                expense_date=target_date,
                category="Water",
                amount=Decimal("1200.00"),
                description="Water connection utility service charges"
            ))

        # 3. Electricity utility bill (10th of the month)
        if day == 10:
            elec_bill = Decimal(str(random.randint(12000, 18500)))
            expenses_to_insert.append(Expense(
                expense_date=target_date,
                category="Electricity",
                amount=elec_bill,
                description="Store monthly electricity usage bill"
            ))

        # 4. Daily Miscellaneous / Maintenance Costs
        # Heavy rain or inventory damage might trigger immediate cleaning/repair costs!
        daily_expense_chance = config.DISCOUNT_PROBABILITY
        if active_event == "Inventory Damage":
            daily_expense_chance = 1.0  # clean up and replacement cost is guaranteed
        elif active_event == "Power Outage":
            daily_expense_chance = 0.5  # technician callout cost

        if random.random() < daily_expense_chance:
            if active_event == "Inventory Damage":
                amount = Decimal(str(random.randint(2500, 6000)))
                desc = "Write-off of damaged products and clean up costs"
                cat = "Maintenance"
            elif active_event == "Power Outage":
                amount = Decimal(str(random.randint(1200, 3000)))
                desc = "Generator rent or electrical repair technician"
                cat = "Maintenance"
            else:
                amount = Decimal(str(random.randint(300, 1000)))
                desc = random.choice([
                    "Pooja supplies and cleaning consumables",
                    "Minor store fixture repair",
                    "Drinking water cans delivery",
                    "Local flyer distribution marketing service"
                ])
                cat = "Marketing" if "flyer" in desc else "Miscellaneous"

            expenses_to_insert.append(Expense(
                expense_date=target_date,
                category=cat,
                amount=amount,
                description=desc
            ))

        for exp in expenses_to_insert:
            session.add(exp)

        return expenses_to_insert
