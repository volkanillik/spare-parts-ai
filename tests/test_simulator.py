import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sparesim import MinMaxPolicy, compute_kpis, generate_world, simulate, small_config  # noqa: E402


def test_world_is_deterministic():
    a, b = generate_world(small_config()), generate_world(small_config())
    assert a.lines.equals(b.lines)
    assert a.notices.equals(b.notices)


def test_supersession_moves_demand_to_new_part():
    w = generate_world(small_config())
    for _, s in w.supersessions.iterrows():
        new_lines = w.lines[(w.lines.part_idx == s.new_idx) & ~w.lines.is_campaign]
        assert (new_lines.week >= s.week).all(), "new part number has demand before it existed"


def test_campaign_notices_come_before_the_spike():
    w = generate_world(small_config())
    camp = w.notices[w.notices.affects_demand]
    assert len(camp) == w.config.n_campaigns
    assert (camp.notice_week < camp.start_week).all()
    assert camp.text.str.len().gt(50).all()


def test_simulation_kpis_are_consistent():
    w = generate_world(small_config())
    res = simulate(w, MinMaxPolicy())
    k = compute_kpis(w, res)
    assert 0 <= k["fill_rate_dealer"] <= k["fill_rate_24h"] <= 1
    assert k["avg_inventory_value"] > 0 and k["turnover"] > 0
    assert 0 <= k["dead_stock_share"] <= 1
    t = slice(w.config.test_start, w.config.n_weeks)
    filled_24h = res.weekly["lines_filled_24h"][t].sum()
    unfilled = (res.weekly["emergency_lines"][t] + res.weekly["lost_lines"][t]
                + res.weekly["backorder_lines"][t]).sum()
    assert filled_24h + unfilled == res.weekly["lines"][t].sum(), "every line must have exactly one outcome"
    assert (res.end_dealer_on_hand >= 0).all() and (res.end_central_on_hand >= 0).all()


def test_same_policy_same_result():
    w = generate_world(small_config())
    k1 = compute_kpis(w, simulate(w, MinMaxPolicy()))
    k2 = compute_kpis(w, simulate(w, MinMaxPolicy()))
    assert np.isclose(k1["total_cost"], k2["total_cost"])
