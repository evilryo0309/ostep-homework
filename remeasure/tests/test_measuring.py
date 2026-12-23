"""The measuring command writes what the graphs and tables read. No test here checks how long anything takes."""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import analysis
import measure
import paging
import servers
import tables


class MeasuringTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)


class Command(MeasuringTest):
    def measure(self, *names):
        def catalogue(programs):
            return [
                measure.Experiment("first", [{"n": 1}, {"n": 2}], 3, lambda config: [{"ms": config["n"] * 10}]),
                measure.Experiment("second", [{"n": 5}], 1, lambda config: [{"ms": 50}]),
            ]

        run = self.folder / "data" / "run-3"
        with redirect_stdout(io.StringIO()):
            measure.main([str(run), *names], catalogue)
        return run

    def test_without_names_it_records_every_experiment_and_the_machine(self):
        run = self.measure()
        self.assertEqual({path.name for path in run.iterdir()}, {"first.csv", "second.csv", "machine.json"})
        results = sorted((row["round"], row["n"], row["ms"]) for row in analysis.load(run, "first"))
        self.assertEqual(results, [(r, n, ms) for r in "123" for n, ms in (("1", "10"), ("2", "20"))])

    def test_with_a_name_it_records_only_that_experiment(self):
        run = self.measure("second")
        self.assertEqual({path.name for path in run.iterdir()}, {"second.csv", "machine.json"})

    def test_it_describes_the_machine_with_the_same_fields_as_the_recorded_runs(self):
        recorded = json.loads((ROOT / "data/run-1/machine.json").read_text())
        written = json.loads((self.measure("second") / "machine.json").read_text())
        self.assertEqual(written.keys(), recorded.keys())


class Experiments(MeasuringTest):
    def setUp(self):
        super().setUp()
        self.programs = measure.Programs(self.folder, cpu=min(os.sched_getaffinity(0)))

    def test_each_experiment_gives_the_columns_its_table_reads(self):
        experiments = {experiment.name: experiment for experiment in measure.experiments(self.programs)}
        self.assertEqual(experiments.keys(), {table[1] for table in tables.TABLES})
        for title, name, keys, value, _ in tables.TABLES:
            configs = experiments[name].configs
            for config in (configs[0], configs[-1]):
                with self.subTest(title, **config):
                    for result in experiments[name].run(config):
                        row = {**config, **result}
                        self.assertLessEqual(set(keys), row.keys())
                        self.assertGreater(float(row[value]), 0)

    def test_a_count_with_lost_updates_is_not_recorded(self):
        report = "Final Exact Value: {} (Expected: 4000000)\nElapsed Time: 12.5 ms\n"
        self.assertEqual(measure.elapsed_ms(report.format(4000000)), [{"ms": 12.5}])
        with self.assertRaisesRegex(ValueError, "lost updates"):
            measure.elapsed_ms(report.format(3999999))

    def test_the_simulator_gives_the_recorded_hit_rates_again(self):
        recorded = {
            (row["references"], row["seed"], row["cache"], row["policy"]): float(row["hit_rate"])
            for row in analysis.load(ROOT / "data/run-1", "locality")
        }
        for key in (("200", "0", "10", "LRU"), ("5000", "3", "20", "CLOCK, 1 bit"), ("5000", "9", "40", "RAND")):
            with self.subTest(key):
                references, seed, cache, policy = key
                config = {"references": int(references), "seed": int(seed), "cache": int(cache), "policy": policy}
                self.assertEqual(paging.measure(config), [{"hit_rate": recorded[key]}])


SHORT_ANSWER = """#!{python}
import socket
with socket.create_server(("127.0.0.1", {port})) as server:
    while True:
        client, _ = server.accept()
        with client:
            if client.recv(100):
                client.sendall(b"short")
"""


class ShortAnswers:
    """Stands in for `Programs`: every server it builds sends 5 bytes and hangs up."""

    def __init__(self, folder):
        self.program = folder / "short-answer"

    def build(self, source, port_flag):
        port = port_flag.removeprefix("-DPORT=")
        self.program.write_text(SHORT_ANSWER.format(python=sys.executable, port=port))
        self.program.chmod(0o755)
        return str(self.program)


class FileServers(MeasuringTest):
    def test_both_servers_answer_alone_and_during_a_big_transfer(self):
        programs = measure.Programs(self.folder)
        for server in ("blocking", "asynchronous"):
            for request in ("small file alone", "small file during a big one"):
                with self.subTest(server=server, request=request):
                    [result] = servers.measure(programs, {"server": server, "request": request})
                    self.assertGreater(result["ms"], 0)

    def test_an_answer_that_stops_early_is_not_recorded(self):
        with self.assertRaisesRegex(RuntimeError, "got 5 bytes"):
            servers.measure(ShortAnswers(self.folder), {"server": "blocking", "request": "1 MiB alone"})


if __name__ == "__main__":
    unittest.main()
