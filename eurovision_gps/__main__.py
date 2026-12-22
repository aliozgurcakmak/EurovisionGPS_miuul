"""Usage: python -m eurovision_gps --output outputs"""
import argparse
from pathlib import Path

from .config import ROOT
from .pipeline import run


def main():
    parser = argparse.ArgumentParser(description="Reproduce the archived Eurovision GPS 2025 predictions.")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs", help="Directory for generated CSV, JSON and PNG files")
    parser.add_argument("--no-plots", action="store_true", help="Write only machine-readable results")
    parser.add_argument("--skip-diagnostics", action="store_true", help="Skip optional KMeans elbow/silhouette calculation")
    args = parser.parse_args()
    tables, metrics = run(args.output, plots=not args.no_plots, diagnostics=not args.skip_diagnostics)
    print("Decision Tree LOYO accuracy:", f"{metrics['decision_tree_loyo_mean_accuracy']:.2%}")
    print("Random Forest LOYO RMSE:", f"{metrics['random_forest_loyo_mean_rmse']:.2f}")
    print("\nArchived GitHub final ranking:")
    print(tables["final"].to_string(index=False))
    print(f"\nReports saved in {args.output.resolve()}")


if __name__ == "__main__":
    main()
