"""The graphs and tables in the repo are the ones that the raw data gives."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from matplotlib.testing.compare import compare_images

import graphs


class Graphs(unittest.TestCase):
    def test_drawing_again_from_the_raw_data_gives_the_graphs_and_tables_in_the_repo(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            with redirect_stdout(io.StringIO()):
                graphs.main(out)
            recorded = {path.name for path in (ROOT / "graphs").iterdir()}
            self.assertEqual({path.name for path in (out / "graphs").iterdir()}, recorded)
            for name in recorded:
                with self.subTest(name):
                    difference = compare_images(str(ROOT / "graphs" / name), str(out / "graphs" / name), tol=1)
                    self.assertIsNone(difference)
            self.assertEqual((out / "results.md").read_bytes(), (ROOT / "results.md").read_bytes())


if __name__ == "__main__":
    unittest.main()
