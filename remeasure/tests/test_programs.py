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


if __name__ == "__main__":
    unittest.main()
