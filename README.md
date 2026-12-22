# Eurovision GPS
### Political voting-network analysis and 2025 contest forecasting

Ali Özgür Çakmak · Miuul Data Scientist Bootcamp final project · 2025  
**Best Project** — as reported in the author's project announcement.

[Original project presentation](https://canva.link/sd2picrd946lw9k) ·
[Presentation reference and methodology differences](reports/presentation_reference.md) ·
[Original source commit](https://github.com/aliozgurcakmak/EurovisionGPS_miuul/tree/3f39bbe32f48f1677b0e3a6a5c19f13874cb0977)

Eurovision GPS explores historical country-to-country voting affinity, network
clusters and contest forecasting using fan scores, odds and derived political
network features. This version organizes the archived project into a
reproducible Python pipeline without modifying the archived numerical predictions.

## Reproduced results

All six prediction and validation tables were compared against the original
`Model.py` executed in a disposable copy using Python 3.12 and the dependency
versions in `requirements.txt`. They match in row order, labels, rankings and
scores (floating-point comparisons use a tolerance of 1e-10).

| Output | Archived GitHub result |
|---|---:|
| Master dataset | 598 rows, 17 columns |
| Decision Tree, mean leave-one-year-out accuracy | 77.65% |
| Random Forest, mean leave-one-year-out RMSE | 76.50 points |
| Random Forest training R² | 0.976 |
| Random Forest training RMSE | 18.50 points |
| Semi-final predictions | 15 + 16 rows; 10 qualifiers each |
| Final forecast | 26 countries |
| Frozen political network | 49 countries; 4 groups |

The archived GitHub code predicts **Sweden (293), France (254), Israel (211)**
as its top three. See the exact [final results](tests/expected/final.csv).

![Archived Random Forest final prediction](reports/reference/final.png)

**Important:** the later 30-slide presentation reports a CatBoost + Ridge model
and forecast Sweden, Austria, France. Its tuned model code is not present in
the initial GitHub commit. The two versions are not equivalent; the
[presentation forecast](reports/presentation_forecast.csv) is clearly marked
as historical documentation rather than substituted into computed results.

## Quick start

Requires Python 3.12 (tested with 3.12.16). From the repository root:

```bash
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows PowerShell instead:
# .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m eurovision_gps --output outputs
```

The program works offline with committed data, executes all prediction stages,
generates tables and PNG charts, and never changes source data. No API keys or
live odds are needed. Add `--no-plots` for CSV/JSON only or
`--skip-diagnostics` to skip the optional KMeans diagnostic calculation.

### Verify reproducibility

```bash
python -m unittest discover -s tests -v
```

The six tests check the numerical baseline, input integrity, row counts,
historical cluster assignments, metric values, and repeatability. The exact
baseline tables are retained in [tests/expected/](tests/expected/).

## Generated reports

| Output | Contents |
|---|---|
| `classification.csv` | Decision Tree finalist selection and probabilities |
| `classification_loyo.csv` | Accuracy for each held-out year |
| `sf1.csv`, `sf2.csv` | Random Forest semifinal ranks, points, qualification |
| `regression_loyo.csv` | RMSE per held-out year |
| `final.csv` | Final scores, jury and televote proxies, ranks |
| `political_clusters.csv`, `cluster_summary.csv` | Archived Louvain groups |
| `togetherness.csv`, `best_friends.csv` | Archived relationship metrics and strongest partners |
| `pagerank.csv`, `weighted_influence.csv` | Political network centrality and influence |
| `kmeans_diagnostics.csv` | KMeans elbow and silhouette analysis, recomputed from the archived metrics |
| `metrics.json`, `input_checksums.json` | Evaluation and input SHA-256 checksums |
| `*.png` | Corresponding charts |

![Archived political clusters](reports/reference/clusters.png)

Representative charts and metrics from the verified run are in
[reports/reference/](reports/reference/). For example:
[SF1](reports/reference/sf1.png) · [SF2](reports/reference/sf2.png) ·
[LOYO accuracy](reports/reference/classification_loyo.png) ·
[LOYO error](reports/reference/regression_loyo.png) ·
[PageRank](reports/reference/pagerank.png) ·
[weighted influence](reports/reference/weighted_influence.png) ·
[KMeans elbow](reports/reference/kmeans_elbow.png).

## Project structure

```text
eurovision_gps/       # package and command-line entry point
  config.py           # input paths, seed and features
  data.py             # read-only data and archived finalist inputs
  features.py         # original feature engineering
  models.py           # classification, regression, LOYO, final model
  politics.py         # relationship and frozen-partition reports
  reporting.py        # noninteractive charts
  pipeline.py         # end-to-end orchestration
data/
  raw/                # original historical data and polls
  processed/          # original master and derived political metrics
  snapshots/          # 2025 data extracted from old Model.py
legacy/               # unchanged original scripts and assets (for reference)
reports/
tests/                # numerical regression tests and baseline data
```

## Scope and scientific limitations

This is a **compatibility refactor**, not a new forecasting model or an
evaluation of actual 2025 contest results. To keep the archived results:

- Row order, random seed, historical feature formulas, input index feature,
  missing-value handling, and original score normalization are retained.
- The historical engineering includes full-frame mean filling, overlapping
  country-year joins, a row-index predictor and features based on past/current
  ESC ranks. These can introduce data leakage or redundant observations.
  Training metrics are not unbiased out-of-sample accuracy. The archived
  LOYO experiments are reproduced as written, not a rolling-origin benchmark.
- Both jury and televote Random Forest proxies learn aggregate ESC scores;
  they were not trained on separate jury/televote targets. Their labels are
  preserved to make the legacy output recognizable.
- Nominal scores and tie-breaking follow the archived normalization and
  rounding, not a newly implemented official voting simulator.
- The original Louvain process was unseeded; its exact historical assignment
  is read from the committed output. KMeans diagnostics are recomputed from the
  cached relationship metrics; the original interactive raw-data preparation
  and geographic visualizations are not re-run. Voting affinity does not prove
  political causality.

A future, scientifically improved experiment should use explicitly time-safe
features, separate jury and televote labels, clean country/stage keys,
training-fold imputation, temporal cross-validation, and recovered CatBoost
tuning settings. Those changes are intentionally not folded into this
compatibility release, because they would alter its predictions.

## 2025–2026 retrospective extension (v2)

The compatibility pipeline above reproduces the archived GitHub model. The extension **does not overwrite that model or claim to recover the original presentation's fitted parameters**. It reconstructs the documented 2025 podium with a new CatBoost + Ridge combination, then independently compares model families using expanding-window validation.

```bash
python -m eurovision_gps.revision
python -m eurovision_gps.network_update
python -m eurovision_gps.benchmark
python -m eurovision_gps.extended_report
python -m unittest discover -s tests
```

- 2025 target: train through 2024; 2026 target: train through 2025. Final model fits through 2026 are for future inference and are not 2026 predictions.
- 2025/26 official scoreboards are saved in `data/actual_2025.csv` and `data/actual_2026.csv`. See [data provenance](data/SOURCES_2025_2026.md).
- All 2025/2026 voting breakdowns from the community JSON snapshots are reconciled against official rank, country, aggregate points and jury/public totals, including Rest of World; that entity is excluded from country affinity networks.
- `outputs/revision/` contains 20 model configurations (six algorithms × three feature sets and two baselines), rolling validation, end-to-end predictions, comparisons, year-by-year network indicators, communities and KMeans diagnostics.
- The 2025 presentation-like model is selected with a documented Sweden–Austria–France podium constraint and historical error as tie-breaker. This is a retrospective reconstruction, not an independent prospective test. The independently recommended models are chosen by earlier-year validation, not by actual 2025/26 target scores.
- Point MAE/RMSE and rank MAE/Spearman for end-to-end final predictions use the intersection of predicted and actual finalists; finalist coverage is reported separately. Known-finalists experiments are separate from end-to-end predictions.
- 2026 semi qualification-market snapshots were taken before their respective shows; the 2026 pre-final-field forecast uses April 14 winner market top 15 (remaining 20 tied at mean censored rank), May 4 fans. Conditional final uses known finalists and May 16 market snapshot: not an all-season prediction. No poll imputation is presented as actual data.
- Historical source limitations include mismatched point sums in 2019 and 2022–24 and missing contestant-level split labels; check `historical_score_audit.csv`. Historical input snapshot timing is not verified. 2020 canceled. 2026 semi rules changed: totals combine jury and public, versus the televote-only 2025 semifinals.
- The network is associative not causal. Communities calculated with seeded Louvain; labels are arbitrary and can move. KMeans diagnostics use pairwise voting features.
- Model objects are generated locally by running the scripts. Never load untrusted pickle/joblib files.

Detailed analysis: [2025–2026 evaluation](reports/evaluation_2025_2026.md).

## Market v3 — dated odds and OGAE (2025/2026)

The new, separate experiment preserves the archived pipeline and presentation
reconstruction. It uses complete dated winner and qualification market tables
for 2022–2026, published OGAE scores, raw historical vote results with reconciled
jury/televote totals, odds momentum and lagged country performance.

```bash
python -m eurovision_gps.market_v3
python -m eurovision_gps.market_diagnostics
python -m unittest discover -s tests -v
```

The model selection is forward-only: 2025 uses 2023–24 validation folds,
2026 uses 2023–25; each fold fits only earlier editions. The separate
through-2026 configuration uses 2023–26 to prepare for a future unseen year.
Early final forecasts use model-predicted qualifiers, not observed qualifiers.
A later final forecast uses the published lineup before the jury voted.
The 2023 complete early winner snapshot comes from March, not May.

Compare market-only power, fitted market/OGAE power, logistic regression,
ridge, random forest, CatBoost and ensembles across feature ablations. Report
qualifiers, Brier score, rank/point MAE, RMSE, Spearman, top-k and jury/public
errors. Point predictions allocate the announced contest point budgets, not
winner probabilities. The fixed semi score model is separate from the
qualification rank model.

See [data provenance](data/market_v3/README.md), the
[selected model configurations](outputs/market_v3/selected_models.csv),
[test metrics](outputs/market_v3/test_metrics.csv), and
[all candidate validation results](outputs/market_v3/candidate_validation.csv).
The closed jury/public market archive and 2026 post-jury snapshots
are explicitly **diagnostics only**; an exact cutoff is not verified for the
former and the latter follow partial voting. Neither is used for selection.
Results are retrospective research, not predictions actually issued in 2025/26.
Do not interpret selection scores as future-year guarantees (few independent
editions, market changes, and different voting rules).
