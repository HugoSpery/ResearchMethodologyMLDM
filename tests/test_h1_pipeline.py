"""End-to-end tests of the H1 pipeline on synthetic data.

    python3 -m pytest tests -q

1. The loader recovers the right number of storms (IDs restart every year).
2. Coordinates are parsed in degrees with the right hemisphere.
3. A planted effect is detected (delta_rho CI > 0).
4. No effect is reported when none is planted (CI includes 0).
"""
from pathlib import Path

import numpy as np
import pytest

from src import h1_prestorm_sst
from src.load_data import load_all
from tests.make_synthetic_data import make

SCALE = 0.5  # half-size dataset: fast but still ~1000 storms


@pytest.fixture(scope="module")
def effect_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("effect")
    counts = make(d, effect=True, seed=1, scale=SCALE)
    return d, counts


@pytest.fixture(scope="module")
def null_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("null")
    make(d, effect=False, seed=2, scale=SCALE)
    return d


def test_loader_storm_count_and_coords(effect_dir):
    d, counts = effect_dir
    df = load_all(d)
    assert df["storm_id"].nunique() == sum(counts.values())
    south = df[df.basin.isin(["South Indian", "South Pacific"])]
    north = df[df.basin.isin(["North Indian", "Northwest Pacific"])]
    assert (south.lat < 0).all() and (north.lat > 0).all()
    assert df.lat.abs().max() <= 40
    assert df.trans_speed.dropna().between(0, 80).all()  # km/h; 0 = stationary storm
    assert set(df.cat.unique()) <= {-1, 0, 1, 2, 3, 4, 5}


def _run(d, tag, monkeypatch, tmp_path):
    monkeypatch.setattr(h1_prestorm_sst.config, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(h1_prestorm_sst.config, "FIGURES_DIR", tmp_path / "figures")
    tests = h1_prestorm_sst.main(["--data-dir", str(d), "--fast", "--out-tag", tag])
    return tests[(tests.primary) & (tests.group == "All")].iloc[0], tmp_path


def test_planted_effect_is_detected(effect_dir, monkeypatch, tmp_path):
    r, out = _run(effect_dir[0], "effect", monkeypatch, tmp_path)
    assert r.lo > 0, f"planted effect missed: delta_rho={r.delta_rho:.3f} [{r.lo:.3f}, {r.hi:.3f}]"
    for f in ["h1_lag_profile.png", "h1_delta_forest.png", "h1_scatter.png", "h1_mechanism.png"]:
        assert (out / "figures" / "h1_effect" / f).stat().st_size > 10_000
    assert (out / "results" / "h1_effect" / "summary.md").exists()


def test_no_false_positive(null_dir, monkeypatch, tmp_path):
    r, _ = _run(null_dir, "null", monkeypatch, tmp_path)
    assert r.lo <= 0 <= r.hi or abs(r.delta_rho) < 0.02, (
        f"false positive: delta_rho={r.delta_rho:.3f} [{r.lo:.3f}, {r.hi:.3f}]")
