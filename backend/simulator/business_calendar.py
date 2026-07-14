"""
Autonomous Business Intelligence Agent — Business Calendar
==========================================================

Determines seasons, festivals, store anniversaries, and promotions
for any given calendar date. Decouples holiday rules from core simulator.
"""

from __future__ import annotations

from datetime import date
from typing import Dict, Any, Optional

import backend.simulator.simulation_config as config

class BusinessCalendar:
    """Manages business schedule context, holidays, promotions, and anniversaries."""

    @staticmethod
    def get_season(dt: date) -> str:
        """Resolve season based on calendar month (Spring/Summer/Monsoon/Festive-Winter)."""
        month = dt.month
        if month in [2, 3, 4]:
            return "Spring"
        elif month in [5, 9]:
            return "Summer"
        elif month in [6, 7, 8]:
            return "Monsoon"
        else: # 10, 11, 12, 1
            return "Festive"

    @staticmethod
    def get_festival(dt: date) -> Optional[str]:
        """Check for major Indian festivals or national holidays."""
        month = dt.month
        day = dt.day

        # Fixed holiday dates for simplicity
        holidays = {
            (1, 1): "New Year's Day",
            (1, 26): "Republic Day",
            (3, 10): "Holi Festival",
            (5, 24): "Eid-ul-Fitr",
            (8, 15): "Independence Day",
            (10, 2): "Gandhi Jayanti",
            (11, 12): "Diwali Festival",
            (12, 25): "Christmas",
        }
        return holidays.get((month, day))

    @classmethod
    def get_day_context(cls, dt: date) -> Dict[str, Any]:
        """
        Evaluate and return all calendar modifiers for the given date.
        
        Returns:
            Dict containing:
                - season (str)
                - season_mult (float)
                - festival_name (Optional[str])
                - is_festival (bool)
                - festival_mult (float)
                - is_anniversary (bool)
                - anniversary_mult (float)
                - is_promo_active (bool)
                - promo_mult (float)
                - category_modifiers (Dict[str, float])
        """
        season = cls.get_season(dt)
        season_mult = config.SEASON_MULTIPLIERS.get(season, 1.0)
        category_modifiers = config.SEASONAL_CATEGORY_MODIFIERS.get(season, {})

        festival = cls.get_festival(dt)
        is_festival = festival is not None
        festival_mult = 2.0 if is_festival else 1.0 # 2x boost on holidays

        # Store Anniversary - October 15th
        is_anniversary = (dt.month == 10 and dt.day == 15)
        anniversary_mult = 1.5 if is_anniversary else 1.0

        # Promo active on the first week of any month (days 1 to 7)
        is_promo_active = (1 <= dt.day <= 7)
        promo_mult = 1.2 if is_promo_active else 1.0

        return {
            "season": season,
            "season_mult": season_mult,
            "festival_name": festival,
            "is_festival": is_festival,
            "festival_mult": festival_mult,
            "is_anniversary": is_anniversary,
            "anniversary_mult": anniversary_mult,
            "is_promo_active": is_promo_active,
            "promo_mult": promo_mult,
            "category_modifiers": category_modifiers,
        }
