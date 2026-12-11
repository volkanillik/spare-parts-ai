"""Replenishment policies. P0 is the baseline that many parts teams start from."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .engine import PolicyParams
from .generator import World


@dataclass
class MinMaxPolicy:
    """P0 · rule-of-thumb min-max on a moving average of the last `window` weeks.

    Dealer:  stock a part only if it had >= `min_hits` demand weeks in the window
             min = ceil(avg * dealer_cover_weeks), max = min + ceil(avg * dealer_cycle_weeks)
    Central: min = ceil(avg * (lead + central_safety_weeks)), max = min + ceil(avg * central_cycle_weeks)
    """

    name: str = "P0 min-max (26w moving average)"
    review_weeks: int = 4
    window: int = 26
    min_hits: int = 3
    dealer_cover_weeks: float = 3.0
    dealer_cycle_weeks: float = 4.0
    central_safety_weeks: float = 2.0
    central_cycle_weeks: float = 8.0

    def parameters(self, week: int, history: np.ndarray, world: World) -> PolicyParams:
        if week < self.window:
            # Warm-up: pretend planners already know the long-run average (expected demand).
            avg = world.expected_units[: max(week, 1)].mean(axis=0) if week > 0 else world.expected_units[0]
            # expected number of weeks with demand in the window (Poisson approximation)
            hits = self.window * (1 - np.exp(-avg))
        else:
            recent = history[week - self.window: week]
            avg = recent.mean(axis=0)
            hits = (recent > 0).sum(axis=0)
        stock_it = hits >= self.min_hits
        d_min = np.where(stock_it, np.ceil(avg * self.dealer_cover_weeks), 0)
        d_max = np.where(stock_it, d_min + np.ceil(avg * self.dealer_cycle_weeks), 0)

        avg_c = avg.sum(axis=1)
        lead = world.parts.supplier_lead_weeks.to_numpy()
        c_min = np.ceil(avg_c * (lead + self.central_safety_weeks))
        c_max = c_min + np.ceil(avg_c * self.central_cycle_weeks)
        return PolicyParams(d_min.astype(np.int64), d_max.astype(np.int64),
                            c_min.astype(np.int64), c_max.astype(np.int64))
