"""Noninteractive plots for the archived experiment."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE = "#3668A7"
PURPLE = "#7651A8"
TEAL = "#117C83"
MUTED = "#B3BAC5"


def save_plot(fig, path: Path):
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def bar_chart(frame, name, value, title, label, output, limit=None):
    data = frame if limit is None else frame.head(limit)
    data = data.iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, max(4, len(data) * .34)))
    bars = ax.barh(data[name], data[value], color=BLUE)
    ax.bar_label(bars, fmt="%.3g", padding=4, fontsize=8)
    ax.margins(x=.15)
    ax.set(title=title, xlabel=label)
    ax.spines[["top", "right"]].set_visible(False)
    save_plot(fig, output)


def write_plots(tables, output: Path):
    for stage in ("sf1", "sf2"):
        frame = tables[stage].iloc[::-1]
        fig, ax = plt.subplots(figsize=(9, 6))
        bars = ax.barh(frame["Country"], frame["Normalized_ESC_Score"],
                       color=[TEAL if q else MUTED for q in frame["Qualified"]])
        ax.bar_label(bars, padding=4, fontsize=8)
        ax.margins(x=.12)
        ax.set(title=f"2025 {stage.upper()} — archived regression prediction",
               xlabel="Normalized ESC points")
        ax.spines[["top", "right"]].set_visible(False)
        save_plot(fig, output / f"{stage}.png")

    data = tables["final"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 10))
    ax.barh(data["Country"], data["Jury_Score_Scaled"], label="Jury proxy", color=BLUE)
    ax.barh(data["Country"], data["Televote_Score_Scaled"],
            left=data["Jury_Score_Scaled"], label="Televote proxy", color=PURPLE)
    total = data["Jury_Score_Scaled"] + data["Televote_Score_Scaled"]
    for y, score, label in zip(range(len(data)), total, data["ESC_Score"]):
        ax.text(score + 3, y, str(label), va="center", fontsize=8)
    ax.margins(x=.12)
    ax.set(title="2025 final — archived Random Forest prediction",
           xlabel="Normalized points (displayed totals truncated as in original)")
    ax.legend(loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    save_plot(fig, output / "final.png")

    for filename, col, label, title in (
        ("classification_loyo", "Accuracy", "Accuracy (%)", "Decision Tree — LOYO"),
        ("regression_loyo", "RMSE", "RMSE (points)", "Random Forest — LOYO"),
    ):
        data = tables[filename]
        values = data[col] * (100 if col == "Accuracy" else 1)
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.bar(data["Year"].astype(str), values, color=BLUE)
        ax.axhline(values.mean(), linestyle="--", color=PURPLE, label=f"Mean {values.mean():.2f}")
        ax.set(title=title, xlabel="Held-out year", ylabel=label)
        if col == "Accuracy":
            ax.set_ylim(0, 100)
        ax.legend()
        ax.spines[["top", "right"]].set_visible(False)
        save_plot(fig, output / f"{filename}.png")

    bar_chart(tables["pagerank"], "Country", "PageRank_Score", "Archived political network — PageRank", "PageRank score", output / "pagerank.png", 15)
    bar_chart(tables["weighted_influence"], "Country", "Weighted_Influence", "Archived political network — weighted influence", "Weighted influence", output / "weighted_influence.png", 15)
    bar_chart(tables["cluster_summary"].sort_values("Country_Count", ascending=False),
              "Cluster_Name", "Country_Count", "Archived Louvain clusters", "Countries", output / "clusters.png")
    if "kmeans_diagnostics" in tables:
        data = tables["kmeans_diagnostics"]
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(data["k"], data["WCSS"], "o-", color=BLUE)
        ax.set(title="KMeans elbow (archived relationship metrics)", xlabel="k", ylabel="WCSS")
        ax.spines[["top", "right"]].set_visible(False)
        save_plot(fig, output / "kmeans_elbow.png")
