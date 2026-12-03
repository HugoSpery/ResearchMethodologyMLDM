"""Generate synthetic CSVs with the SAME format as cyclone_merged/*_SST.csv.

Used to test the pipeline without the real data:
  * effect=True : intensity is driven by PRE-storm SST, and stronger/slower storms
                  cool the ocean under them -> in-storm SST is biased low for strong
                  storms -> H1 should be detected (delta_rho > 0).
  * effect=False: no storm-dependent cooling -> H1 should NOT be detected.

Deliberately awkward format choices, to test the loader:
  - cyclone IDs restart at 1 every year (needs the 72 h gap split),
  - 'Lat'/'Lon' as JTWC strings ('152S', '1234E'),
  - 'lat_tenth'/'lon_tenth' in tenths of degree WITHOUT hemisphere sign,
  - ~1% missing SST values.

    python3 -m tests.make_synthetic_data --out tmp/synthetic [--null]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

BASINS = {  # file stem: (n storms, genesis lat range, genesis lon range, southern?)
    "South_indian_hurricane_SST": (670, (8, 16), (50, 100), True),
    "North_Indian_hurricane_SST": (564, (8, 18), (60, 95), False),
    "North_westpacificocean_hurricane_SST": (405, (8, 20), (125, 160), False),
    "South_pacific_hurricane_SST": (391, (8, 16), (160, 200), True),
}
SEASON = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM",
          6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}


def background_sst(abs_lat, anomaly):
    return 29.6 - 0.025 * np.maximum(abs_lat - 8, 0) ** 1.6 + anomaly


def make_basin(stem, n, lat_rng, lon_rng, south, effect, rng):
    rows = []
    years = np.sort(rng.integers(1982, 2024, n))
    id_in_year = {}
    for s in range(n):
        y = int(years[s])
        id_in_year[y] = id_in_year.get(y, 0) + 1
        month = int(rng.choice([1, 2, 3, 11, 12]) if south else rng.choice([5, 6, 9, 10, 11]))
        t0 = pd.Timestamp(year=y, month=month, day=int(rng.integers(1, 28)), hour=int(rng.choice([0, 6, 12, 18])))
        n_rec = int(rng.integers(12, 41))
        speed = rng.uniform(8, 30)  # km/h
        heading = np.radians(rng.uniform(200, 250))  # west-ish, then poleward
        lat, lon = rng.uniform(*lat_rng), rng.uniform(*lon_rng)
        anom = rng.normal(0, 0.6)  # storm-scale SST anomaly
        noise_int = rng.normal(0, 15)
        t_peak = rng.uniform(0.4, 0.75)
        for i in range(n_rec):
            frac = i / (n_rec - 1)
            env = np.exp(-((frac - t_peak) / 0.28) ** 2)
            t_pre = background_sst(lat, anom) + rng.normal(0, 0.1)
            potential = np.clip(35 + 20 * (t_pre - 26.5) + noise_int, 25, 170)
            v = max(15.0, 15 + (potential - 15) * env + rng.normal(0, 3))
            v = 5 * round(v / 5)  # JTWC reports multiples of 5 kt
            if effect:
                cool = 1.2 * (v / 100) ** 1.5 * np.sqrt(20 / speed) + rng.normal(0, 0.12)
            else:
                cool = 0.35 + rng.normal(0, 0.12)
            before = [t_pre + rng.normal(0, 0.06 * np.sqrt(k)) for k in range(1, 16)]
            wake = [1.4 * cool * (1 if k <= 3 else np.exp(-(k - 3) / 7)) for k in range(1, 16)]
            after = [t_pre - w + rng.normal(0, 0.1) for w in wake]
            sst0 = t_pre - cool
            avg = background_sst(lat, 0)
            lat_s = lat if not south else -lat
            lon_e = lon if lon <= 180 else lon - 360
            row = {
                "Basin": stem.split("_hurricane")[0], "No_cyclone": id_in_year[y],
                "Time": (t0 + pd.Timedelta(hours=6 * i)).strftime("%Y-%m-%d %H:%M:%S"),
                "Lat": f"{round(abs(lat_s) * 10)}{'S' if lat_s < 0 else 'N'}",
                "Lon": f"{round(abs(lon_e) * 10)}{'W' if lon_e < 0 else 'E'}",
                "lat_tenth": round(abs(lat_s) * 10), "lon_tenth": round((lon % 360) * 10),
                "SST": sst0, "AVG_SST": avg, "RSST": sst0 - avg, "Speed(knots)": v,
                "Month": month, "Season": SEASON[month],
                "Saffir_Simpson_Category": 1 if v < 82 else 2 if v < 95 else 3 if v < 112 else 4 if v < 136 else 5,
            }
            row.update({f"SST_before_{k}": before[k - 1] for k in range(1, 16)})
            row.update({f"SST_after_{k}": after[k - 1] for k in range(1, 16)})
            rows.append(row)
            step = speed * 6  # km in 6 h
            heading += np.radians(rng.normal(-3, 4))  # slow recurvature
            dlat = step * np.cos(heading) / 111 * (-1)  # moving away from the equator
            lat = min(lat + abs(dlat), 35)
            lon = lon + step * np.sin(heading) / (111 * np.cos(np.radians(lat)))
    df = pd.DataFrame(rows)
    sst_cols = [c for c in df.columns if c.startswith("SST")]
    mask = rng.random((len(df), len(sst_cols))) < 0.01
    df[sst_cols] = df[sst_cols].mask(mask)
    return df


def make(out_dir: Path, effect: bool = True, seed: int = 0, scale: float = 1.0) -> dict:
    rng = np.random.default_rng(seed)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    for stem, (n, la, lo, south) in BASINS.items():
        n = max(30, int(n * scale))
        make_basin(stem, n, la, lo, south, effect, rng).to_csv(out_dir / f"{stem}.csv", index=False)
        counts[stem] = n
    return counts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("tmp/synthetic"))
    ap.add_argument("--null", action="store_true", help="no storm-dependent cooling (H1 false)")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    print(make(a.out, effect=not a.null, seed=a.seed))
