"""Download the public `carparts` dataset (Hyndman et al.) and save it as CSV.

Source: R package `expsmooth` (GPL-3), data from Hyndman, Koehler, Ord & Snyder (2008),
"Forecasting with Exponential Smoothing: The State Space Approach".
Monthly sales of 2,674 car parts, Jan 1998 - Mar 2002 (51 months).

Usage:  python scripts/fetch_carparts.py
"""
from pathlib import Path
import tempfile
import urllib.request

import pandas as pd
import pyreadr

URL = "https://raw.githubusercontent.com/robjhyndman/expsmooth/master/data/carparts.rda"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "carparts.csv"


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        rda = Path(tmp) / "carparts.rda"
        urllib.request.urlretrieve(URL, rda)
        df = pyreadr.read_r(str(rda))["carparts"]
    df.index = pd.period_range("1998-01", periods=len(df), freq="M").astype(str)
    df.index.name = "month"
    df.to_csv(OUT)
    zero_share = (df == 0).sum().sum() / df.notna().sum().sum()
    print(f"Saved {df.shape[1]} parts x {df.shape[0]} months -> {OUT}")
    print(f"Share of zero-demand months: {zero_share:.1%}")


if __name__ == "__main__":
    main()
