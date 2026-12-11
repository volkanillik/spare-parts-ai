"""Business KPIs computed over the test window."""
from __future__ import annotations

import numpy as np

from .engine import SimResult
from .generator import World


def compute_kpis(world: World, res: SimResult) -> dict[str, float]:
    cfg = world.config
    t = slice(cfg.test_start, cfg.n_weeks)
    w = {k: v[t] for k, v in res.weekly.items()}
    years = cfg.weeks_test / 52
    cost = world.parts.unit_cost.to_numpy()

    inv = w["dealer_inv_value"] + w["central_inv_value"]
    avg_inv = inv.mean()
    cogs_year = w["cogs"].sum() / years
    turnover = cogs_year / avg_inv if avg_inv else float("nan")

    # Dead stock at the end of the test year: stock with no demand at that location for 52 weeks.
    end = cfg.n_weeks - 1
    dead_d = (res.last_demand_week_dealer < end - 51) & (res.end_dealer_on_hand > 0)
    dead_c = (res.last_demand_week_central < end - 51) & (res.end_central_on_hand > 0)
    dead_value = (res.end_dealer_on_hand * dead_d).sum(axis=1) @ cost + (res.end_central_on_hand * dead_c) @ cost
    end_value = res.end_dealer_on_hand.sum(axis=1) @ cost + res.end_central_on_hand @ cost

    carrying = avg_inv * cfg.carrying_cost_rate * years
    return {
        "fill_rate_dealer": w["lines_filled"].sum() / w["lines"].sum(),
        "fill_rate_24h": w["lines_filled_24h"].sum() / w["lines"].sum(),
        "campaign_fill_rate_24h": (w["campaign_lines_filled_24h"].sum() / w["campaign_lines"].sum()
                                   if w["campaign_lines"].sum() else float("nan")),
        "turnover": turnover,
        "days_of_inventory": 365 / turnover,
        "avg_inventory_value": avg_inv,
        "avg_dealer_inventory_value": w["dealer_inv_value"].mean(),
        "avg_central_inventory_value": w["central_inv_value"].mean(),
        "dead_stock_share": dead_value / end_value if end_value else 0.0,
        "emergency_lines": w["emergency_lines"].sum(),
        "emergency_cost": w["emergency_cost"].sum(),
        "lost_lines": w["lost_lines"].sum(),
        "lost_revenue": w["lost_revenue"].sum(),
        "lost_margin": w["lost_margin"].sum(),
        "carrying_cost": carrying,
        # Total controllable cost: carrying + emergency premiums + lost gross margin
        "total_cost": carrying + w["emergency_cost"].sum() + w["lost_margin"].sum(),
        "lines": w["lines"].sum(),
        "cogs": w["cogs"].sum(),
    }


def format_kpis(rows: dict[str, dict[str, float]]) -> str:
    """Markdown table: one row per policy."""
    cols = [("Fill rate 24h", "fill_rate_24h", "{:.1%}"), ("Dealer first pick", "fill_rate_dealer", "{:.1%}"),
            ("Turnover", "turnover", "{:.2f}"),
            ("Days inv.", "days_of_inventory", "{:.0f}"),
            ("Avg inventory ₺", "avg_inventory_value", "{:,.0f}"),
            ("Dead stock", "dead_stock_share", "{:.1%}"),
            ("Emergency lines", "emergency_lines", "{:,.0f}"),
            ("Lost margin ₺", "lost_margin", "{:,.0f}"),
            ("Total cost ₺", "total_cost", "{:,.0f}"),
            ("Campaign fill 24h", "campaign_fill_rate_24h", "{:.1%}")]
    head = "| Policy | " + " | ".join(c[0] for c in cols) + " |"
    sep = "|---|" + "---|" * len(cols)
    body = ["| " + name + " | " + " | ".join(f.format(k[key]) for _, key, f in cols) + " |"
            for name, k in rows.items()]
    return "\n".join([head, sep, *body])
