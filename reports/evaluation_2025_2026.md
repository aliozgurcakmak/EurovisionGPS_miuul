# Eurovision GPS 2.0 — 2025–2026 retrospective evaluation

## Executive summary

The original project remains reproducible; the presentation specified CatBoost + Ridge (60/40), with Sweden, Austria, France in that order. A constrained reconstruction recovers that podium (514.35, 431.47, 343.13), not the original fitted parameters or exact point outputs. It uses time-ordered country history and rank-transformed fan/market features, separate jury and public shares, positive predictions and independent normalization to announced voting budgets. Of 784 combinations (28 candidate configurations for each component), 605 met the documented podium constraint; the configuration with the lowest combined 2022–24 jury/public share MAE was chosen.

Official 2025 podium: Austria 436, Israel 357, Estonia 356. Official 2026 podium: Bulgaria 516, Israel 343, Romania 296. The reconstruction predicts one actual 2025 podium member and zero in its early-market 2026 forecast. It improves 2025 final MAE from 72.73 to 70.01, RMSE from 106.28 to 88.23 on respective 22 overlapping finalists, rather than uniformly improving all metrics. Comparisons on different finalist sets are not perfectly paired.

## Independent model selection

20 candidates: Ridge, CatBoost, RandomForest, ExtraTrees, GradientBoosting, CatBoost+Ridge × three feature sets (signals, signals + historical-network, market + history) plus market-only and fan-only baselines. Validation uses an expanding window, 2021–24 for the 2025 selection and 2021–25 for the 2026 selection. No target-year actual result is used to select that year's independent recommendation. Semis: maximize mean top-10 hits, then rank MAE and point MAE. Final: minimize rank MAE, then point MAE and top-three hits on the known-finalist validation field.

| Target | Training cutoff | Recommended semi | Recommended final | Actual semi hits | Final podium forecast |
|---|---|---|---|---|---|
| 2025 | 2024 | Ridge, signals | RandomForest, signals + network | 16/20 | Austria, Sweden, France |
| 2026 | 2025 | Ridge, signals | GradientBoosting, market + history | 19/20 | France, Finland, Denmark |

2025 RandomForest correctly places Austria first (476.83 predicted, 436 actual), but misses Israel and Estonia in the podium. On the common fixed recommended finalist field, Ridge signals has lowest retrospective point MAE 67.10; CatBoost signals + network lowest rank MAE 3.32. 2026 GradientBoosting + network has lowest retrospective point MAE 88.56; CatBoost + network lowest rank MAE 5.17; all 20 candidates miss the early-market actual podium. These test-set winners are retrospective, not prospective recommendations.

Given the actual final lineup and later May 16 market snapshot, the reconstructed 2026 ensemble has MAE 70.63, RMSE 93.96, Spearman 0.818; Romania is predicted third. This information set is different from the earlier forecast and the exact May 16 snapshot hour is unavailable. Among conditional benchmark candidates, CatBoost+Ridge market_history obtains rank MAE 3.20 and point MAE 67.34; Ridge market_history has lowest point MAE 66.22. Training through 2026: selected Ridge signals for qualification and GradientBoosting market_history for final rank, no 2027 forecast without 2027 inputs.

## Network / actual analysis

Raw 1975–2024 votes and verified aggregate-matching 2025/26 JSON yield 1,140 and 1,430 positive vote rows for 2025 and 2026. Country graph excludes Rest of World. Directed weight is points divided by co-participation years multiplied by log(1+years); mutual affinity is geometric mean. Louvain seed 42, PageRank weighted, KMeans pair-feature standardization k=2–9.

| Cutoff | Countries | Directed links | Communities | Modularity | ARI vs last |
|---|---:|---:|---:|---:|---:|
| 2024 |49|2182|3|0.1192|—|
| 2025 |49|2190|4|0.1162|0.6063|
| 2026 |49|2198|3|0.1137|0.5675|

Ukraine, Sweden and Russia retain the three highest historical PageRank values at all cutoffs. Historical presence includes inactive countries, not a forecast of current participation. Greece–Cyprus remains highest mutual affinity. KMeans silhouette favors k=2 (0.494, 0.492, 0.480); country Louvain communities and pair KMeans are different clustering objects. Low modularity means weak community separation. Neither association nor community is proof of political causation.

2025 juries and public favor different winners: Austria and Israel respectively; final jury/public rank correlation 0.202. 2026 both favor Bulgaria, correlation 0.528. 2025 semifinal points reflect public only, 2026 both jury and audience. Normalize stage totals separately.

## Complete outputs

See outputs/revision CSV files for the official scoreboard audit, every country's predicted/actual points, ranks, eligibility, model-validation tables, confusion matrices, component errors, network affinities, KMeans diagnostics and updated training tables. For final MAE, omitted finalists are not invented as zero; coverage is separately measured. All original outputs are retained. See data/SOURCES_2025_2026.md for URLs and snapshot limitations. 10 unit tests passed (legacy and extension). The tutorial/documentary presentation's old stated percentages are not reused as model performance because their denominators and original model artifacts are not verifiable.

Limitations: historical 2019, 2022–24 split/total differences; missing 2017/2021/2022 labels; 2022 duplicate record exclusion; archived snapshot dates unknown; 2026 April market published only top 15 (bottom 20 tied), 2026 semi markets are qualification percentages rather than the original bookmaker decimal odds. Actual results extracted after contest for retrospective validation; no claim of pre-contest publication. Official bilateral individual edge cross-check unavailable; aggregate validation performed. Model selection should be repeated with dated consistent snapshots, post-2026 prospective tests and uncertainty calibration.

