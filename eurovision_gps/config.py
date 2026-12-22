"""File locations and configuration for the archived 2025 experiment."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTER_DATA = ROOT / "data" / "processed" / "eurovision_master_clean.csv"
SNAPSHOTS = ROOT / "data" / "snapshots"
CLUSTERS = ROOT / "data" / "processed" / "last_sets" / "final_network_clusters_named.csv"
TOGETHERNESS = ROOT / "data" / "processed" / "full_togetherness_df.csv"
PREDICTION_YEAR = 2025
RANDOM_STATE = 42
SEMI_STAGES = ("sf1", "sf2")
QUALIFIERS_PER_SEMI = 10
POINTS_PER_COUNTRY = 58
BASE_FEATURES = [
    "Score_MyESC", "Rank_MyESC", "Odds_Rank", "PageRank_Score",
    "Weighted_Influence", "Scaled_Influence",
]
ENGINEERED_FEATURES = [
    "Fan_Odds_Agreement", "Politik_Guc", "Relative_Fan_Score",
    "Odds_Confidence", "Composite_Influence", "Cluster_Support_Ratio",
    "Final_Qual_Ratio_3y", "ESC_Score_3y_avg", "Odds_Delta",
    "Fan_ESC_Disagreement", "Fan_Momentum", "Past_ESC_Wins", "Past_Top5",
]
JURY_FEATURES = [
    "Odds_Rank", "PageRank_Score", "Weighted_Influence", "Politik_Guc",
    "Composite_Influence", "Past_ESC_Wins", "ESC_Score_3y_avg",
]
TELEVOTE_FEATURES = [
    "Score_MyESC", "Rank_MyESC", "Fan_Odds_Agreement",
    "Fan_Momentum", "Fan_ESC_Disagreement", "Relative_Fan_Score",
    "Cluster_Support_Ratio",
]
