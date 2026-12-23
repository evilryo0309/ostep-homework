"""The code that reads the raw data gives answers worked out by hand."""

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import analysis
from measure import Experiment, collect

POLICY = ROOT.parent / "vm-beyondphys-policy"


class Summaries(unittest.TestCase):
    def test_groups_rows_and_gives_the_median_and_the_middle_half(self):
        rows = [{"pages": "4", "ns": ns} for ns in ("9", "1", "2", "3", "4")]
        rows.append({"pages": "8", "ns": "7"})
        groups = analysis.summarise(rows, ["pages"], "ns")
        self.assertEqual(groups[("4",)], analysis.Summary(median=3, low=2, high=4, count=5))
        self.assertEqual(groups[("8",)], analysis.Summary(median=7, low=7, high=7, count=1))

    def test_reads_the_rows_that_a_run_wrote(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tlb.csv"
            path.write_text("round,pages,ns\n1,4,1.5\n")
            self.assertEqual(analysis.load(folder, "tlb"), [{"round": "1", "pages": "4", "ns": "1.5"}])


class LruHitRates(unittest.TestCase):
    def test_counts_hits_like_a_cache_worked_by_hand(self):
        # 1 miss, 2 miss, 1 hit, 3 miss and evicts 2, 2 miss and evicts 1, 3 hit
        self.assertAlmostEqual(analysis.lru_hit_rate([1, 2, 1, 3, 2, 3], 2), 100 * 2 / 6)

    def test_agrees_with_the_simulator_of_the_book_on_the_short_ls_trace(self):
        trace = POLICY / "hw/vpn_trace.txt"
        for size in (1, 3, 10):
            with self.subTest(size=size):
                output = subprocess.run(
                    [sys.executable, "paging-policy.py", "-f", trace, "-C", str(size), "-p", "LRU", "-c", "-N"],
                    cwd=POLICY, capture_output=True, text=True, check=True,
                ).stdout
                expected = float(output.split("hitrate")[1])
                self.assertAlmostEqual(analysis.lru_hit_rate(analysis.read_trace(trace), size), expected, places=2)


class Collecting(unittest.TestCase):
    def setUp(self):
        self.asked = []

    def runner(self, reply):
        def run(config):
            self.asked.append(config["n"])
            return reply(config)
        return run

    def test_every_round_measures_every_configuration_once(self):
        experiment = Experiment("demo", [{"n": 1}, {"n": 2}, {"n": 3}], rounds=4,
                                run=self.runner(lambda c: [{"ms": c["n"] * 10}]))
        rows = collect(experiment, shuffle=list.reverse, load=lambda: 0.5)
        self.assertEqual(self.asked, [3, 2, 1] * 4)
        self.assertEqual(rows[0], {"round": 1, "load": 0.5, "n": 3, "ms": 30})
        self.assertEqual([row["round"] for row in rows], [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4])

    def test_a_failed_measurement_stops_the_run(self):
        def fail(config):
            raise ValueError("lost updates")
        with self.assertRaisesRegex(ValueError, "lost updates"):
            collect(Experiment("demo", [{"n": 1}], rounds=1, run=fail), shuffle=list.reverse, load=lambda: 0)


class ValgrindTrace(unittest.TestCase):
    def test_keeps_the_whole_trace_beside_the_first_5000_references(self):
        with tempfile.TemporaryDirectory() as folder:
            lines = ["==1== lackey"] + ["I  04001090,3", " L 1ffefffe70,8"] * 3000
            Path(folder, "trace.txt").write_text("\n".join(lines))
            subprocess.run([sys.executable, POLICY / "hw/parse_valgrind.py"], cwd=folder, check=True, capture_output=True)
            short = analysis.read_trace(Path(folder, "vpn_trace.txt"))
            full = analysis.read_trace(Path(folder, "vpn_trace_full.txt.gz"))
        self.assertEqual((len(short), len(full)), (5000, 6000))
        self.assertEqual(full[:2], [0x4001, 0x1FFEFFF])


if __name__ == "__main__":
    unittest.main()
