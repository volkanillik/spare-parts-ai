"""Weekly inventory simulation of a two-echelon parts network.

Flow every week:
1. Receipts arrive (supplier -> central warehouse, central -> dealers).
2. Dealers serve open backorders from stock that just arrived.
3. Customer order lines arrive at dealers and are served first-come-first-served from
   dealer stock. A line counts as *filled* only if it is served in full right away.
4. Lines the dealer cannot fill are delivered next day from central stock if it is
   there (this counts toward the 24h network fill rate). Lines still unfilled: if the
   car is off the road (VOR), an emergency order is raised and paid at a premium.
   Otherwise the line is lost with probability `lost_share`, or kept as a backorder.
5. The policy sets min/max levels. Dealers order up to max when their inventory position
   falls below min. The central warehouse ships what it has (pro-rata when short).
6. The central warehouse orders from the supplier with a stochastic lead time.

Simplifications (stated so results are read correctly): no partial line fills, no
dealer-to-dealer transfers in the baseline, unlimited supplier capacity.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from .generator import World


@dataclass
class PolicyParams:
    dealer_min: np.ndarray   # [P, D] reorder when inventory position < min
    dealer_max: np.ndarray   # [P, D] order up to max
    central_min: np.ndarray  # [P]
    central_max: np.ndarray  # [P]


class Policy(Protocol):
    name: str
    review_weeks: int

    def parameters(self, week: int, history: np.ndarray, world: World) -> PolicyParams:
        """`history` = requested units for weeks [0, week) with shape [week, P, D]."""


@dataclass
class SimResult:
    policy: str
    weekly: dict[str, np.ndarray] = field(default_factory=dict)  # per-week series [W]
    end_dealer_on_hand: np.ndarray | None = None
    end_central_on_hand: np.ndarray | None = None
    last_demand_week_dealer: np.ndarray | None = None
    last_demand_week_central: np.ndarray | None = None
    trace: list[dict] = field(default_factory=list)


def simulate(world: World, policy: Policy, trace: list[tuple[int, int]] | None = None) -> SimResult:
    """Run the policy over all weeks. `trace` = (part_idx, dealer_idx) cells to log week by week."""
    cfg = world.config
    rng = np.random.default_rng(cfg.seed + 1)          # same randomness for every policy
    W, P, D = cfg.n_weeks, world.n_parts, world.n_dealers
    cost = world.parts.unit_cost.to_numpy()
    price = world.parts.unit_price.to_numpy()
    lead = world.parts.supplier_lead_weeks.to_numpy()
    horizon = W + cfg.supplier_lead_max * 3 + 2

    # Initial state from the true expected demand (warm-up only; KPIs ignore the history window).
    params = policy.parameters(0, np.zeros((0, P, D), np.int32), world)
    dealer_oh = params.dealer_max.astype(np.int64).copy()
    central_oh = params.central_max.astype(np.int64).copy()
    dealer_bo = np.zeros((P, D), np.int64)
    dealer_pipe = np.zeros((horizon, P, D), np.int64)
    central_pipe = np.zeros((horizon, P), np.int64)
    central_on_order = np.zeros(P, np.int64)
    history = np.zeros((W, P, D), np.int32)
    last_dem_d = np.full((P, D), -1, np.int64)
    last_dem_c = np.full(P, -1, np.int64)

    lines = world.lines
    week_slices = np.searchsorted(lines.week.values, np.arange(W + 1))
    l_part, l_dealer = lines.part_idx.values, lines.dealer_idx.values
    l_qty, l_vor = lines.qty.values.astype(np.int64), lines.is_vor.values
    l_lost_draw = rng.random(len(lines))

    keys = ["lines", "lines_filled", "units_requested", "units_sold", "cogs", "emergency_lines",
            "emergency_cost", "lost_lines", "lost_revenue", "lost_margin", "backorder_lines",
            "dealer_inv_value", "central_inv_value", "campaign_lines", "campaign_lines_filled",
            "lines_filled_24h", "campaign_lines_filled_24h"]
    ws = {k: np.zeros(W) for k in keys}
    is_campaign = lines.is_campaign.values

    tr: list[dict] = []
    for w in range(W):
        if trace:
            for (tp, td) in trace:
                tr.append({"week": w, "part_idx": tp, "dealer_idx": td,
                           "dealer_arrival": int(dealer_pipe[w, tp, td]), "central_arrival": int(central_pipe[w, tp])})
        # 1. receipts
        dealer_oh += dealer_pipe[w]
        central_oh += central_pipe[w]
        central_on_order -= central_pipe[w]

        # 2. backorders
        served_bo = np.minimum(dealer_oh, dealer_bo)
        dealer_oh -= served_bo
        dealer_bo -= served_bo
        ws["units_sold"][w] += served_bo.sum()
        ws["cogs"][w] += (served_bo.sum(axis=1) * cost).sum()

        # 3. customer lines (FIFO within each part x dealer cell, no skipping)
        a, b = week_slices[w], week_slices[w + 1]
        if b > a:
            p, d, q, vor = l_part[a:b], l_dealer[a:b], l_qty[a:b], l_vor[a:b]
            cell = p * D + d
            order = np.argsort(cell, kind="stable")
            cell_s, q_s = cell[order], q[order]
            csum = np.cumsum(q_s)
            first = np.r_[True, cell_s[1:] != cell_s[:-1]]
            start_of_group = np.maximum.accumulate(np.where(first, np.arange(len(q_s)), 0))
            within = csum - (csum[start_of_group] - q_s[start_of_group])
            filled_s = within <= dealer_oh.ravel()[cell_s]
            filled = np.empty_like(filled_s)
            filled[order] = filled_s

            served = np.bincount(cell[filled], weights=q[filled], minlength=P * D).astype(np.int64).reshape(P, D)
            dealer_oh -= served
            np.add.at(history[w], (p, d), q.astype(np.int32))
            last_dem_d[p, d] = w
            last_dem_c[p] = w

            ws["lines"][w] = b - a
            ws["lines_filled"][w] = filled.sum()
            ws["units_requested"][w] = q.sum()
            ws["units_sold"][w] += served.sum()
            ws["cogs"][w] += (q[filled] * cost[p[filled]]).sum()
            camp = is_campaign[a:b]
            ws["campaign_lines"][w] = camp.sum()
            ws["campaign_lines_filled"][w] = (camp & filled).sum()

            # 4a. dealer could not serve: next-day delivery from central stock if available
            #     (counts toward the 24h network fill rate, not the dealer first-pick rate)
            unf_idx = np.nonzero(~filled)[0]
            from_central = np.zeros(len(q), bool)
            for i in unf_idx:
                if central_oh[p[i]] >= q[i]:
                    central_oh[p[i]] -= q[i]
                    from_central[i] = True
            ws["lines_filled_24h"][w] = filled.sum() + from_central.sum()
            ws["units_sold"][w] += q[from_central].sum()
            ws["cogs"][w] += (q[from_central] * cost[p[from_central]]).sum()
            ws["campaign_lines_filled_24h"][w] = (camp & (filled | from_central)).sum()

            # 4b. still unfilled lines
            unf = ~filled & ~from_central
            emer = unf & vor
            if emer.any():
                ep, eq = p[emer], q[emer]
                # Central had no stock either (step 4a), so the part comes by air from the supplier.
                ws["emergency_lines"][w] = emer.sum()
                ws["emergency_cost"][w] = emer.sum() * world.config.emergency_premium
                ws["units_sold"][w] += eq.sum()
                ws["cogs"][w] += (eq * cost[ep]).sum()
            rest = unf & ~vor
            lost = rest & (l_lost_draw[a:b] < cfg.lost_share)
            bo = rest & ~lost
            ws["lost_lines"][w] = lost.sum()
            ws["lost_revenue"][w] = (q[lost] * price[p[lost]]).sum()
            ws["lost_margin"][w] = (q[lost] * (price[p[lost]] - cost[p[lost]])).sum()
            ws["backorder_lines"][w] = bo.sum()
            np.add.at(dealer_bo, (p[bo], d[bo]), q[bo])

        # 5. policy and dealer replenishment
        if w % policy.review_weeks == 0:
            params = policy.parameters(w + 1, history[: w + 1], world)
        ip_d = dealer_oh + dealer_pipe[w + 1:w + 1 + world.config.dealer_lead_weeks].sum(axis=0) - dealer_bo
        req = np.where(ip_d < params.dealer_min, params.dealer_max - ip_d, 0)
        req = np.maximum(req, 0)
        total_req = req.sum(axis=1)
        ratio = np.where(total_req > 0, np.minimum(1.0, central_oh / np.maximum(total_req, 1)), 0.0)
        ship = np.floor(req * ratio[:, None]).astype(np.int64)
        central_oh -= ship.sum(axis=1)
        dealer_pipe[w + world.config.dealer_lead_weeks] += ship

        # 6. central replenishment
        ip_c = central_oh + central_on_order
        order_c = np.where(ip_c < params.central_min, params.central_max - ip_c, 0)
        order_c = np.maximum(order_c, 0)
        if order_c.any():
            idx = np.nonzero(order_c)[0]
            lt = np.maximum(1, np.round(rng.normal(lead[idx], lead[idx] * cfg.supplier_lead_cv))).astype(int)
            np.add.at(central_pipe, (w + lt, idx), order_c[idx])
            central_on_order[idx] += order_c[idx]

        if trace:
            for i, (tp, td) in enumerate(trace):
                row = tr[-len(trace) + i]
                in_cell = (l_part[a:b] == tp) & (l_dealer[a:b] == td)
                row.update(demand_units=int(l_qty[a:b][in_cell].sum()), demand_lines=int(in_cell.sum()),
                           filled_lines=int(filled[in_cell].sum()) if b > a else 0,
                           dealer_on_hand=int(dealer_oh[tp, td]), dealer_min=int(params.dealer_min[tp, td]),
                           dealer_max=int(params.dealer_max[tp, td]), dealer_order=int(ship[tp, td]),
                           central_on_hand=int(central_oh[tp]), central_min=int(params.central_min[tp]),
                           central_max=int(params.central_max[tp]), central_order=int(order_c[tp]))
        ws["dealer_inv_value"][w] = (dealer_oh.sum(axis=1) * cost).sum()
        ws["central_inv_value"][w] = (central_oh * cost).sum()
        assert (dealer_oh >= 0).all() and (central_oh >= 0).all(), "negative stock"

    return SimResult(policy.name, ws, dealer_oh, central_oh, last_dem_d, last_dem_c, tr)
