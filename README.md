# Pre-storm SST as an upper bound on tropical cyclone intensity

*Research Methodology project — M1 MLDM, Université Jean Monnet (2026–27), supervised by Mirco Soderi.*

A re-analysis of the open **Cyclone-SST dataset** (Wu & Chandra, 2026), testing whether the reported link between sea surface temperature (SST) and tropical cyclone intensity holds up once storm-induced ocean cooling, repeated observations of the same storm, and model evaluation are handled properly.

## Research question

> Is tropical cyclone intensity better explained by the SST **before** the storm arrives than by the SST measured **under** the storm? Does SST constrain the **upper bound** of intensity rather than its average?

| | Hypothesis |
|---|---|
| **H1** | Pre-storm SST (3–7 days before) is a stronger predictor of intensity than in-storm SST, because cyclones cool the ocean beneath them, and stronger storms cool it more. |
| **H2** | SST explains the upper quantiles of intensity better than the median: the quantile-regression slope increases with τ, consistent with potential-intensity theory. |
| **H3** | H1 and H2 still hold with one observation per storm and with storm-grouped cross-validation. |

## Base paper

Wu, J., & Chandra, R. (2026). *Machine learning-based correlation analysis of decadal cyclone intensity with sea surface temperature: data and tutorial.* Stochastic Environmental Research and Risk Assessment, 40, 130. Preprint: [arXiv:2506.09254](https://arxiv.org/abs/2506.09254) · Code: [sydney-machine-learning/cyclonedata-SST-GCM](https://github.com/sydney-machine-learning/cyclonedata-SST-GCM) · Data: [Zenodo 15485947](https://zenodo.org/records/15485947)

Gaps we address: no reported metrics (R², CIs, p-values), SST sampled during storm passage, 6-hourly records treated as independent, unspecified SVR setup.

## Repository structure

TODO

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Analysis extras (if not already in requirements.txt):
pip install statsmodels scikit-learn pyarrow
```

## Data

The data (~25 GB) is **not** in this repo. To regenerate it:

```bash
cd cyclone_tutorial
python cyclone_merge_script.py   # downloads SST + JTWC tracks, writes data/cyclone_merged/
```

Our analysis only uses `cyclone_tutorial/data/cyclone_merged/*_SST.csv`. See **[DATA.md](DATA.md)** for the columns, pitfalls, and a quick-start loader.

## Reproducing our results

TODO

## Timeline

TODO?

## Team

TODO

## Acknowledgements

Base dataset and tutorial code by Jingyang Wu and Rohitash Chandra (UNSW Sydney / Pingla Institute). Cyclone tracks from JTWC; SST from NOAA OI-SST v2.1.