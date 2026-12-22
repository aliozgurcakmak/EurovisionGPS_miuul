"""Political network outputs from the archived voting-affinity snapshots.

The original Louvain fit had no fixed seed and its raw workflow overwrote data.
Use the committed partition as the authoritative historical output rather than
silently relabeling countries with a new clustering fit.
"""
from pathlib import Path

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .config import CLUSTERS, TOGETHERNESS, RANDOM_STATE


def political_reports(clusters_path: Path = CLUSTERS, relationships_path: Path = TOGETHERNESS):
    clusters = pd.read_csv(clusters_path).drop(columns=["Unnamed: 0"], errors="ignore")
    relations = pd.read_csv(relationships_path).drop(columns=["Unnamed: 0"], errors="ignore")
    # The historical script used 0 for unmatched country labels. Exclude those
    # placeholders from named country links (the CSV stores them as strings).
    named = relations[relations["Country"].ne("0")].copy()
    best = (
        named.sort_values("Relationship_Score", ascending=False)
        .groupby("To Country", sort=False, as_index=False).head(1)
        [["To Country", "Country", "Relationship_Score"]]
        .rename(columns={"To Country": "Country", "Country": "Best_Friend"})
        .sort_values("Country")
    )
    cluster_summary = clusters.groupby(
        ["Cluster", "Cluster_Name"], as_index=False
    ).agg(Country_Count=("Country", "size"), Mean_PageRank=("PageRank_Score", "mean"),
          Mean_Weighted_Influence=("Weighted_Influence", "mean"))
    return {
        "political_clusters": clusters,
        "cluster_summary": cluster_summary,
        "togetherness": relations,
        "best_friends": best,
        "pagerank": clusters[["Country", "Cluster_Name", "PageRank_Score"]].sort_values("PageRank_Score", ascending=False),
        "weighted_influence": clusters[["Country", "Cluster_Name", "Weighted_Influence", "Scaled_Influence"]].sort_values("Weighted_Influence", ascending=False),
    }


def kmeans_diagnostics(relations):
    """Recompute archived KMeans elbow/silhouette diagnostics from the cached metric."""
    frame = relations.copy()
    col = "Relationship_Score"
    low, high = frame[col].quantile([0.01, 0.99])
    span = high - low
    frame[col] = frame[col].clip(low - 1.5 * span, high + 1.5 * span)
    frame = frame[frame["Country"].ne("0")]
    x = StandardScaler().fit_transform(frame[["Score_From_Others", "Score_From_Country", col]])
    records = []
    with threadpool_limits(limits=1):
        for k in range(2, 10):
            model = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10).fit(x)
            records.append({
                "k": k, "WCSS": model.inertia_,
                "Silhouette": silhouette_score(x, model.labels_),
            })
    return pd.DataFrame(records)
