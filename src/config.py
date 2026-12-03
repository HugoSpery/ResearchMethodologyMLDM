"""

For paths and constants shared by all scripts.

All paths are relative to the repository root, so run scripts from there:
    python3 -m src.h1_prestorm_sst
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = Path(os.environ.get("CYCLONE_DATA_DIR", ROOT / "cyclone_tutorial" / "data" / "cyclone_merged"))
OUTPUT_ROOT = Path(os.environ.get("CYCLONE_OUTPUT_DIR", ROOT))  # where results/ and figures/ go
TMP_DIR = ROOT / "tmp"
RESULTS_DIR = OUTPUT_ROOT / "results"
FIGURES_DIR = OUTPUT_ROOT / "figures"

# File stem -> readable basin name
BASIN_FROM_FILE = {
    "North_Indian_hurricane_SST": "North Indian",
    "North_westpacificocean_hurricane_SST": "Northwest Pacific",
    "South_indian_hurricane_SST": "South Indian",
    "South_pacific_hurricane_SST": "South Pacific",
}
SOUTHERN_BASINS = {"South Indian", "South Pacific"}

# Number of cyclones reported in the paper (Table 1), used as a sanity check
PAPER_STORM_COUNTS = {
    "South Indian": 670,
    "North Indian": 564,
    "Northwest Pacific": 405,
    "South Pacific": 391,
}

# A new storm starts when two consecutive records of the same ID are > 72 h apart
# (protects against IDs that are re-used every season).
MAX_GAP_HOURS = 72
MAX_JUMP_KM = 600  # ... or when the position jumps > 600 km between consecutive records

# Standard Saffir-Simpson scale (1-min sustained wind, knots).
# -1 = tropical depression, 0 = tropical storm, 1..5 = hurricane categories.
SS_BINS = [-1, 33, 63, 82, 95, 112, 136, 10_000]
SS_LABELS = [-1, 0, 1, 2, 3, 4, 5]

# Hypothesis 1: lag (days before the observation) declared a priori as primary.
# 5 days = middle of the 3-7 day "pre-storm" window; the others are exploratory.
H1_PRIMARY_LAG = 5
H1_LAGS = [1, 2, 3, 5, 7, 10, 15]

SEED = 42
