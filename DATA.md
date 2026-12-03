# Data guide

> **TL;DR — for this project you only need `cyclone_tutorial/data/cyclone_merged/*.csv`.**
> The big NetCDF file is only needed if we want to re-extract SST differently (e.g. averaged over a box instead of a single point). Don't load it unless you have to.

Source: Wu & Chandra (2026), *Cyclone-SST dataset* — [GitHub](https://github.com/sydney-machine-learning/cyclonedata-SST-GCM) · [Zenodo](https://zenodo.org/records/15485947) (~24.6 GB in total).
Built by `cyclone_tutorial/cyclone_merge_script.py`.

---

## 1. What's in `cyclone_tutorial/data/`

| Folder | Content | Needed? |
|---|---|---|
| `sst_parts/` | `SST_data.7z.001–003`: the SST NetCDF split into a 7z archive (download step) | ❌ Not after extraction. Safe to delete to free disk space |
| `sst_extracted/SST_data.nc` | **The huge file.** NOAA OI-SST v2.1, daily, 0.25° × 0.25° global grid, variable `sst` | ⚠️ Only for re-extracting SST |
| `cyclone/*.csv` | Raw JTWC best-track records, one file per basin, every 6 h | ❌ Already included in the merged files |
| `cyclone_merged/*_SST.csv` | Raw tracks **+ SST columns**: our working data | ✅ **Use this** |

To check sizes: `du -sh cyclone_tutorial/data/*`

**4 basins, 2,030 cyclones:** South Indian (670) · North Indian (564) · Northwest Pacific (405) · South Pacific (391)

---

## 2. Columns of `cyclone_merged/*_SST.csv`

**One row = one 6-hourly observation of a cyclone, not one cyclone.**

| Column | Meaning | Unit |
|---|---|---|
| `Basin` | Ocean basin | – |
| `No_cyclone` | Cyclone ID (check whether it's unique across basins → see §3) | – |
| `Time` | Observation time (JTWC) | datetime |
| `Lat`, `Lon` | Position (possibly JTWC text format) | – |
| `lat_tenth`, `lon_tenth` | Position as numbers → **use these** | degrees |
| `SST` | SST at the nearest grid point, **at the time of the observation** (i.e. under the storm) | °C |
| `AVG_SST` | Mean SST for that month and location | °C |
| `RSST` | `SST − AVG_SST` (anomaly) | °C |
| `Speed(knots)` *(verify the exact spelling)* | Max sustained 1-min wind at the centre | knots |
| `Month`, `Season` | Month; season (`DJF`, `MAM`, `JJA`, `SON`) | – |
| `Saffir_Simpson_Category` | Category 1–5 derived from wind speed | – |
| `SST_before_1` … `SST_before_15` | SST at the **same point**, *i* days **before** this observation | °C |
| `SST_after_1` … `SST_after_15` | SST at the same point, *i* days **after** this observation | °C |

---

## 3. Gotchas (read before analysing)

1. **Rows are not independent.** Each storm has many rows. For statistics, use one row per storm (e.g. at lifetime maximum intensity, LMI), or cross-validate grouped by storm.
2. **Storm ID** = `Basin + "_" + No_cyclone`, in case IDs repeat across basins.
3. **`SST` is measured under the storm**, so it's partly cooled by the storm itself. That's the bias our H1 tests. `SST_before_k` is the clean "pre-storm" value. Prefer k ≥ 3, because for slow or looping storms `SST_before_1` may already be cooled.
4. **The before/after windows are relative to each row**, not to cyclone genesis (the paper's wording is misleading).
5. **Category labels:** the original code seems to put everything below 82 kt into Cat 1, including tropical depressions and tropical storms. **Recompute with the standard scale:** TD < 34 · TS 34–63 · C1 64–82 · C2 83–95 · C3 96–112 · C4 113–136 · C5 ≥ 137 kt.
6. **Missing SST** shows up as NaN wherever the lookup failed. Count these rows, then drop them.
7. **Longitude convention** (0–360 vs −180–180): check it, especially for the South Pacific, which crosses the dateline.
8. **Time span:** the paper is inconsistent (1971/1979/1981 to 2021/2024). Report what the data actually contains (`df.Time.min()`, `df.Time.max()`).

---

## 4. Quick start

```python
import glob
import numpy as np
import pandas as pd

files = glob.glob("cyclone_tutorial/data/cyclone_merged/*_SST.csv")
df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

SPEED = next(c for c in df.columns if c.lower().startswith("speed"))  # robust to spelling
df["Time"] = pd.to_datetime(df["Time"])
df["storm_id"] = df["Basin"].astype(str) + "_" + df["No_cyclone"].astype(str)
df = df.sort_values(["storm_id", "Time"])

# Standard Saffir-Simpson (0 = TD/TS)
df["cat"] = pd.cut(df[SPEED], [-1, 63, 82, 95, 112, 136, 999], labels=[0, 1, 2, 3, 4, 5]).astype(int)

# Translation speed (km/h) between consecutive 6-h fixes
def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))

g = df.groupby("storm_id")
df["trans_speed"] = haversine(g["lat_tenth"].shift(), g["lon_tenth"].shift(),
                              df["lat_tenth"], df["lon_tenth"]) / 6

# One row per storm, at lifetime maximum intensity (LMI)
lmi = df.loc[g[SPEED].idxmax()].reset_index(drop=True)
print(lmi.shape, df.Time.min(), df.Time.max())
```

Sanity check: `head -3 cyclone_tutorial/data/cyclone_merged/South_indian_hurricane_SST.csv`

---

## 5. If you really need the NetCDF

Open it **lazily** (never call `.load()` on the whole thing):

```python
import xarray as xr
ds = xr.open_dataset("cyclone_tutorial/data/sst_extracted/SST_data.nc", chunks={"time": 365})
print(ds)  # dims, coordinate names, units (the merge script converts K → °C)

# One point
ds["sst"].sel(lat=-15.0, lon=55.0, time="2010-02-01", method="nearest").load()

# Many points at once (vectorised): pass xr.DataArray indexers sharing one dimension
pts = xr.Dataset({"lat": ("p", lmi.lat_tenth), "lon": ("p", lmi.lon_tenth), "time": ("p", lmi.Time)})
vals = ds["sst"].sel(lat=pts.lat, lon=pts.lon, time=pts.time, method="nearest").load()
```

Use cases: SST averaged over a box (e.g. ±1° around the storm), or SST at a fixed lag before **genesis**.
