# TODO

**Deadlines:** paper + repo **Mon 7 Dec** · presentation **Mon 14 Dec (afternoon, M1 MLDM)** · MCQ **Wed 16 Dec, 8:00**

---

## Phase 0: Base paper check
- [x] Check if this topic was already finished (someone published an official version).
    > Published as Wu & Chandra (2026), *Stochastic Environmental Research and Risk Assessment* 40:130 (May 2026). **Cite this, not arXiv.**
    > No follow-up found: authors' publications (Pingla list), arXiv, Pith citations
    > Their future-work items (real-time pipeline, hourly data, multi-source SST) are untouched
- [x] Test the code to see if it's working.
    > Follow the paper's tutorial
    > Execute and test
    > Sum up errors or eventual upgradable points
- [ ] Read the **published Springer version** and compare it with arXiv v2
    > Did reviewers add R² / p-values / pre-storm SST? If yes → adjust H1 and cite it
- [ ] List the weaknesses we're building on (no metrics, in-storm SST, pseudo-replication, unspecified SVR, inconsistent period) → goes into *Related work / Motivation*

## Admin
- [ ] Group names + public repo URL emailed to Soderi (check it's done)
- [ ] Choose the **venue** and download its LaTeX template (candidates: SERRA, Climate Change AI workshop)
- [ ] Add `.gitignore` so the data never gets pushed

## Phase 1: Data (Mon 30 Nov → Tue 1 Dec)
- [x] `src/load_data.py`: load the 4 merged CSVs, build `storm_id`, parse time (see `DATA.md` §4)
- [ ] **Run `python -m src.load_data` on the REAL data** and check: storm counts ≈ paper (670/564/405/391), lat signs, time range, NaN rate
    > If a column isn't found → paste `head -3` of one CSV and fix the candidates in `load_data.py`
- [x] Recompute the Saffir-Simpson category with standard thresholds
- [x] `src/features.py`: per-storm table at LMI (wind, in-storm SST, `SST_before_k`, RSST, lat, translation speed, basin, year)

## Phase 2: Experiments (Wed 2 → Thu 3 Dec)
- [x] **Code** for baseline + H1 (`src/h1_prestorm_sst.py`), tested on synthetic data (`tests/`)
- [x] **Run H1 on the real data** (`python -m src.h1_prestorm_sst` or `notebooks/h1_colab.ipynb`)
- [ ] Read `results/h1/summary.md`, look at the 4 figures, write down the verdict per basin
- [ ] Discuss results as a group: supported? where not? why? (→ Discussion section)

### TODO After the end of the project (additional work)
- [ ] **H2:** quantile regression (τ = 0.5, 0.75, 0.9, 0.95) → does the SST slope grow with τ? (SST as a ceiling)
- [ ] **H3:** robustness → one point per storm, `GroupKFold` by storm, block bootstrap over storms for CIs, per basin
- [ ] Non-linear check: gradient boosting / SVR with tuned hyperparameters (report them!)
- [ ] Sanity check: cold wake (`SST_after_k − SST_before_k`) vs intensity and translation speed
- [ ] Final figures (`figures/`) + results table

## Phase 3: Writing (Thu 3 → Sun 6 Dec)
- [ ] Abstract
- [ ] Introduction: motivation, gap, RQ, hypotheses, contributions
- [ ] Related work: SST–TC intensity, potential-intensity theory, ML for TCs, Wu & Chandra
- [ ] Data & methods
- [ ] Results
- [ ] Discussion + limitations (point SST, best-track uncertainty, no atmospheric predictors)
- [ ] Conclusion + future work
- [ ] References (BibTeX)

## Phase 4: Submit (Mon 7 Dec)
- [ ] Proofread, check the template rules (page limit, format)
- [ ] Push LaTeX sources + PDF + code to the repo; README up to date

## After: Presentation (for Mon 14 Dec)
- [ ] 10–15 min slides: one main message, Motivation → Goals → Background → Contribution → Evaluation → Conclusions
- [ ] Rehearse aloud with timing; prepare answers to likely questions
