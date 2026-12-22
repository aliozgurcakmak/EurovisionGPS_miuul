# Data provenance

All original data files are retained unchanged (same Git blob IDs). Only their
paths were reorganized.

- `raw/`: archived Eurovision voting datasets, source fan polls, and raw MyESC
  snapshots.
- `processed/eurovision_master_clean.csv`: authoritative 598-row, 17-column
  master snapshot (2015–2025, with 2025 forecast inputs).
- `processed/full_togetherness_df.csv`: original bilateral voting metric, 2,467 rows.
- `processed/last_sets/`: original merged inputs and named 49-country
  political-network partition.
- `processed/archive/`: other historical clustering exports.
- `snapshots/`: four CSV literals extracted from the original `Model.py`
  that rebuild the final-stage inputs. No values have been invented.

The model uses the committed master dataset and the final-stage literals,
not live betting websites or post-contest results. Political tables use the
archived relationship and cluster exports. Raw data-preparation scripts remain
in `legacy/` for provenance; the original partially manual workflow cannot be
reconstructed identically from the current sources without editorial decisions.

Source context: DataGrave historical votes, My Eurovision Scoreboard,
Eurovisionworld polls and odds, and derived cluster metrics, as identified by
the original project and presentation. Refer to the source providers for
redistribution conditions; no new data license is asserted.
