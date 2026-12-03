"""
Load and clean the merged Cyclone-SST CSVs (Wu & Chandra, 2026).

The column names of the original files are not fully documented, so every
column is detected defensively and the result is normalised to:

    storm_id, basin, time, lat, lon, vmax (kt), cat,
    sst_0 (in-storm SST), sst_b1..sst_b15 (k days before), sst_a1..sst_a15 (k days after),
    avg_sst, rsst, trans_speed (km/h)

Run `python3 -m src.load_data` to print a data audit.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from src import config

# Filled by load_basin(): which raw columns were used, and how many values were masked
LOAD_REPORT: dict = {}

LAG_RE = re.compile(r"^sst[_ ]?(before|after)[_ ]?(\d+)$", re.IGNORECASE)


# --------------------------------------------------------------------------- helpers
def _find_col(df: pd.DataFrame, candidates: list[str], prefixes: tuple[str, ...] = ()) -> str | None:
    """Return the first column whose lower-cased name matches a candidate or prefix."""
    lower = {c.lower().strip(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower:
            return lower[cand.lower()]
    for c in df.columns:
        if c.lower().strip().startswith(prefixes) and prefixes:
            return c
    return None


def _parse_coord(s: pd.Series, kind: str) -> pd.Series:
    """Parse JTWC-style coordinates ('152S', '1234E') or plain numbers into degrees."""
    if pd.api.types.is_numeric_dtype(s):
        out = s.astype(float)
        limit = 90 if kind == "lat" else 360
        if out.abs().max() > limit:  # stored in tenths of degree
            out = out / 10.0
        return out
    txt = s.astype(str).str.strip().str.upper()
    num = pd.to_numeric(txt.str.extract(r"(-?\d+\.?\d*)")[0], errors="coerce")
    hemi = txt.str.extract(r"([NSEW])$")[0]
    if not txt.str.contains(r"\.").any():  # '152S' -> 15.2
        num = num / 10.0
    sign = np.where(hemi.isin(["S", "W"]), -1.0, 1.0)
    return num * sign


def _parse_time(s: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(s) or s.astype(str).str.fullmatch(r"\d{10}").all():
        return pd.to_datetime(s.astype("int64").astype(str), format="%Y%m%d%H", errors="coerce")
    return pd.to_datetime(s, errors="coerce")


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance; correct across the dateline."""
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


# --------------------------------------------------------------------------- main loader
def load_basin(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path)
    basin = config.BASIN_FROM_FILE.get(path.stem, path.stem)
    out = pd.DataFrame(index=raw.index)
    out["basin"] = basin

    # --- identifiers & time
    id_col = _find_col(raw, ["No_cyclone", "no_cyclone", "ID", "storm_id", "SID"])
    if id_col is None:
        raise KeyError(f"{path.name}: no cyclone ID column found in {list(raw.columns)[:20]}")
    out["raw_id"] = raw[id_col].astype(str)
    time_col = _find_col(raw, ["Time", "time", "datetime", "ISO_TIME"])
    out["time"] = _parse_time(raw[time_col])

    # --- position (prefer numeric columns)
    lat_col = _find_col(raw, ["lat_tenth", "Lat", "lat", "latitude"])
    lon_col = _find_col(raw, ["lon_tenth", "Lon", "lon", "longitude"])
    out["lat"] = _parse_coord(raw[lat_col], "lat")
    out["lon"] = _parse_coord(raw[lon_col], "lon")
    # The numeric lat column does not store the hemisphere reliably -> set it from the basin
    # (all four basins lie entirely in one hemisphere).
    out["lat"] = -out["lat"].abs() if basin in config.SOUTHERN_BASINS else out["lat"].abs()

    # --- intensity
    v_col = _find_col(raw, ["Speed(knots)", "Speed (knots)", "Speed", "vmax", "wind"], prefixes=("speed", "wind"))
    out["vmax"] = pd.to_numeric(raw[v_col], errors="coerce")
    bad_v = (out["vmax"] < 0) | (out["vmax"] > 250)  # e.g. -999 / 9999 = missing in JTWC-style files
    n_bad_v = int(bad_v.sum())
    out.loc[bad_v, "vmax"] = np.nan

    # --- SST columns
    out["sst_0"] = pd.to_numeric(raw[_find_col(raw, ["SST", "sst"])], errors="coerce")
    for c in raw.columns:
        m = LAG_RE.match(c.strip())
        if m:
            prefix = "sst_b" if m.group(1).lower() == "before" else "sst_a"
            out[f"{prefix}{int(m.group(2))}"] = pd.to_numeric(raw[c], errors="coerce")
    for name, cands in {"avg_sst": ["AVG_SST", "avg_sst"], "rsst": ["RSST", "rsst"]}.items():
        col = _find_col(raw, cands)
        out[name] = pd.to_numeric(raw[col], errors="coerce") if col else np.nan

    sst_cols = [c for c in out.columns if c.startswith(("sst_", "avg_sst"))]
    if out["sst_0"].median() > 100:  # Kelvin -> Celsius
        out[sst_cols] = out[sst_cols] - 273.15
    sst_cols = [c for c in out.columns if c.startswith(("sst_", "avg_sst"))]
    bad_sst = (out[sst_cols] < -3) | (out[sst_cols] > 40)  # sentinel values (e.g. -999)
    n_bad_sst = int(bad_sst.to_numpy().sum())
    out[sst_cols] = out[sst_cols].mask(bad_sst)
    if out["rsst"].isna().all():
        out["rsst"] = out["sst_0"] - out["avg_sst"]
    else:
        out.loc[(out["rsst"].abs() > 15), "rsst"] = np.nan

    LOAD_REPORT[basin] = {
        "file": path.name, "rows": len(raw),
        "columns_used": {"id": id_col, "time": time_col, "lat": lat_col, "lon": lon_col, "vmax": v_col},
        "n_sst_lag_columns": sum(c.startswith(("sst_b", "sst_a")) for c in out.columns),
        "vmax_raw_min_max": [float(pd.to_numeric(raw[v_col], errors="coerce").min()),
                             float(pd.to_numeric(raw[v_col], errors="coerce").max())],
        "masked_invalid_vmax": n_bad_v,
        "masked_invalid_sst_values": n_bad_sst,
        "unparsed_time": int(out["time"].isna().sum()),
    }
    return out


def _assign_storm_ids(df: pd.DataFrame) -> pd.DataFrame:
    """storm_id = basin | raw ID | segment.

    A new segment (= new storm) starts after a > 72 h gap or a position jump
    > 600 km between consecutive records (impossible for one storm in 6 h).
    Protects against IDs re-used across seasons.
    """
    df = df.sort_values(["basin", "raw_id", "time"]).reset_index(drop=True)
    g = df.groupby(["basin", "raw_id"])
    gap_h = g["time"].diff().dt.total_seconds() / 3600
    jump_km = haversine_km(g["lat"].shift(), g["lon"].shift(), df["lat"], df["lon"])
    new = gap_h.isna() | (gap_h > config.MAX_GAP_HOURS) | (jump_km > config.MAX_JUMP_KM)
    seg = new.groupby([df["basin"], df["raw_id"]]).cumsum()
    df["storm_id"] = df["basin"] + "|" + df["raw_id"] + "|" + seg.astype(int).astype(str)
    return df


def load_all(data_dir: Path = config.DATA_DIR) -> pd.DataFrame:
    files = sorted(Path(data_dir).glob("*_SST.csv"))
    if not files:
        raise FileNotFoundError(f"No *_SST.csv in {data_dir}. Run cyclone_tutorial/cyclone_merge_script.py first.")
    df = pd.concat([load_basin(f) for f in files], ignore_index=True)
    df = df.dropna(subset=["time", "vmax", "lat", "lon"])
    df = _assign_storm_ids(df)
    df = df.drop_duplicates(["storm_id", "time"]).sort_values(["storm_id", "time"]).reset_index(drop=True)

    df["cat"] = pd.cut(df["vmax"], config.SS_BINS, labels=config.SS_LABELS).astype(float)
    if df["cat"].isna().any():  # should not happen after cleaning; never crash on it
        df = df[df["cat"].notna()].copy()
    df["cat"] = df["cat"].astype(int)
    g = df.groupby("storm_id")
    dist = haversine_km(g["lat"].shift(), g["lon"].shift(), df["lat"], df["lon"])
    dt_h = g["time"].diff().dt.total_seconds() / 3600
    df["trans_speed"] = dist / dt_h.replace(0, np.nan)
    df["year"] = df["time"].dt.year
    return df


def audit(df: pd.DataFrame) -> dict:
    """Facts about the data, to report in the paper and to catch loading errors."""
    storms = df.groupby("basin")["storm_id"].nunique()
    lag_cols = [c for c in df.columns if re.fullmatch(r"sst_[ab]\d+", c)]
    return {
        "loading": LOAD_REPORT,
        "n_records": int(len(df)),
        "n_storms_total": int(df["storm_id"].nunique()),
        "n_storms_by_basin": storms.to_dict(),
        "paper_storm_counts": config.PAPER_STORM_COUNTS,
        "time_range": [str(df["time"].min()), str(df["time"].max())],
        "lat_range": [float(df["lat"].min()), float(df["lat"].max())],
        "lon_range": [float(df["lon"].min()), float(df["lon"].max())],
        "vmax_range_kt": [float(df["vmax"].min()), float(df["vmax"].max())],
        "sst_0_range_C": [float(df["sst_0"].min()), float(df["sst_0"].max())],
        "n_lag_columns": len(lag_cols),
        "frac_missing_sst_0": float(df["sst_0"].isna().mean()),
        "frac_missing_any_lag": float(df[lag_cols].isna().any(axis=1).mean()) if lag_cols else None,
        "records_per_storm_median": float(df.groupby("storm_id").size().median()),
        "category_counts_records": df["cat"].value_counts().sort_index().to_dict(),
    }


if __name__ == "__main__":
    import json
    data = load_all()
    print(json.dumps(audit(data), indent=2, default=str))
