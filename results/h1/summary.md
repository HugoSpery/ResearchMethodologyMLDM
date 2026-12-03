# H1 results — pre-storm vs in-storm SST

*Generated automatically by `src/h1_prestorm_sst.py` (104 s).*

## Data
- Records: 59,683 · storms: 2,030 (paper: 2,030) · period: 1969-11-14 → 2019-05-18
- Storms by basin: {'North Indian': 556, 'Northwest Pacific': 407, 'South Indian': 673, 'South Pacific': 394} (paper: {'South Indian': 670, 'North Indian': 564, 'Northwest Pacific': 405, 'South Pacific': 391})
- Storm-level sample used for H1 (complete SST columns): **1850** (dropped 180 with missing SST)

## Baseline: paper-style record-level analysis
Treating 6-hourly records as independent underestimates uncertainty; the block-bootstrap CI resamples whole storms.

| group | n_records | n_storms | pearson_r | spearman_rho | slope_kt_per_C | r2_in_sample | ci_naive_lo | ci_naive_hi | ci_block_lo | ci_block_hi | ci_width_ratio_block_over_naive |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All | 53348 | 1898 | -0.025 | -0.133 | -0.358 | 0.001 | -0.142 | -0.125 | -0.154 | -0.113 | 2.471 |
| South Indian | 19054 | 648 | -0.009 | -0.102 | -0.127 | 0.0 | -0.116 | -0.088 | -0.137 | -0.069 | 2.419 |
| North Indian | 16024 | 528 | -0.045 | -0.138 | -0.694 | 0.002 | -0.154 | -0.124 | -0.174 | -0.098 | 2.588 |
| Northwest Pacific | 8764 | 336 | -0.026 | -0.18 | -0.328 | 0.001 | -0.2 | -0.159 | -0.228 | -0.129 | 2.408 |
| South Pacific | 9506 | 386 | -0.037 | -0.178 | -0.502 | 0.001 | -0.196 | -0.16 | -0.225 | -0.125 | 2.698 |

## H1 primary test (lag = 5 days, declared a priori)

H1 is supported in a group if the 95% CI of Δρ is entirely above 0. p = two-sided paired bootstrap p-value (its minimum is 1/n_boot). Partial Δρ controls for |latitude| and year.

| group | ρ in-storm | ρ pre-storm | Δρ [95% CI] | p | partial Δρ (ctrl |lat|, year) [95% CI] | verdict |
|---|---|---|---|---|---|---|
| All | 0.059 | 0.046 | -0.012 [-0.036, +0.012] | 0.31 | -0.019 [-0.044, +0.003] | not supported (CI includes 0) |
| South Indian | 0.082 | 0.080 | -0.002 [-0.041, +0.039] | 0.929 | -0.009 [-0.046, +0.029] | not supported (CI includes 0) |
| North Indian | 0.070 | 0.057 | -0.013 [-0.058, +0.033] | 0.574 | -0.020 [-0.074, +0.029] | not supported (CI includes 0) |
| Northwest Pacific | 0.069 | 0.006 | -0.063 [-0.132, +0.000] | 0.055 | -0.079 [-0.159, -0.000] | not supported (CI includes 0) |
| South Pacific | -0.005 | -0.002 | +0.003 [-0.059, +0.066] | 0.917 | -0.000 [-0.071, +0.076] | not supported (CI includes 0) |

## Exploratory lags (Holm-adjusted p-values)

| group | lag_days | delta_rho | lo | hi | p_boot | p_holm_exploratory |
|---|---|---|---|---|---|---|
| All | 1 | 0.005 | -0.0069 | 0.0172 | 0.412 | 1.0 |
| All | 2 | 0.004 | -0.0115 | 0.0198 | 0.606 | 1.0 |
| All | 3 | 0.0119 | -0.0073 | 0.0312 | 0.206 | 0.824 |
| All | 5 | -0.0123 | -0.036 | 0.012 | 0.31 | nan |
| All | 7 | -0.0127 | -0.0391 | 0.0129 | 0.359 | 1.0 |
| All | 10 | -0.0241 | -0.0523 | 0.004 | 0.088 | 0.44 |
| All | 15 | -0.0614 | -0.0934 | -0.0295 | 0.0005 | 0.003 |
| South Indian | 1 | 0.0143 | -0.0073 | 0.0364 | 0.181 | 0.905 |
| South Indian | 2 | 0.0116 | -0.0152 | 0.0397 | 0.398 | 1.0 |
| South Indian | 3 | 0.0193 | -0.0136 | 0.052 | 0.24 | 0.96 |
| South Indian | 5 | -0.0018 | -0.0408 | 0.0393 | 0.929 | nan |
| South Indian | 7 | 0.0029 | -0.0399 | 0.047 | 0.875 | 1.0 |
| South Indian | 10 | -0.0226 | -0.0683 | 0.0252 | 0.349 | 1.0 |
| South Indian | 15 | -0.0657 | -0.1194 | -0.0104 | 0.018 | 0.108 |
| North Indian | 1 | 0.0078 | -0.0146 | 0.0325 | 0.531 | 1.0 |
| North Indian | 2 | 0.0053 | -0.0263 | 0.0378 | 0.753 | 1.0 |
| North Indian | 3 | 0.0135 | -0.0233 | 0.0518 | 0.444 | 1.0 |
| North Indian | 5 | -0.013 | -0.0578 | 0.0331 | 0.574 | nan |
| North Indian | 7 | 0.0043 | -0.0447 | 0.0517 | 0.845 | 1.0 |
| North Indian | 10 | -0.0175 | -0.0677 | 0.0352 | 0.532 | 1.0 |
| North Indian | 15 | -0.0755 | -0.1339 | -0.0141 | 0.021 | 0.126 |
| Northwest Pacific | 1 | -0.0115 | -0.0389 | 0.0176 | 0.453 | 1.0 |
| Northwest Pacific | 2 | -0.0112 | -0.0475 | 0.0255 | 0.571 | 1.0 |
| Northwest Pacific | 3 | -0.0122 | -0.0571 | 0.0367 | 0.622 | 1.0 |
| Northwest Pacific | 5 | -0.0626 | -0.1318 | 0.0005 | 0.055 | nan |
| Northwest Pacific | 7 | -0.081 | -0.1483 | -0.016 | 0.016 | 0.096 |
| Northwest Pacific | 10 | -0.0594 | -0.132 | 0.0113 | 0.093 | 0.372 |
| Northwest Pacific | 15 | -0.0847 | -0.1593 | -0.0105 | 0.022 | 0.11 |
| South Pacific | 1 | 0.0028 | -0.0258 | 0.0326 | 0.843 | 1.0 |
| South Pacific | 2 | 0.0046 | -0.0316 | 0.0396 | 0.805 | 1.0 |
| South Pacific | 3 | 0.0205 | -0.0264 | 0.0674 | 0.391 | 1.0 |
| South Pacific | 5 | 0.0028 | -0.0592 | 0.066 | 0.917 | nan |
| South Pacific | 7 | -0.0077 | -0.0689 | 0.0566 | 0.821 | 1.0 |
| South Pacific | 10 | -0.0028 | -0.0718 | 0.0673 | 0.953 | 1.0 |
| South Pacific | 15 | -0.0205 | -0.0951 | 0.0537 | 0.607 | 1.0 |

## Out-of-sample prediction (storm-level 5-fold CV, repeated)

| group | model | features | r2 mean | r2 std | rmse mean | rmse std |
|---|---|---|---|---|---|---|
| All | linear | in-storm SST | 0.009 | 0.001 | 32.14 | 0.013 |
| All | linear | in-storm SST + |lat| + year | 0.032 | 0.001 | 31.763 | 0.022 |
| All | linear | pre-storm SST (3 d) | 0.01 | 0.001 | 32.125 | 0.013 |
| All | linear | pre-storm SST (5 d) | 0.005 | 0.001 | 32.194 | 0.014 |
| All | linear | pre-storm SST (5 d) + |lat| + year | 0.026 | 0.001 | 31.857 | 0.024 |
| All | linear | pre-storm SST (7 d) | 0.005 | 0.001 | 32.195 | 0.017 |
| All | svr | in-storm SST | -0.062 | 0.001 | 33.273 | 0.022 |
| All | svr | in-storm SST + |lat| + year | 0.023 | 0.005 | 31.909 | 0.083 |
| All | svr | pre-storm SST (3 d) | -0.054 | 0.003 | 33.145 | 0.041 |
| All | svr | pre-storm SST (5 d) | -0.062 | 0.003 | 33.27 | 0.04 |
| All | svr | pre-storm SST (5 d) + |lat| + year | 0.017 | 0.008 | 32.01 | 0.126 |
| All | svr | pre-storm SST (7 d) | -0.057 | 0.003 | 33.19 | 0.044 |
| North Indian | linear | in-storm SST | 0.002 | 0.004 | 31.724 | 0.056 |
| North Indian | linear | in-storm SST + |lat| + year | 0.047 | 0.004 | 31.002 | 0.064 |
| North Indian | linear | pre-storm SST (3 d) | 0.001 | 0.004 | 31.728 | 0.062 |
| North Indian | linear | pre-storm SST (5 d) | -0.002 | 0.004 | 31.786 | 0.061 |
| North Indian | linear | pre-storm SST (5 d) + |lat| + year | 0.041 | 0.003 | 31.091 | 0.052 |
| North Indian | linear | pre-storm SST (7 d) | 0.001 | 0.004 | 31.732 | 0.068 |
| North Indian | svr | in-storm SST | -0.083 | 0.008 | 33.038 | 0.117 |
| North Indian | svr | in-storm SST + |lat| + year | -0.009 | 0.014 | 31.891 | 0.215 |
| North Indian | svr | pre-storm SST (3 d) | -0.088 | 0.01 | 33.123 | 0.158 |
| North Indian | svr | pre-storm SST (5 d) | -0.087 | 0.005 | 33.102 | 0.083 |
| North Indian | svr | pre-storm SST (5 d) + |lat| + year | -0.006 | 0.021 | 31.838 | 0.332 |
| North Indian | svr | pre-storm SST (7 d) | -0.085 | 0.005 | 33.067 | 0.076 |
| Northwest Pacific | linear | in-storm SST | 0.01 | 0.006 | 31.53 | 0.089 |
| Northwest Pacific | linear | in-storm SST + |lat| + year | 0.0 | 0.008 | 31.682 | 0.13 |
| Northwest Pacific | linear | pre-storm SST (3 d) | 0.006 | 0.006 | 31.595 | 0.091 |
| Northwest Pacific | linear | pre-storm SST (5 d) | -0.002 | 0.005 | 31.716 | 0.086 |
| Northwest Pacific | linear | pre-storm SST (5 d) + |lat| + year | -0.009 | 0.008 | 31.822 | 0.13 |
| Northwest Pacific | linear | pre-storm SST (7 d) | -0.007 | 0.005 | 31.791 | 0.083 |
| Northwest Pacific | svr | in-storm SST | -0.058 | 0.01 | 32.594 | 0.147 |
| Northwest Pacific | svr | in-storm SST + |lat| + year | -0.056 | 0.01 | 32.559 | 0.147 |
| Northwest Pacific | svr | pre-storm SST (3 d) | -0.063 | 0.006 | 32.661 | 0.099 |
| Northwest Pacific | svr | pre-storm SST (5 d) | -0.039 | 0.009 | 32.296 | 0.143 |
| Northwest Pacific | svr | pre-storm SST (5 d) + |lat| + year | -0.047 | 0.011 | 32.425 | 0.171 |
| Northwest Pacific | svr | pre-storm SST (7 d) | -0.049 | 0.009 | 32.456 | 0.139 |
| South Indian | linear | in-storm SST | 0.007 | 0.003 | 32.653 | 0.045 |
| South Indian | linear | in-storm SST + |lat| + year | 0.055 | 0.004 | 31.851 | 0.075 |
| South Indian | linear | pre-storm SST (3 d) | 0.01 | 0.003 | 32.602 | 0.044 |
| South Indian | linear | pre-storm SST (5 d) | 0.005 | 0.003 | 32.688 | 0.042 |
| South Indian | linear | pre-storm SST (5 d) + |lat| + year | 0.051 | 0.004 | 31.921 | 0.071 |
| South Indian | linear | pre-storm SST (7 d) | 0.007 | 0.002 | 32.645 | 0.031 |
| South Indian | svr | in-storm SST | -0.081 | 0.003 | 34.06 | 0.041 |
| South Indian | svr | in-storm SST + |lat| + year | -0.012 | 0.029 | 32.954 | 0.467 |
| South Indian | svr | pre-storm SST (3 d) | -0.081 | 0.003 | 34.068 | 0.048 |
| South Indian | svr | pre-storm SST (5 d) | -0.084 | 0.004 | 34.112 | 0.058 |
| South Indian | svr | pre-storm SST (5 d) + |lat| + year | -0.017 | 0.03 | 33.042 | 0.486 |
| South Indian | svr | pre-storm SST (7 d) | -0.084 | 0.002 | 34.121 | 0.032 |
| South Pacific | linear | in-storm SST | -0.004 | 0.006 | 32.707 | 0.091 |
| South Pacific | linear | in-storm SST + |lat| + year | -0.011 | 0.01 | 32.809 | 0.155 |
| South Pacific | linear | pre-storm SST (3 d) | -0.002 | 0.004 | 32.673 | 0.072 |
| South Pacific | linear | pre-storm SST (5 d) | -0.004 | 0.005 | 32.693 | 0.084 |
| South Pacific | linear | pre-storm SST (5 d) + |lat| + year | -0.01 | 0.009 | 32.792 | 0.149 |
| South Pacific | linear | pre-storm SST (7 d) | -0.007 | 0.006 | 32.749 | 0.103 |
| South Pacific | svr | in-storm SST | -0.097 | 0.003 | 34.175 | 0.042 |
| South Pacific | svr | in-storm SST + |lat| + year | -0.052 | 0.019 | 33.469 | 0.31 |
| South Pacific | svr | pre-storm SST (3 d) | -0.088 | 0.005 | 34.036 | 0.079 |
| South Pacific | svr | pre-storm SST (5 d) | -0.084 | 0.012 | 33.982 | 0.185 |
| South Pacific | svr | pre-storm SST (5 d) + |lat| + year | -0.051 | 0.011 | 33.453 | 0.178 |
| South Pacific | svr | pre-storm SST (7 d) | -0.08 | 0.003 | 33.914 | 0.041 |

## Mechanism checks
Negative ρ between (in-storm − pre-storm SST) and intensity = stronger storms sit on water they have already cooled.

| group | test | rho | lo | hi | n | mean_C |
|---|---|---|---|---|---|---|
| All | SST_0 - SST_b5 vs Vmax | 0.026 | -0.021 | 0.072 | 1850 | -0.235 |
| All | SST_a3 - SST_b3 vs Vmax | -0.203 | -0.245 | -0.159 | 1850 | -0.593 |
| All | SST_a3 - SST_b3 vs translation speed | 0.108 | 0.063 | 0.154 | 1839 | -0.593 |
| South Indian | SST_0 - SST_b5 vs Vmax | 0.004 | -0.074 | 0.079 | 634 | -0.242 |
| South Indian | SST_a3 - SST_b3 vs Vmax | -0.241 | -0.311 | -0.168 | 634 | -0.674 |
| South Indian | SST_a3 - SST_b3 vs translation speed | 0.13 | 0.051 | 0.205 | 631 | -0.674 |
| North Indian | SST_0 - SST_b5 vs Vmax | 0.022 | -0.062 | 0.108 | 522 | -0.246 |
| North Indian | SST_a3 - SST_b3 vs Vmax | -0.21 | -0.294 | -0.128 | 522 | -0.644 |
| North Indian | SST_a3 - SST_b3 vs translation speed | 0.108 | 0.018 | 0.195 | 521 | -0.644 |
| Northwest Pacific | SST_0 - SST_b5 vs Vmax | 0.087 | -0.025 | 0.199 | 327 | -0.257 |
| Northwest Pacific | SST_a3 - SST_b3 vs Vmax | -0.173 | -0.274 | -0.072 | 327 | -0.555 |
| Northwest Pacific | SST_a3 - SST_b3 vs translation speed | 0.055 | -0.054 | 0.162 | 325 | -0.555 |
| South Pacific | SST_0 - SST_b5 vs Vmax | 0.015 | -0.088 | 0.123 | 367 | -0.187 |
| South Pacific | SST_a3 - SST_b3 vs Vmax | -0.141 | -0.236 | -0.043 | 367 | -0.412 |
| South Pacific | SST_a3 - SST_b3 vs translation speed | 0.046 | -0.055 | 0.147 | 362 | -0.412 |

## Figures
- `figures/h1/h1_lag_profile.png` — ρ(SST, intensity) from 15 days before to 15 days after
- `figures/h1/h1_delta_forest.png` — Δρ per basin and lag
- `figures/h1/h1_scatter.png` — in-storm vs pre-storm SST against intensity
- `figures/h1/h1_mechanism.png` — SST bias and cold wake by category