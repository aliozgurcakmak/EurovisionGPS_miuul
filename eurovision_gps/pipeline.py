"""One deterministic, non-destructive entry point for the original experiment."""
import hashlib
import json
from pathlib import Path

from .config import MASTER_DATA, SNAPSHOTS, CLUSTERS, TOGETHERNESS
from .data import load_master
from .models import classify_finalists, classification_loyo, regress_semifinals, regression_loyo, predict_final
from .politics import political_reports, kmeans_diagnostics


def run(output, *, plots=True, diagnostics=True, master=MASTER_DATA,
        snapshots=SNAPSHOTS, clusters=CLUSTERS, relationships=TOGETHERNESS):
    output = Path(output)
    sources = [Path(master), Path(clusters), Path(relationships), *sorted(Path(snapshots).glob("*.csv"))]
    checksums = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}
    frame = load_master(master)
    classification, classifier_metrics = classify_finalists(frame)
    semis, regressor_metrics, filled = regress_semifinals(frame)
    tables = {
        "classification": classification,
        "classification_loyo": classification_loyo(frame),
        **semis,
        "regression_loyo": regression_loyo(filled),
        "final": predict_final(filled, snapshots),
        **political_reports(clusters, relationships),
    }
    if diagnostics:
        tables["kmeans_diagnostics"] = kmeans_diagnostics(tables["togetherness"])
    metrics = {
        "source": "archived GitHub Model.py (not the later Canva ensemble)",
        "master_rows": len(frame),
        "decision_tree_loyo_mean_accuracy": float(tables["classification_loyo"]["Accuracy"].mean()),
        "random_forest_loyo_mean_rmse": float(tables["regression_loyo"]["RMSE"].mean()),
        **classifier_metrics,
        **regressor_metrics,
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, data in tables.items():
        data.to_csv(output / f"{name}.csv", index=False)
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    (output / "input_checksums.json").write_text(json.dumps(
        {Path(path).name: digest for path, digest in checksums.items()}, indent=2
    ) + "\n", encoding="utf-8")
    if plots:
        from .reporting import write_plots
        write_plots(tables, output)

    # Fail loudly if an input was changed accidentally.
    for path, expected in checksums.items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f"Input data changed during the run: {path}")
    return tables, metrics
