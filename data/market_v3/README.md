# Dated market data v3

All CSVs are transcriptions of public numerical tables, not fabricated snapshots.
Each row identifies the source. Countries are canonicalized inside the pipeline.
Dates are publication dates; time of day is only known where the source states it.

- `dated_odds.csv`: complete published winner (%) and qualification (%) markets,
  2022–2026. The pre-first-show run freezes winner odds 2022-05-07, 2023-03-16,
  2024-05-06, 2025-05-12, 2026-05-10; semifinal 1/2 dates:
  2022-05-09/05-06, 2023-05-07/05-07, 2024-05-04/05-04,
  2025-05-12/05-10, 2026-05-10/05-10. 2022/2025 additionally contain later
  stage-specific archives, not used in the pre-first-show pipeline.
  Final-lineup forecasts use 2022-05-13, 2023-05-12, 2024-05-10,
  2025-05-16, 2026-05-15 (before final jury voting). In 2024 the published
  lineup contains Netherlands; its subsequent disqualification is not known
  at prediction time. The scores report common coverage and all-field MAE.
  Qualifying probabilities are not normalized to sum to 1: ten qualify.
  Winner probabilities are normalized; published figures rounded, and <1%
  is represented by the interval midpoint 0.5% with a censor flag. Source
  ordering breaks ties. Semi-2 2025 14 May Malta is 89% as printed in the
  table (prose says 88%); the table controls. May 10 Armenia is printed 4`0% (a stray backtick), transcribed as 40%; the table then sums to 996%. 2023 March winner market is
  considerably earlier than other seasons: later complete 37-country snapshot
  not recovered. Momentum is missing if comparable earlier tables are absent.
- `ogae.csv`: Eurovisionworld published positive OGAE scores for 2018, 2019,
  2021–2026. Dates: 2018-04-29, 2019-04-30, 2021-05-07, 2022-04-29,
  2023-04-28, 2024-04-27, 2025-05-03, 2026-05-05. Countries not listed have
  zero *published* points; not a claim all underlying ballots were available.
  The 2024 published sum (2370) is not divisible by 58, so do not infer complete
  ballots or voter counts. 2021 similarly totals 2493. No synthetic vote rows.
- `historical_results.csv`: 480 performances from community-maintained
  [EurovisionAPI dataset](https://github.com/EurovisionAPI/dataset/tree/main/data/senior)
  (2016–2019, 2021–2024), per-country ID mapped using contestant directory
  names. The split points reconcile to the total and edition score budgets;
  2023–24 semifinal single total is the televote. Historical source is not
  presented as an official EBU dump or independently audited country by
  country. It resolves the missing 2023 Ireland row and duplicate 2022
  San Marino (Romania actually ninth, 118 points; San Marino 14th, 50 points).
  Official 2025/26 totals are inherited from data/actual_*.csv, validated in v2.
- `decimal_archive.csv`: 608 decimal prices recovered directly from the
  original `Data Preparation/OddDatas.py`, archived 2015–2025; capture time
  and market type not independently verified. In 2015–24 semifinal sum(1/odds)
  around 10.5–10.8 suggests qualification odds; 2025 semifinals 2.47/2.00
  differ dramatically, indicating market inconsistency. Excluded from strict
  calibration (not all semi rows can be treated as qualification); transforms
  exported separately. Final sum(1/odds) is raw overround, not a true
  probability; 2025 final market has all entries unlike previous finalist
  fields. No odds-based trading recommendations.
- `split_market_archive.csv`: Eurovisionworld closed jury-winner and
  televote-winner markets, complete 2022–26. Numeric odds count and median
  recorded for each entry; some bookmaker verification dates are after the
  live final; common exact cutoff cannot be certified. These are for a
  separate diagnostic only; never mixed into dated validation or selection.
- `live_final_2026.csv`: two dated full 25-entry May 16 snapshots after the
  jury voted but before the final show. Separate late sensitivity only.

2020 canceled. Eurojury 2025 not held; not imputed. MyESC, original polls and
undated market snapshots remain in v1/v2, not used for the strict dated v3 test.
