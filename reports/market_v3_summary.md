# Market v3 — historical results through 2026

The new experiment is independent from the original Random Forest pipeline and
v2 presentation-matching reconstruction. No archived outputs are overwritten.
Model selection uses prior-year folds only; 2025–26 are retrospective research,
not forecasts published at those times.

## Summary (strictly dated input horizons)

| Year | Selected semifinal model | Qualifiers | Pre-first-show final MAE | Pre-jury final model | Pre-jury final MAE | Top 10 |
|---|---|---:|---:|---|---:|---:|
| 2025 | Random Forest (odds + OGAE) | 15/20 | 79.06 | Fitted power (odds) | 76.34 | 7/10 |
| 2026 | Coherent market (logit shift to sum 10) | 19/20 | 94.18 | Ridge (odds + OGAE) | 67.04 | 8/10 |

2026 pre-jury market-power baseline MAE 78.90: reduction 15.0%.
2025 pre-jury fixed-power baseline MAE 76.12; selected model does not improve it.
Early 2025 covers 21/26 actual finalists; 2026 covers 24/25. The early point MAE
reports errors for the common field (the union-based MAE is also reported).
The 2025 power model independently yields Sweden, Austria, France before and
after the semifinals, as in the presentation, but the true top 3 is Austria,
Israel, Estonia. 2026 pre-jury top 3 Finland, Australia, Greece; Bulgaria won
with 516 and was seventh in this forecast. Neither selected forecast predicts
the winner correctly. The closed split market diagnostic and the post-jury
May 16 sensitivity are not strict same-cutoff evidence.

A hindsight-only ranking of tested final-lineup candidates by target-year MAE
gives CatBoost + Ridge with odds and lagged country history for both 2025
(66.98) and 2026 (63.94). This is **not** the independently selected model.

## Through-2026 recommendation

Validation folds 2023–26: coherent market (semis); fitted market power (early
final); Ridge + market (pre-jury final). These are configurations, not forecasts
for an unseen year. Only four independent validation editions; further
timestamped snapshots and future prospective validation are essential.

See [selected models](../outputs/market_v3/selected_models.csv),
[metrics](../outputs/market_v3/test_metrics.csv),
[all candidates](../outputs/market_v3/candidate_validation.csv),
[diagnostics](../outputs/market_v3/diagnostic_metrics.csv), and
[data provenance](../data/market_v3/README.md).
