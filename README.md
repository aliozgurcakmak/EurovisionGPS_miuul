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
