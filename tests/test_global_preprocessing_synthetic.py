import tempfile
import unittest
from pathlib import Path

from scripts.experiments.global_preprocessing_synthetic import make_benchmark


class GlobalPreprocessingSyntheticTests(unittest.TestCase):
    def test_make_benchmark_generates_nine_families(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            queries, gallery = make_benchmark(Path(tmp), families=9)

            self.assertEqual(len(queries), 27)
            self.assertEqual(len(gallery), 81)
            self.assertCountEqual(
                [
                    row["image_id"]
                    for row in queries + gallery
                    if row["kind"] == "near_duplicate" and row["family"] == 8
                ],
                [f"g-near_duplicate-08-{variant:02d}" for variant in range(4)],
            )
            self.assertTrue(all(Path(row["path"]).is_file() for row in queries + gallery))
