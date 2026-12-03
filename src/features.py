"""
Build the one-row-per-storm table used for all storm-level statistics.

Each storm is represented at its lifetime maximum intensity (LMI): we keep the
wind speed, position, and all SST columns of the record where the maximum wind
speed is first reached. This removes the pseudo-replication of 6-hourly records.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config
from src.load_data import load_all


def storm_table(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("storm_id", sort=False)
    lmi = df.loc[g["vmax"].idxmax()].copy()  # first record reaching the max
    per_storm = g.agg(
        genesis=("time", "min"),
        end=("time", "max"),
        n_records=("time", "size"),
        mean_trans_speed=("trans_speed", "mean"),
    )
    lmi = lmi.join(per_storm, on="storm_id")
    lmi["lifetime_h"] = (lmi["end"] - lmi["genesis"]).dt.total_seconds() / 3600
    lmi["abs_lat"] = lmi["lat"].abs()
    # In-storm minus pre-storm SST: negative = the storm has already cooled the ocean
    lmi["insitu_minus_pre"] = lmi["sst_0"] - lmi.get(f"sst_b{config.H1_PRIMARY_LAG}")
    if {"sst_a3", "sst_b3"} <= set(lmi.columns):
        lmi["cold_wake"] = lmi["sst_a3"] - lmi["sst_b3"]
    return lmi.reset_index(drop=True)


if __name__ == "__main__":
    config.TMP_DIR.mkdir(exist_ok=True)
    table = storm_table(load_all())
    out = config.TMP_DIR / "storms_lmi.csv"
    table.to_csv(out, index=False)
    print(f"{len(table)} storms -> {out}")
    print(table.groupby("basin")[["vmax", "sst_0", f"sst_b{config.H1_PRIMARY_LAG}"]].describe().T.round(2))
