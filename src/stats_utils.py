"""
Statistics helpers: bootstrap CIs, paired comparisons, grouped cross-validation.

Everything resamples whole storms, never individual 6-hourly records.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata
from sklearn.base import clone
from sklearn.metrics import mean_squared_error, r2_score


def _rowwise_pearson(a: np.ndarray, b: np.ndarray) -> np.ndarray: #compute Pearson correlation
    #reminder: Pearson measures how closely two variables follow a straight-line relationship 
    a = a - a.mean(axis=1, keepdims=True)
    b = b - b.mean(axis=1, keepdims=True)
    return (a * b).sum(axis=1) / np.sqrt((a * a).sum(axis=1) * (b * b).sum(axis=1))


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    #Spearman's rank x and y
    #according to how consistently the variables change together 
    return float(_rowwise_pearson(rankdata(x)[None], rankdata(y)[None])[0])


def boot_indices(n: int, n_boot: int, rng: np.random.Generator) -> np.ndarray:
    #for bootstrap resampling
    return rng.integers(0, n, size=(n_boot, n))


def spearman_boot(x, y, idx: np.ndarray) -> dict:
    """
    Spearman rho with a percentile bootstrap 95% CI (resampling rows = storms).

    Rows with a NaN in x or y are dropped (new bootstrap indices are drawn).
    """
    #Spearman's rank correlation
    #bootstrap 95% confidence interval
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = ~(np.isnan(x) | np.isnan(y))
    if not ok.all():
        x, y = x[ok], y[ok]
        idx = boot_indices(len(x), idx.shape[0], np.random.default_rng(len(x)))
    rho = spearman(x, y)
    reps = _rowwise_pearson(rankdata(x[idx], axis=1), rankdata(y[idx], axis=1))
    lo, hi = np.nanpercentile(reps, [2.5, 97.5])
    return {"rho": rho, "lo": float(lo), "hi": float(hi), "n": len(x)}


def paired_spearman_diff(x_new, x_ref, y, idx: np.ndarray) -> dict:
    """rho(x_new, y) - rho(x_ref, y), with a paired bootstrap CI and two-sided p-value."""
    #compares how stringly x_new and x_ref each correlate with the same outcome y
    x_new, x_ref, y = (np.asarray(v, float) for v in (x_new, x_ref, y))
    d = spearman(x_new, y) - spearman(x_ref, y)
    ry = rankdata(y[idx], axis=1)
    reps = _rowwise_pearson(rankdata(x_new[idx], axis=1), ry) - _rowwise_pearson(rankdata(x_ref[idx], axis=1), ry)
    lo, hi = np.nanpercentile(reps, [2.5, 97.5])
    p = 2 * min((reps <= 0).mean(), (reps >= 0).mean())
    return {"delta_rho": d, "lo": float(lo), "hi": float(hi), "p_boot": float(max(p, 1 / len(reps))), "n": len(y)}


def partial_spearman(x, y, Z) -> float:
    """Spearman correlation of x and y after removing the linear effect of ranked controls Z."""
    rx, ry = rankdata(x), rankdata(y)
    RZ = np.column_stack([np.ones(len(x))] + [rankdata(z) for z in np.atleast_2d(Z.T)])
    res_x = rx - RZ @ np.linalg.lstsq(RZ, rx, rcond=None)[0]
    res_y = ry - RZ @ np.linalg.lstsq(RZ, ry, rcond=None)[0]
    return float(np.corrcoef(res_x, res_y)[0, 1])


def paired_partial_diff(x_new, x_ref, y, Z, n_boot: int, rng: np.random.Generator) -> dict:
    #compares partial Spearman correlations of x_new and x_ref with y, controlling for Z.
    x_new, x_ref, y, Z = (np.asarray(v, float) for v in (x_new, x_ref, y, Z))
    d = partial_spearman(x_new, y, Z) - partial_spearman(x_ref, y, Z)
    reps = np.empty(n_boot)
    for b in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        reps[b] = partial_spearman(x_new[i], y[i], Z[i]) - partial_spearman(x_ref[i], y[i], Z[i])
    lo, hi = np.nanpercentile(reps, [2.5, 97.5])
    p = 2 * min((reps <= 0).mean(), (reps >= 0).mean())
    return {"delta_partial_rho": d, "lo": float(lo), "hi": float(hi), "p_boot": float(max(p, 1 / n_boot))}


def group_folds(groups: np.ndarray, n_splits: int, rng: np.random.Generator) -> list[np.ndarray]:
    """Random fold assignment at the group (storm) level."""
    uniq = np.unique(groups)
    fold_of = dict(zip(rng.permutation(uniq), np.arange(len(uniq)) % n_splits))
    f = np.array([fold_of[g] for g in groups])
    return [np.where(f == k)[0] for k in range(n_splits)]


def repeated_group_cv(models: dict, X_sets: dict, y, groups, n_splits=5, n_repeats=10, seed=0) -> list[dict]:
    """Same folds for every (model, feature set) -> differences are paired.

    Returns one row per (repeat, model, feature set) with out-of-sample R2 and RMSE.
    """
    y = np.asarray(y, float)
    rows = []
    for r in range(n_repeats):
        folds = group_folds(np.asarray(groups), n_splits, np.random.default_rng(seed + r))
        for m_name, model in models.items():
            for x_name, X in X_sets.items():
                X = np.asarray(X, float).reshape(len(y), -1)
                pred = np.empty_like(y)
                for test in folds:
                    train = np.setdiff1d(np.arange(len(y)), test)
                    est = clone(model).fit(X[train], y[train])
                    pred[test] = est.predict(X[test])
                rows.append({
                    "repeat": r, "model": m_name, "features": x_name,
                    "r2": r2_score(y, pred), "rmse": mean_squared_error(y, pred) ** 0.5,
                })
    return rows
