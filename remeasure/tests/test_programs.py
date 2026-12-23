"""The measuring programs do the work they claim to do. No test here checks how long they take."""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LOCKS = "threads-locks-usage/hw"


class ProgramTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.out = Path(folder.name)

    def build(self, source, *flags):
        binary = self.out / re.sub(r"\W+", "_", " ".join([source, *flags]))
        if not binary.exists():
            subprocess.run(
                ["gcc", "-O2", "-w", "-pthread", *flags, "-o", binary, REPO / source],
                check=True,
            )
        return binary

    def run_program(self, source, *args, flags=(), env=None, check=True):
        return subprocess.run(
            [self.build(source, *flags), *map(str, args)],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            env={**os.environ, **(env or {})},
            check=check,
        )


class WallClockJumps(ProgramTest):
    def test_no_program_reports_negative_time_when_the_wall_clock_goes_back(self):
        shim = self.build("remeasure/tests/backwards_clock.c", "-shared", "-fPIC")
        payload = self.out / "payload.bin"
        payload.write_bytes(bytes(range(256)) * 64)
        runs = {
            "vm-tlbs/hw/tlb.c": [4, 1000],
            f"{LOCKS}/q2.c": [1],
            f"{LOCKS}/q3.c": [1, 1024],
            f"{LOCKS}/q4.c": [1, 0],
            f"{LOCKS}/q5_6.c": [1, 0],
            "file-integrity/hw/bench-xor.c": [payload],
            "file-integrity/hw/bench-fletcher.c": [payload],
            "file-integrity/hw/check-crc.c": [payload],
            "cpu-mechanisms/hw/measure1_syscall.c": [],
            "cpu-mechanisms/hw/measure2_ctx_switch.c": [],
        }
        for source, args in runs.items():
            with self.subTest(source):
                output = self.run_program(source, *args, env={"LD_PRELOAD": str(shim)}).stdout
                self.assertNotRegex(output, r"(?<!CRC)-\d")


class TouchedMemory(ProgramTest):
    """tests/touched_words.c lists the page and cache line of every word a program wrote."""

    def touched(self, source, *args):
        shim = self.build("remeasure/tests/touched_words.c", "-shared", "-fPIC")
        output = self.run_program(source, *args, env={"LD_PRELOAD": str(shim)}).stdout
        return [tuple(map(int, m)) for m in re.findall(r"touched page (\d+) line (\d+)", output)]

    def test_tlb_uses_one_cache_line_position_in_every_page_by_default(self):
        words = self.touched("vm-tlbs/hw/tlb.c", 64, 10)
        self.assertEqual(len({page for page, _ in words}), 64)
        self.assertEqual(len({line for _, line in words}), 1)

    def test_spread_layout_touches_as_many_pages_but_a_different_line_in_each(self):
        words = self.touched("vm-tlbs/hw/tlb.c", 64, 10, "spread")
        self.assertEqual(len(words), 64)
        self.assertEqual(len({page for page, _ in words}), 64)
        self.assertEqual(len({line for _, line in words}), 64)

    def test_tlb_rejects_a_layout_it_does_not_know(self):
        result = self.run_program("vm-tlbs/hw/tlb.c", 4, 10, "diagonal", check=False)
        self.assertNotEqual(result.returncode, 0)

    def test_chase_visits_one_line_in_each_page_or_packs_the_same_lines_together(self):
        spread = self.touched("vm-tlbs/hw/tlb_chase.c", 64, 10, "spread")
        dense = self.touched("vm-tlbs/hw/tlb_chase.c", 64, 10, "dense")
        self.assertEqual(len(set(spread)), 64)
        self.assertEqual(len(set(dense)), 64)
        self.assertEqual(len({page for page, _ in spread}), 64)
        self.assertEqual(len({page for page, _ in dense}), 1)


class ApproximateCounter(ProgramTest):
    def count(self, *flags):
        output = self.run_program(f"{LOCKS}/q3.c", 4, 1024, flags=flags).stdout
        self.assertIn("Final Exact Value: 4000000 (Expected: 4000000)", output)
        return int(re.search(r"Bytes Between Local Counters: (\d+)", output)[1])

    def test_original_layout_puts_eight_counters_in_one_cache_line(self):
        self.assertEqual(self.count(), 8)

    def test_padded_layout_keeps_every_count_and_separates_the_counters(self):
        self.assertEqual(self.count("-DPADDED"), 128)


class Baselines(ProgramTest):
    def test_bench_read_reads_the_whole_file_without_a_checksum(self):
        payload = self.out / "read.bin"
        payload.write_bytes(b"x" * 10000)
        output = self.run_program("file-integrity/hw/bench-read.c", payload).stdout
        self.assertIn("Size: 10000 bytes", output)
        self.assertNotIn("Checksum", output)

    def test_timer_program_reports_cost_and_step_for_each_timer(self):
        output = self.run_program(f"{LOCKS}/q1-3.c").stdout
        rows = [line.split(", ") for line in output.splitlines()[1:]]
        self.assertEqual([row[0] for row in rows], ["gettimeofday", "clock_gettime", "rdtsc", "read_syscall"])
        self.assertTrue(all(float(row[1]) > 0 for row in rows))


if __name__ == "__main__":
    unittest.main()
