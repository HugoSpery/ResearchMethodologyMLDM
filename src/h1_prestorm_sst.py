"""Hypothesis 1 — pre-storm SST vs in-storm SST as a predictor of cyclone intensity.

H1: SST measured k days BEFORE the storm reaches a location (pre-storm SST) is
more strongly associated with the storm's intensity than the SST measured
WHILE the storm is there (in-storm SST, the variable used by Wu & Chandra
2026), because cyclones cool the ocean beneath them and stronger storms cool
it more, which attenuates the in-storm relationship.

Unit of analysis: one row per storm, at lifetime maximum intensity (LMI).
Primary test (declared a priori): delta_rho = rho(SST_b5, Vmax) - rho(SST_0, Vmax),
paired bootstrap over storms, H1 supported if the 95% CI is entirely > 0.

Outputs:
    results/h1/*.csv, results/h1/summary.md, results/h1/table_h1.tex
    figures/h1/*.png

Usage (from the repository root):
    python3 -m src.h1_prestorm_sst                    # real data
    python3 -m src.h1_prestorm_sst --fast             # quick run (fewer bootstraps, no SVR)
    python3 -m src.h1_prestorm_sst --data-dir tmp/synthetic --out-tag synthetic
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

from src import config
from src.features import storm_table
from src.load_data import audit, load_all
from src.stats_utils import (
    boot_indices,
    paired_partial_diff,
    paired_spearman_diff,
    repeated_group_cv,
    spearman,
    spearman_boot,
)

BASIN_ORDER = ["All", "South Indian", "North Indian", "Northwest Pacific", "South Pacific"]


def groups_of(df: pd.DataFrame):
    yield "All", df
    for b in BASIN_ORDER[1:]:
        sub = df[df["basin"] == b]
        if len(sub) >= 20:
            yield b, sub


def holm(pvals: list[float]) -> list[float]:
    p = np.asarray(pvals)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(running, 1.0)
    return adj.tolist()


# --------------------------------------------------------------------------- analyses
def baseline_record_level(rec: pd.DataFrame, n_boot: int, rng) -> pd.DataFrame:
    """Paper-style analysis (all 6-hourly records, in-storm SST) + honest uncertainty.

    Compares the CI width you get when treating records as independent (naive)
    with the CI from resampling whole storms (block bootstrap).
    """
    rows = []
    for name, d in groups_of(rec.dropna(subset=["sst_0"])):
        x, y = d["sst_0"].to_numpy(), d["vmax"].to_numpy()
        lin = LinearRegression().fit(x[:, None], y)
        naive = spearman_boot(x, y, boot_indices(len(x), min(n_boot, 500), rng))
        storms = d["storm_id"].to_numpy()
        uniq, inv = np.unique(storms, return_inverse=True)
        members = [np.where(inv == k)[0] for k in range(len(uniq))]
        block = []
        for _ in range(min(n_boot, 500)):
            pick = rng.integers(0, len(uniq), len(uniq))
            i = np.concatenate([members[k] for k in pick])
            block.append(spearman(x[i], y[i]))
        rows.append({
            "group": name, "n_records": len(d), "n_storms": len(uniq),
            "pearson_r": float(np.corrcoef(x, y)[0, 1]), "spearman_rho": naive["rho"],
            "slope_kt_per_C": float(lin.coef_[0]), "r2_in_sample": float(lin.score(x[:, None], y)),
            "ci_naive_lo": naive["lo"], "ci_naive_hi": naive["hi"],
            "ci_block_lo": float(np.percentile(block, 2.5)), "ci_block_hi": float(np.percentile(block, 97.5)),
        })
    out = pd.DataFrame(rows)
    out["ci_width_ratio_block_over_naive"] = (out.ci_block_hi - out.ci_block_lo) / (out.ci_naive_hi - out.ci_naive_lo)
    return out


def lag_profile(st: pd.DataFrame, n_boot: int, rng) -> pd.DataFrame:
    """Spearman rho(SST at lag, Vmax) for lag = -15..+15 days (negative = before)."""
    rows = []
    for name, d in groups_of(st):
        idx = boot_indices(len(d), n_boot, rng)
        for lag in range(-15, 16):
            col = "sst_0" if lag == 0 else (f"sst_b{-lag}" if lag < 0 else f"sst_a{lag}")
            if col not in d:
                continue
            ok = d[col].notna().to_numpy()
            if ok.all():
                res = spearman_boot(d[col], d["vmax"], idx)
            else:  # pairwise-complete sample for this lag
                dd = d[ok]
                res = spearman_boot(dd[col], dd["vmax"], boot_indices(len(dd), n_boot, rng))
            rows.append({"group": name, "lag_days": lag, "column": col, **res})
    return pd.DataFrame(rows)


def h1_tests(st: pd.DataFrame, n_boot: int, n_boot_partial: int, rng) -> pd.DataFrame:
    """Paired comparison of each pre-storm lag against in-storm SST."""
    rows = []
    for name, d in groups_of(st):
        idx = boot_indices(len(d), n_boot, rng)
        Z = d[["abs_lat", "year"]].to_numpy(float)
        for k in config.H1_LAGS:
            col = f"sst_b{k}"
            if col not in d:
                continue
            raw = paired_spearman_diff(d[col], d["sst_0"], d["vmax"], idx)
            part = paired_partial_diff(d[col], d["sst_0"], d["vmax"], Z, n_boot_partial, rng)
            rows.append({
                "group": name, "lag_days": k, "primary": k == config.H1_PRIMARY_LAG,
                "rho_in_storm": spearman(d["sst_0"], d["vmax"]), "rho_pre_storm": spearman(d[col], d["vmax"]),
                **raw, **{f"partial_{a}": b for a, b in part.items()},
            })
    out = pd.DataFrame(rows)
    # Holm correction over the exploratory (non-primary) lags, per group
    out["p_holm_exploratory"] = np.nan
    for g, sub in out[~out.primary].groupby("group"):
        out.loc[sub.index, "p_holm_exploratory"] = holm(sub["p_boot"].tolist())
    return out


def cv_predictive(st: pd.DataFrame, n_repeats: int, use_svr: bool, seed: int) -> pd.DataFrame:
    """Out-of-sample R2 / RMSE with storm-level folds; identical folds across feature sets."""
    k = config.H1_PRIMARY_LAG
    models = {"linear": LinearRegression()}
    if use_svr:
        svr = make_pipeline(StandardScaler(), SVR(kernel="rbf", gamma="scale"))
        grid = {"svr__C": [1, 10, 100], "svr__epsilon": [2.0]}
        models["svr"] = GridSearchCV(svr, grid, cv=3, scoring="neg_mean_squared_error")
    rows = []
    for name, d in groups_of(st):
        X_sets = {
            "in-storm SST": d[["sst_0"]],
            "pre-storm SST (3 d)": d[["sst_b3"]],
            f"pre-storm SST ({k} d)": d[[f"sst_b{k}"]],
            "pre-storm SST (7 d)": d[["sst_b7"]],
            "in-storm SST + |lat| + year": d[["sst_0", "abs_lat", "year"]],
            f"pre-storm SST ({k} d) + |lat| + year": d[[f"sst_b{k}", "abs_lat", "year"]],
        }
        res = repeated_group_cv({"linear": models["linear"]}, X_sets, d["vmax"], d["storm_id"],
                                n_splits=5, n_repeats=n_repeats, seed=seed)
        if "svr" in models:  # slow: fewer repeats, same folds as the first linear repeats
            res += repeated_group_cv({"svr": models["svr"]}, X_sets, d["vmax"], d["storm_id"],
                                     n_splits=5, n_repeats=min(n_repeats, 3), seed=seed)
        for r in res:
            r["group"] = name
        rows += res
    return pd.DataFrame(rows)


def mechanism(st: pd.DataFrame, n_boot: int, rng) -> pd.DataFrame:
    """Is the in-storm SST biased low for strong storms? (the mechanism behind H1)."""
    rows = []
    for name, d in groups_of(st):
        idx = boot_indices(len(d), n_boot, rng)
        for col, label in [("insitu_minus_pre", f"SST_0 - SST_b{config.H1_PRIMARY_LAG} vs Vmax"),
                           ("cold_wake", "SST_a3 - SST_b3 vs Vmax")]:
            if col in d:
                rows.append({"group": name, "test": label, **spearman_boot(d[col], d["vmax"], idx),
                             "mean_C": float(d[col].mean())})
        if "cold_wake" in d:
            rows.append({"group": name, "test": "SST_a3 - SST_b3 vs translation speed",
                         **spearman_boot(d["cold_wake"], d["mean_trans_speed"], idx),
                         "mean_C": float(d["cold_wake"].mean())})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- figures
def plot_lag_profile(prof: pd.DataFrame, path: Path):
    groups = [g for g in BASIN_ORDER if g in prof.group.unique()]
    fig, axes = plt.subplots(1, len(groups), figsize=(3.2 * len(groups), 3.2), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, g in zip(axes, groups):
        p = prof[prof.group == g].sort_values("lag_days")
        ax.axvspan(0, 15.5, color="0.92", zorder=0)
        ax.axvline(0, color="0.4", lw=0.8, ls="--")
        ax.axhline(0, color="0.6", lw=0.6)
        ax.fill_between(p.lag_days, p.lo, p.hi, alpha=0.25, color="C0", lw=0)
        ax.plot(p.lag_days, p.rho, color="C0", lw=1.8)
        ax.scatter([0], p.loc[p.lag_days == 0, "rho"], color="C3", zorder=3, s=25, label="in-storm (paper)")
        ax.scatter([-config.H1_PRIMARY_LAG], p.loc[p.lag_days == -config.H1_PRIMARY_LAG, "rho"],
                   color="C2", zorder=3, s=25, label=f"pre-storm ({config.H1_PRIMARY_LAG} d)")
        ax.set_title(f"{g} (n={int(p.n.max())})", fontsize=10)
        ax.set_xlabel("days relative to observation")
    axes[0].set_ylabel("Spearman ρ (SST, intensity at LMI)")
    axes[0].legend(fontsize=7, loc="lower left")
    fig.text(0.99, 0.01, "grey = after storm passage", ha="right", fontsize=7, color="0.4")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_delta_forest(tests: pd.DataFrame, path: Path):
    groups = [g for g in BASIN_ORDER if g in tests.group.unique()]
    fig, ax = plt.subplots(figsize=(6.5, 0.5 + 0.9 * len(groups)))
    lags = sorted(int(k) for k in tests.lag_days.unique())
    offs = np.linspace(-0.3, 0.3, len(lags))
    for gi, g in enumerate(groups):
        for li, k in enumerate(lags):
            r = tests[(tests.group == g) & (tests.lag_days == k)]
            if r.empty:
                continue
            r = r.iloc[0]
            y = gi + offs[li]
            color = "C2" if k == config.H1_PRIMARY_LAG else "0.5"
            ax.errorbar(r.delta_rho, y, xerr=[[r.delta_rho - r.lo], [r.hi - r.delta_rho]], fmt="o",
                        color=color, ms=4 if k == config.H1_PRIMARY_LAG else 2.5, lw=1)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_yticks(range(len(groups)), groups)
    ax.invert_yaxis()
    ax.set_xlabel("Δρ = ρ(pre-storm SST) − ρ(in-storm SST)   [95% bootstrap CI]")
    ax.set_title(f"H1 — green = primary lag ({config.H1_PRIMARY_LAG} d); "
                 f"grey = lags {', '.join(map(str, lags))} d (top → bottom)", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_scatter(st: pd.DataFrame, path: Path):
    k = config.H1_PRIMARY_LAG
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    for ax, col, title in [(axes[0], "sst_0", "In-storm SST (as in Wu & Chandra)"),
                           (axes[1], f"sst_b{k}", f"Pre-storm SST ({k} days before)")]:
        x, y = st[col].to_numpy(), st["vmax"].to_numpy()
        for i, b in enumerate(BASIN_ORDER[1:]):
            m = (st["basin"] == b).to_numpy()
            ax.scatter(x[m], y[m], s=5, alpha=0.35, color=f"C{i}", label=b)
        lin = LinearRegression().fit(x[:, None], y)
        xs = np.linspace(np.nanmin(x), np.nanmax(x), 50)
        ax.plot(xs, lin.predict(xs[:, None]), color="k", lw=1.5)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("SST (°C)")
        ax.text(0.03, 0.95, f"ρ = {spearman(x, y):.3f}\nslope = {lin.coef_[0]:.1f} kt/°C\nR² = {lin.score(x[:, None], y):.3f}",
                transform=ax.transAxes, va="top", fontsize=8, bbox=dict(fc="white", ec="0.8"))
    axes[0].set_ylabel("Lifetime max. intensity (kt)")
    axes[1].legend(fontsize=7, loc="lower right", markerscale=2)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_mechanism(st: pd.DataFrame, path: Path):
    cats = [-1, 0, 1, 2, 3, 4, 5]
    labels = ["TD", "TS", "C1", "C2", "C3", "C4", "C5"]
    cols = [("insitu_minus_pre", f"in-storm − pre-storm SST ({config.H1_PRIMARY_LAG} d)"),
            ("cold_wake", "cold wake: SST 3 d after − 3 d before")]
    cols = [c for c in cols if c[0] in st]
    fig, axes = plt.subplots(1, len(cols), figsize=(4.6 * len(cols), 3.4), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, (col, title) in zip(axes, cols):
        data = [st.loc[st.cat == c, col].dropna().to_numpy() for c in cats]
        keep = [i for i, v in enumerate(data) if len(v) >= 3]
        ax.boxplot([data[i] for i in keep], tick_labels=[f"{labels[i]}\n(n={len(data[i])})" for i in keep],
                   showfliers=False)
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("category at LMI")
    axes[0].set_ylabel("ΔSST (°C)")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- report
def _md(df: pd.DataFrame) -> str:
    """Markdown table without the optional `tabulate` dependency."""
    cols = [" ".join(map(str, c)).strip() if isinstance(c, tuple) else str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(out)


def write_summary(out: Path, aud, n_main, n_dropped, base, tests, cv, mech, runtime):
    k = config.H1_PRIMARY_LAG
    prim = tests[tests.primary].set_index("group")
    lines = [
        "# H1 results — pre-storm vs in-storm SST",
        "",
        f"*Generated automatically by `src/h1_prestorm_sst.py` ({runtime:.0f} s).*",
        "",
        "## Data",
        f"- Records: {aud['n_records']:,} · storms: {aud['n_storms_total']:,} "
        f"(paper: {sum(config.PAPER_STORM_COUNTS.values()):,}) · period: {aud['time_range'][0][:10]} → {aud['time_range'][1][:10]}",
        f"- Storms by basin: {aud['n_storms_by_basin']} (paper: {config.PAPER_STORM_COUNTS})",
        f"- Storm-level sample used for H1 (complete SST columns): **{n_main}** (dropped {n_dropped} with missing SST)",
        "",
        "## Baseline: paper-style record-level analysis",
        "Treating 6-hourly records as independent underestimates uncertainty; the block-bootstrap CI resamples whole storms.",
        "",
        _md(base.round(3)),
        "",
        f"## H1 primary test (lag = {k} days, declared a priori)",
        "",
        "H1 is supported in a group if the 95% CI of Δρ is entirely above 0. "
        "p = two-sided paired bootstrap p-value (its minimum is 1/n_boot). "
        "Partial Δρ controls for |latitude| and year.",
        "",
        "| group | ρ in-storm | ρ pre-storm | Δρ [95% CI] | p | partial Δρ (ctrl |lat|, year) [95% CI] | verdict |",
        "|---|---|---|---|---|---|---|",
    ]
    for g, r in prim.iterrows():
        sup = r.lo > 0
        verdict = "**supported**" if sup else ("opposite" if r.hi < 0 else "not supported (CI includes 0)")
        lines.append(
            f"| {g} | {r.rho_in_storm:.3f} | {r.rho_pre_storm:.3f} | {r.delta_rho:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}] | "
            f"{r.p_boot:.3g} | {r.partial_delta_partial_rho:+.3f} [{r.partial_lo:+.3f}, {r.partial_hi:+.3f}] | {verdict} |"
        )
    cvm = (cv.groupby(["group", "model", "features"])[["r2", "rmse"]].agg(["mean", "std"]).round(3))
    lines += [
        "",
        "## Exploratory lags (Holm-adjusted p-values)",
        "",
        _md(tests[["group", "lag_days", "delta_rho", "lo", "hi", "p_boot", "p_holm_exploratory"]].round(4)),
        "",
        "## Out-of-sample prediction (storm-level 5-fold CV, repeated)",
        "",
        _md(cvm.reset_index()),
        "",
        "## Mechanism checks",
        "Negative ρ between (in-storm − pre-storm SST) and intensity = stronger storms sit on water they have already cooled.",
        "",
        _md(mech.round(3)),
        "",
        "## Figures",
        "- `figures/h1/h1_lag_profile.png` — ρ(SST, intensity) from 15 days before to 15 days after",
        "- `figures/h1/h1_delta_forest.png` — Δρ per basin and lag",
        "- `figures/h1/h1_scatter.png` — in-storm vs pre-storm SST against intensity",
        "- `figures/h1/h1_mechanism.png` — SST bias and cold wake by category",
    ]
    out.write_text("\n".join(lines), encoding="utf-8")


def write_latex_table(tests: pd.DataFrame, path: Path):
    prim = tests[tests.primary]
    rows = [
        r"\begin{table}[t]", r"\centering",
        r"\caption{Spearman correlation between SST and lifetime maximum intensity, using in-storm SST "
        rf"(as in Wu \& Chandra) or pre-storm SST ({config.H1_PRIMARY_LAG} days before). "
        r"$\Delta\rho$: paired bootstrap over storms (95\% CI).}",
        r"\label{tab:h1}", r"\begin{tabular}{lrrrc}", r"\hline",
        r"Basin & $n$ & $\rho_{\text{in-storm}}$ & $\rho_{\text{pre-storm}}$ & $\Delta\rho$ [95\% CI] \\", r"\hline",
    ]
    for _, r in prim.iterrows():
        rows.append(f"{r.group} & {r.n} & {r.rho_in_storm:.3f} & {r.rho_pre_storm:.3f} & "
                    f"{r.delta_rho:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}] \\\\")
    rows += [r"\hline", r"\end{tabular}", r"\end{table}"]
    path.write_text("\n".join(rows), encoding="utf-8")


# --------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=config.DATA_DIR)
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--cv-repeats", type=int, default=10)
    ap.add_argument("--no-svr", action="store_true", help="skip the SVR model (faster)")
    ap.add_argument("--fast", action="store_true", help="quick check: 300 bootstraps, 3 CV repeats, no SVR")
    ap.add_argument("--out-tag", default="", help="suffix for output folders (e.g. 'synthetic')")
    ap.add_argument("--seed", type=int, default=config.SEED)
    a = ap.parse_args(argv)
    if a.fast:
        a.n_boot, a.cv_repeats, a.no_svr = 300, 3, True
    n_boot_partial = max(200, a.n_boot // 4)

    t0 = time.time()
    rng = np.random.default_rng(a.seed)
    tag = f"_{a.out_tag}" if a.out_tag else ""
    res_dir, fig_dir = config.RESULTS_DIR / f"h1{tag}", config.FIGURES_DIR / f"h1{tag}"
    res_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    print("[1/7] loading data ...")
    rec = load_all(a.data_dir)
    aud = audit(rec)
    (res_dir / "data_audit.json").write_text(json.dumps(aud, indent=2, default=str))
    print(f"      {aud['n_records']:,} records, {aud['n_storms_total']:,} storms {aud['n_storms_by_basin']}")

    print("[2/7] storm-level table (LMI) ...")
    st_all = storm_table(rec)
    need = ["sst_0", "vmax", "abs_lat", "year"] + [f"sst_b{k}" for k in config.H1_LAGS]
    missing_cols = [c for c in need if c not in st_all]
    if missing_cols:
        raise KeyError(f"Missing columns after loading: {missing_cols}")
    st = st_all.dropna(subset=need).reset_index(drop=True)
    st.to_csv(res_dir / "storms_lmi.csv", index=False)
    print(f"      {len(st)} storms kept ({len(st_all) - len(st)} dropped for missing SST)")

    print("[3/7] baseline (paper-style, record level) ...")
    base = baseline_record_level(rec, a.n_boot, rng)
    base.to_csv(res_dir / "baseline_record_level.csv", index=False)

    print("[4/7] lag profile ...")
    prof = lag_profile(st, a.n_boot, rng)
    prof.to_csv(res_dir / "lag_profile.csv", index=False)

    print("[5/7] H1 paired tests ...")
    tests = h1_tests(st, a.n_boot, n_boot_partial, rng)
    tests.to_csv(res_dir / "h1_tests.csv", index=False)

    print("[6/7] cross-validated prediction" + (" (linear only)" if a.no_svr else " (linear + SVR)") + " ...")
    cv = cv_predictive(st, a.cv_repeats, not a.no_svr, a.seed)
    cv.to_csv(res_dir / "cv_scores.csv", index=False)

    print("[7/7] mechanism checks, figures, report ...")
    mech = mechanism(st, a.n_boot, rng)
    mech.to_csv(res_dir / "mechanism.csv", index=False)
    plot_lag_profile(prof, fig_dir / "h1_lag_profile.png")
    plot_delta_forest(tests, fig_dir / "h1_delta_forest.png")
    plot_scatter(st, fig_dir / "h1_scatter.png")
    plot_mechanism(st, fig_dir / "h1_mechanism.png")
    write_latex_table(tests, res_dir / "table_h1.tex")
    write_summary(res_dir / "summary.md", aud, len(st), len(st_all) - len(st), base, tests, cv, mech, time.time() - t0)

    prim = tests[tests.primary][["group", "rho_in_storm", "rho_pre_storm", "delta_rho", "lo", "hi", "p_boot"]]
    print("\nPrimary H1 test (lag = %d d):" % config.H1_PRIMARY_LAG)
    print(prim.round(3).to_string(index=False))
    print(f"\nDone in {time.time() - t0:.0f} s -> {res_dir}/ and {fig_dir}/")
    return tests


if __name__ == "__main__":
    main()
