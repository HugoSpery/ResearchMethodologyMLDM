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

```
.
├── README.md            ← you are here
├── DATA.md              ← what the data contains + how to process it
├── TODO.md              ← task list and timeline
├── SUMMARY.md           ← summary of the base paper
├── requirements.txt
├── cyclone_tutorial/    ← original tutorial code from Wu & Chandra (unchanged)
│   ├── cyclone_merge_script.py   downloads + merges JTWC tracks with NOAA OI-SST
│   ├── plot_figures.py           reproduces the paper's figures
│   └── data/                     (not versioned, see DATA.md)
├── src/                 ← our code
│   ├── config.py                 paths, constants, a-priori choices (primary lag = 5 d)
│   ├── load_data.py              robust loader + cleaning (storm IDs, coords, categories, speed)
│   ├── features.py               one row per storm at lifetime max. intensity (LMI)
│   ├── stats_utils.py            storm-level bootstrap, paired tests, grouped CV
│   └── h1_prestorm_sst.py        Hypothesis 1 experiment (all results + figures)
├── tests/               ← synthetic data generator + end-to-end tests
├── notebooks/
│   └── h1_colab.ipynb            run H1 on Google Colab (data on Drive)
├── results/h1/          ← generated: CSVs, summary.md, table_h1.tex
├── figures/h1/          ← generated: figures for the paper
├── paper/               ← LaTeX sources + PDF (venue template)
└── tmp/                 ← scratch outputs (not versioned)
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Needed by src/ (add them to requirements.txt if missing):
pip install numpy pandas scipy scikit-learn matplotlib pytest
```

## Data

The data (~25 GB) is **not** in this repo. To regenerate it:

```bash
cd cyclone_tutorial
python cyclone_merge_script.py   # downloads SST + JTWC tracks, writes data/cyclone_merged/
```

Our analysis only uses `cyclone_tutorial/data/cyclone_merged/*_SST.csv`. See **[DATA.md](DATA.md)** for the columns, pitfalls, and a quick-start loader.

## Reproducing our results

All commands are run from the **repository root**.

```bash
python -m pytest tests -q            # 1. check the code on synthetic data (~40 s)
python -m src.load_data              # 2. data audit: storm counts should match the paper
python -m src.h1_prestorm_sst --fast # 3. quick H1 run (~30 s)
python -m src.h1_prestorm_sst        # 4. full H1 run (~2-3 min) -> results/h1/, figures/h1/
```

Read `results/h1/summary.md` first: it contains every number for the paper, the
verdict per basin, and the list of figures. `results/h1/table_h1.tex` can be
`\input{}` directly in the LaTeX paper.

Useful options: `--data-dir PATH` (CSV folder), `--n-boot 5000`, `--no-svr`, `--seed 1`.

### On Google Colab

Upload the four `cyclone_merged/*_SST.csv` files to Google Drive (the big `.nc` is not needed),
open `notebooks/h1_colab.ipynb` in Colab and run all cells. The data and output
folders are set with the environment variables `CYCLONE_DATA_DIR` and `CYCLONE_OUTPUT_DIR`.

## Timeline

| Date | Milestone |
|---|---|
| Mon 7 Dec 2026 | Paper (LaTeX + PDF) and code pushed to this repo |
| Mon 14 Dec 2026 (afternoon) | Presentation, 10–15 min + questions |
| Wed 16 Dec 2026, 8:00 | Research Methodology MCQ |

## Team

- Hugo Retail
- _…_
- _…_
- _…_

## Acknowledgements

Base dataset and tutorial code by Jingyang Wu and Rohitash Chandra (UNSW Sydney / Pingla Institute). Cyclone tracks from JTWC; SST from NOAA OI-SST v2.1.
