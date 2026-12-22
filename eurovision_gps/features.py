"""Compatibility feature engineering extracted from the archived Model.py.

This intentionally retains historical experimental behaviour, not a leak-free
modern training methodology. See README for known limitations.
"""
import pandas as pd

from .config import ENGINEERED_FEATURES, PREDICTION_YEAR


def numeric_columns(frame: pd.DataFrame) -> list[str]:
    return [column for column in frame.columns
            if frame[column].dtype != "O" and frame[column].nunique() >= 10]


def legacy_mean_fill(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    result = frame.copy()
    columns = numeric_columns(result)
    for name in columns:
        result[name] = result[name].fillna(result[name].mean())
    return result, columns


def engineer_features(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, list[str], pd.DataFrame]:
    filled, columns = legacy_mean_fill(frame)
    train = filled[filled["Year"] < PREDICTION_YEAR].copy()
    test = filled[filled["Year"] == PREDICTION_YEAR].copy()

    for dataset in (train, test):
        dataset["Fan_Odds_Agreement"] = dataset["Score_MyESC"] * dataset["Odds_Rank"]
        dataset["Politik_Guc"] = dataset["Weighted_Influence"] * dataset["PageRank_Score"]
        dataset["Relative_Fan_Score"] = dataset["Score_MyESC"] / train["Score_MyESC"].max()
        dataset["Odds_Confidence"] = dataset["Odds_Rank"] - train["Odds_Rank"].mean()
        dataset["Composite_Influence"] = (dataset["Scaled_Influence"] + dataset["Odds_Rank"]) / 2
        dataset["Cluster_Country_Count"] = dataset.groupby(["Year", "Stage", "Cluster"])["Country"].transform("count")
        dataset["Cluster_Support_Count"] = dataset["Cluster_Country_Count"] - 1
        dataset["Countries_Per_Stage"] = dataset.groupby(["Year", "Stage"])["Country"].transform("count")
        dataset["Cluster_Support_Ratio"] = dataset["Cluster_Support_Count"] / dataset["Countries_Per_Stage"]

    history = train.copy()
    groups = history.groupby("Country")
    history["Final_Qual_Ratio_3y"] = groups["Final_Qual"].transform(lambda x: x.shift(1).rolling(3, min_periods=1).mean())
    history["ESC_Score_3y_avg"] = groups["ESC_Score"].transform(lambda x: x.shift(1).rolling(3, min_periods=1).mean())
    history["Odds_Delta"] = history["Odds_Rank"] - groups["Odds_Rank"].shift(1)
    history["Fan_Momentum"] = history["Score_MyESC"] - groups["Score_MyESC"].shift(1)
    history["Fan_ESC_Disagreement"] = history["Rank_MyESC"] - history["ESC_Rank"]
    wins = history[history["ESC_Rank"] == 1].groupby("Country").size()
    top5 = history[history["ESC_Rank"] <= 5].groupby("Country").size()
    history["Past_ESC_Wins"] = history["Country"].map(wins).fillna(0)
    history["Past_Top5"] = history["Country"].map(top5).fillna(0)
    historical = history[[
        "Year", "Country", "Final_Qual_Ratio_3y", "ESC_Score_3y_avg",
        "Odds_Delta", "Fan_Momentum", "Fan_ESC_Disagreement", "Past_ESC_Wins", "Past_Top5",
    ]]
    train = train.merge(historical, on=["Year", "Country"], how="left").fillna(0)
    test = test.merge(historical.groupby("Country").last().reset_index(),
                      on="Country", how="left").fillna(0)
    features = [c for c in columns if c not in {"Year", "Final_Qual", "ESC_Score", "ESC_Rank"}]
    return train, test, features + ENGINEERED_FEATURES, filled
