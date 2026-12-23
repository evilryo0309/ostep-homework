"""What the answers say must hold in the raw data of both runs."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))

import tables
from tables import RUNS, summary


def medians(run, experiment, keys, value, **only):
    return {key: cell.median for key, cell in summary(run, experiment, keys, value, **only).items()}


def in_both_runs(check):
    def test(self):
        for run in RUNS:
            with self.subTest(run=run):
                check(self, run)
    return test


class Tlb(unittest.TestCase):
    @in_both_runs
    def test_the_original_program_jumps_between_12_and_16_pages(self, run):
        ns = medians(run, "tlb", ["layout", "pages"], "ns_per_access")
        self.assertGreater(ns["same", "16"], 2 * ns["same", "12"])

    @in_both_runs
    def test_the_jump_goes_away_when_only_the_cache_line_moves(self, run):
        ns = medians(run, "tlb", ["layout", "pages"], "ns_per_access")
        self.assertLess(ns["spread", "16"], 1.3 * ns["spread", "12"])
        self.assertLess(ns["spread", "64"], 1.5 * ns["spread", "12"])

    @in_both_runs
    def test_one_line_per_page_costs_more_than_packed_lines_only_past_96_pages(self, run):
        ns = medians(run, "tlb_chase", ["layout", "lines"], "ns_per_access")
        self.assertLess(ns["spread", "64"], 1.5 * ns["dense", "64"])
        self.assertGreater(ns["spread", "128"], 1.8 * ns["dense", "128"])

    @in_both_runs
    def test_the_second_level_limit_is_near_2048_pages_and_not_256(self, run):
        ns = medians(run, "tlb_chase", ["layout", "lines"], "ns_per_access")
        extra = {lines: ns["spread", lines] - ns["dense", lines] for lines in ("256", "1024", "3072")}
        self.assertGreater(extra["3072"], 2 * extra["1024"])
        self.assertGreater(extra["3072"], 2 * extra["256"])


class Counters(unittest.TestCase):
    @in_both_runs
    def test_the_original_counter_is_far_above_its_one_thread_baseline(self, run):
        ms = medians(run, "approximate_counter", ["layout", "threads"], "ms", threshold="1024")
        self.assertGreater(ms["packed", "8"], 5 * ms["packed", "1"])

    @in_both_runs
    def test_padding_alone_makes_the_counter_at_least_three_times_faster(self, run):
        ms = medians(run, "approximate_counter", ["layout", "threads"], "ms", threshold="1024")
        self.assertLess(3 * ms["padded", "8"], ms["packed", "8"])

    @in_both_runs
    def test_padding_changes_little_when_one_thread_runs(self, run):
        ms = medians(run, "approximate_counter", ["layout", "threads"], "ms", threshold="1024")
        self.assertLess(abs(ms["padded", "1"] - ms["packed", "1"]), 0.5 * ms["packed", "1"])

    @in_both_runs
    def test_time_per_increment_does_not_grow_past_the_number_of_cpus(self, run):
        ms = medians(run, "mutex_counter", ["threads"], "ms")
        self.assertLess(ms[("100",)] / 100, 1.25 * ms[("8",)] / 8)


class OtherPrograms(unittest.TestCase):
    @in_both_runs
    def test_hand_over_hand_is_slower_at_every_thread_count(self, run):
        ms = medians(run, "list", ["lock", "threads"], "ms")
        for threads in ("1", "2", "4", "8", "16"):
            self.assertGreater(ms["hand over hand", threads], ms["one lock", threads])

    @in_both_runs
    def test_a_lock_per_bucket_wins_with_eight_threads(self, run):
        ms = medians(run, "hash_table", ["lock", "threads"], "ms")
        self.assertGreater(ms["one lock", "8"], 2 * ms["lock per bucket", "8"])

    @in_both_runs
    def test_reading_the_file_is_a_large_part_of_the_xor_time(self, run):
        ms = medians(run, "checksum", ["checksum"], "ms", megabytes="100")
        self.assertGreater(ms[("read only",)], 0.3 * ms[("XOR",)])

    @in_both_runs
    def test_gettimeofday_costs_far_less_than_a_system_call(self, run):
        ns = medians(run, "timers", ["timer"], "ns_per_call")
        self.assertLess(3 * ns[("gettimeofday",)], ns[("read_syscall",)])

    @in_both_runs
    def test_the_asynchronous_server_answers_during_a_big_transfer_but_sends_files_slowly(self, run):
        ms = medians(run, "servers", ["server", "request"], "ms")
        busy = "small file during a big one"
        self.assertGreater(ms["blocking", busy], 10 * ms["asynchronous", busy])
        self.assertGreater(ms["asynchronous", "1 MiB alone"], 50 * ms["blocking", "1 MiB alone"])


class LsTrace(unittest.TestCase):
    def test_the_first_5000_references_touch_13_pages_and_the_whole_trace_276(self):
        self.assertEqual(len(set(tables.ls_trace("short"))), 13)
        self.assertEqual(len(set(tables.ls_trace("full"))), 276)

    def test_eight_pages_are_enough_for_95_percent_of_the_whole_trace(self):
        rates = tables.ls_hit_rates("full")
        self.assertLess(rates[4], 95)
        self.assertGreater(rates[8], 95)


class Records(unittest.TestCase):
    @in_both_runs
    def test_each_run_names_its_machine(self, run):
        machine = json.loads((ROOT / "data" / run / "machine.json").read_text())
        for field in ("cpu", "kernel", "compiler", "caches"):
            self.assertTrue(machine[field], field)

    @in_both_runs
    def test_no_time_is_zero_or_negative(self, run):
        for _, experiment, _, value, _ in tables.TABLES:
            rows = tables._rows(run, experiment)
            self.assertTrue(all(float(row[value]) > 0 for row in rows), experiment)

    def test_results_md_matches_the_raw_data(self):
        self.assertEqual((ROOT / "results.md").read_text(encoding="utf-8"), tables.results())


class Links(unittest.TestCase):
    def test_every_file_the_answers_link_to_exists(self):
        for page in [*REPO.glob("*/hw/questions*.md"), *ROOT.glob("*.md")]:
            for target in re.findall(r"\]\((?!https?:|#)([^)#\s]+)", page.read_text(encoding="utf-8")):
                with self.subTest(page=page.name, target=target):
                    self.assertTrue((page.parent / target).exists())


if __name__ == "__main__":
    unittest.main()
