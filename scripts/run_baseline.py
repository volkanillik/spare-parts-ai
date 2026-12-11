"""Generate the OtoNova world, describe its demand, and run the P0 baseline policy.

Usage:  python scripts/run_baseline.py [--parts 2000] [--seed 42]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sparesim import MinMaxPolicy, SimConfig, compute_kpis, format_kpis, generate_world, simulate  # noqa: E402


def demand_profile(world) -> dict[str, float]:
    """Same statistics as for the real carparts data: monthly (4-week) network demand of the history window."""
    cube = world.demand_cube()[: world.config.weeks_history].sum(axis=2)       # [W, P]
    months = cube[: (cube.shape[0] // 4) * 4].reshape(-1, 4, cube.shape[1]).sum(axis=1)
    alive = months.sum(axis=0) > 0
    m = months[:, alive]
    classes = {"smooth": 0, "erratic": 0, "intermittent": 0, "lumpy": 0, "too_few_sales": 0}
    for s in m.T:
        nz = s[s > 0]
        if len(nz) < 2:
            classes["too_few_sales"] += 1
            continue
        adi, cv2 = len(s) / len(nz), (nz.std() / nz.mean()) ** 2
        k = ("smooth" if cv2 < 0.49 else "erratic") if adi < 1.32 else ("intermittent" if cv2 < 0.49 else "lumpy")
        classes[k] += 1
    n = m.shape[1]
    return {"zero_share_part_months": float((m == 0).mean()),
            **{f"class_{k}": v / n for k, v in classes.items()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    cfg = SimConfig(seed=args.seed, n_parts=args.parts)
    t0 = time.time()
    world = generate_world(cfg)
    print(f"World: {world.n_parts} parts, {world.n_dealers} dealers, {cfg.n_weeks} weeks, "
          f"{len(world.lines):,} order lines, {len(world.notices)} notices ({time.time() - t0:.1f}s)")
    world.save(ROOT / "data" / "processed" / f"world_seed{cfg.seed}")

    profile = demand_profile(world)
    print("Demand profile (network, 4-week buckets):", {k: round(v, 3) for k, v in profile.items()})

    t0 = time.time()
    res = simulate(world, MinMaxPolicy())
    kpis = compute_kpis(world, res)
    print(f"Simulated in {time.time() - t0:.1f}s\n")
    table = format_kpis({res.policy: kpis})
    print(table)

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "baseline_kpis.json").write_text(json.dumps(
        {"config": {"seed": cfg.seed, "n_parts": cfg.n_parts, "n_dealers": cfg.n_dealers,
                    "weeks_history": cfg.weeks_history, "weeks_test": cfg.weeks_test},
         "demand_profile": profile, "kpis": {res.policy: {k: float(v) for k, v in kpis.items()}}},
        indent=2, ensure_ascii=False))
    (out / "baseline_kpis.md").write_text(table + "\n")


if __name__ == "__main__":
    main()
