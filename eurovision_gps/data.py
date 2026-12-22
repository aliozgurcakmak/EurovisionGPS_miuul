"""Read the committed data and reconstruct the original final-stage inputs.

The 2025 final snapshots are extracted verbatim from the historical Model.py.
Names, rounding and missing-value behaviour intentionally match the archived
script. Inputs are never overwritten.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from .config import MASTER_DATA, PREDICTION_YEAR, SNAPSHOTS


def load_master(path: Path = MASTER_DATA) -> pd.DataFrame:
    frame = pd.read_csv(path)
    required = {
        "Unnamed: 0", "Year", "Stage", "Country", "Edition", "Final_Qual",
        "ESC_Score", "ESC_Rank", "Score_MyESC", "Rank_MyESC", "Odds_Rank",
        "Cluster", "Cluster_Name", "PageRank_Score", "Weighted_Influence",
        "Scaled_Influence", "Poll_Score_y",
    }
    if missing := required.difference(frame.columns):
        raise ValueError(f"Master data is missing columns: {sorted(missing)}")
    if set(frame["Year"]) != {2015,2016,2017,2018,2019,2021,2022,2023,2024,2025}:
        raise ValueError("This compatibility pipeline requires the archived 2015–2025 dataset.")
    return frame


def prepare_final_inputs(frame: pd.DataFrame, snapshots: Path = SNAPSHOTS) -> pd.DataFrame:
    finalists = pd.read_csv(snapshots / "finalists_2025.csv")
    finalists = finalists.drop(columns=["Unnamed: 0", "Unnamed: 0.1"])
    # The original notebook discarded the last 20 rows and rebuilt them.
    # Verify that they are the same countries before replacing them.
    count = len(finalists)
    old_tail = frame.tail(count)
    if (
        not ((old_tail["Year"] == PREDICTION_YEAR) & (old_tail["Stage"] == "f")).all()
        or old_tail["Country"].tolist() != finalists["Country"].tolist()
    ):
        raise ValueError("The master data no longer matches the archived finalist snapshot.")
    result = pd.concat(
        [frame.iloc[:-count].drop(columns=["Unnamed: 0"]), finalists],
        ignore_index=True,
    )
    final_mask = (result["Year"] == PREDICTION_YEAR) & (result["Stage"] == "f")
    columns = [
        "Final_Qual", "ESC_Score", "ESC_Rank", "Score_MyESC",
        "Rank_MyESC", "Odds_Rank", "Poll_Score_y",
    ]
    result.loc[final_mask, columns] = np.nan

    fan = pd.read_csv(snapshots / "myesc_final_2025.csv")
    fan["Scoreboard_Points"] = MinMaxScaler().fit_transform(fan[["Scoreboard_Points"]])
    odds = pd.read_csv(snapshots / "odds_2025.csv")
    odds = odds[odds["Edition"] == "2025 Final"].copy()
    odds["Odd"] = 1 - MinMaxScaler().fit_transform(odds[["Odd"]])
    polls = pd.read_csv(snapshots / "polls_final_2025.csv")
    polls.columns = polls.columns.str.strip()

    countries = result.loc[final_mask, "Country"]
    result.loc[final_mask, "Score_MyESC"] = countries.map(fan.set_index("Country")["Scoreboard_Points"])
    rank_series = result.loc[final_mask].sort_values("Score_MyESC", ascending=False).reset_index()
    rank_map = {row["Country"]: rank + 1 for rank, row in rank_series.iterrows()}
    result.loc[final_mask, "Rank_MyESC"] = countries.map(rank_map)
    result.loc[final_mask, "Poll_Score_y"] = countries.map(polls.set_index("Country")["Score"])
    result.loc[final_mask, "Odds_Rank"] = countries.map(odds.set_index("Country")["Odd"])
    return result
