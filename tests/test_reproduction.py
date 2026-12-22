import hashlib
from pathlib import Path
import tempfile
import unittest

import pandas as pd
from pandas.testing import assert_frame_equal

from eurovision_gps.config import MASTER_DATA, SNAPSHOTS, CLUSTERS, TOGETHERNESS
from eurovision_gps.pipeline import run

EXPECTED = Path(__file__).parent / "expected"


class ReproductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.tmp.name)
        cls.sources = [MASTER_DATA, CLUSTERS, TOGETHERNESS, *SNAPSHOTS.glob("*.csv")]
        cls.before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.sources}
        cls.tables, cls.metrics = run(cls.output, plots=False, diagnostics=False)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_original_model_tables(self):
        for name in ("classification", "classification_loyo", "sf1", "sf2", "regression_loyo", "final"):
            with self.subTest(table=name):
                expected = pd.read_csv(EXPECTED / f"{name}.csv")
                actual = pd.read_csv(self.output / f"{name}.csv")
                assert_frame_equal(actual, expected, check_dtype=False, rtol=1e-10, atol=1e-10)

    def test_reference_metrics(self):
        self.assertAlmostEqual(self.metrics["training_r2"], 0.9759997736085174, places=10)
        self.assertAlmostEqual(self.metrics["training_rmse"], 18.50089880749265, places=10)
        self.assertAlmostEqual(self.metrics["random_forest_loyo_mean_rmse"], 76.49666666666667, places=10)

    def test_final_and_semifinal_counts(self):
        self.assertEqual(len(self.tables["classification"]), 20)
        self.assertEqual(len(self.tables["sf1"]), 15)
        self.assertEqual(len(self.tables["sf2"]), 16)
        self.assertEqual(len(self.tables["final"]), 26)
        for stage in ("sf1", "sf2"):
            self.assertEqual(int(self.tables[stage]["Qualified"].sum()), 10)

    def test_archived_political_partition(self):
        self.assertEqual(len(self.tables["political_clusters"]), 49)
        self.assertEqual(self.tables["cluster_summary"]["Country_Count"].tolist(), [17, 9, 15, 8])
        archived = pd.read_csv(CLUSTERS).drop(columns=["Unnamed: 0"])
        assert_frame_equal(self.tables["political_clusters"], archived)

    def test_inputs_unchanged(self):
        self.assertEqual(self.before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.sources})

    def test_outputs_are_repeatable(self):
        with tempfile.TemporaryDirectory() as second_dir:
            again, _ = run(second_dir, plots=False, diagnostics=False)
            for name, frame in self.tables.items():
                assert_frame_equal(frame, again[name])


if __name__ == "__main__":
    unittest.main()
