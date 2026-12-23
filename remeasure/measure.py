"""Run every measuring program and write each single result to a CSV file.

    python3 measure.py <folder> [experiment ...]

Test Exclusion: the parts that start programs need this machine and give a different time on each run.
The tests cover how the runs are ordered, and what the programs do.
"""

import csv
import os
import random
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from typing import Callable

import machine
import paging
import servers

REPO = Path(__file__).resolve().parents[1]


@dataclass
class Experiment:
    """`run` measures one configuration once and returns the rows it gave."""

    name: str
    configs: list
    rounds: int
    run: Callable


def collect(experiment, shuffle, load):
    """Measure every configuration once per round, in a new order each round.

    Noise that lasts a few seconds then hits all configurations alike, not all repeats of one.
    """
    rows = []
    for round_number in range(1, experiment.rounds + 1):
        order = list(experiment.configs)
        shuffle(order)
        for config in order:
            for result in experiment.run(config):
                rows.append({"round": round_number, "load": load(), **config, **result})
    return rows


def grid(**axes):
    return [dict(zip(axes, values)) for values in product(*axes.values())]


class Programs:
    """Builds each program once, and runs it."""

    def __init__(self, folder):
        self.folder = Path(folder)

    def build(self, source, *flags):
        binary = self.folder / re.sub(r"\W+", "_", " ".join([source, *flags]))
        if not binary.exists():
            command = ["gcc", "-O2", "-w", "-pthread", *flags, "-o", str(binary), str(REPO / source)]
            subprocess.run(command, check=True)
        return str(binary)

    def output(self, source, *args, flags=(), pinned=False):
        command = [self.build(source, *flags), *map(str, args)]
        if pinned:
            command = ["taskset", "-c", "2", *command]
        return subprocess.run(command, check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout


def number_after(label, output):
    return float(re.search(re.escape(label) + r"\s*(-?[\d.]+)", output)[1])


def elapsed_ms(output):
    """The time a threaded program reports, once its count is right."""
    counts = re.search(r"Value: (\d+) \(Expected: (\d+)\)", output)
    if counts and counts[1] != counts[2]:
        raise ValueError(f"lost updates: {output}")
    return [{"ms": number_after("Elapsed Time:", output)}]


def experiments(programs):
    locks = "threads-locks-usage/hw"
    integrity = "file-integrity/hw"
    out = programs.output

    def per_access(source, accesses):
        def run(config):
            count = config.get("pages") or config["lines"]
            output = out(source, count, accesses // count, config["layout"], pinned=True)
            return [{"ns_per_access": float(output.split(",")[1])}]
        return run

    def approximate_counter(config):
        flags = ["-DPADDED"] if config["layout"] == "padded" else []
        return elapsed_ms(out(f"{locks}/q3.c", config["threads"], config["threshold"], flags=flags))

    checksums = {"read only": "bench-read", "XOR": "bench-xor", "Fletcher": "bench-fletcher", "CRC-16": "check-crc"}

    def checksum(config):
        file = programs.folder / f"random-{config['megabytes']}.bin"
        if not file.exists():
            file.write_bytes(random.Random(0).randbytes(config["megabytes"] << 20))
        return [{"ms": number_after("Time:", out(f"{integrity}/{checksums[config['checksum']]}.c", file))}]

    def timers(_):
        for line in out(f"{locks}/q1-3.c").splitlines()[1:]:
            timer, cost, step, unit = line.split(", ")
            yield {"timer": timer, "ns_per_call": cost, "smallest_step": step, "unit": unit}

    kernel = {
        "system call": ("cpu-mechanisms/hw/measure1_syscall.c", "Average time per syscall:"),
        "context switch": ("cpu-mechanisms/hw/measure2_ctx_switch.c", "Average context switch time:"),
    }

    def kernel_cost(config):
        source, label = kernel[config["operation"]]
        return [{"us": number_after(label, out(source))}]

    layouts = ["packed", "padded"]
    by_threads = grid(layout=layouts, threads=[1, 2, 4, 8, 16], threshold=[1024])
    by_threshold = grid(layout=layouts, threads=[8], threshold=[1 << n for n in range(10)])
    threads = [1, 2, 4, 8, 16]

    return [
        Experiment(
            "tlb",
            grid(layout=["same", "spread"],
                 pages=[1, 2, 4, 8, 10, 12, 13, 14, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192]),
            15, per_access("vm-tlbs/hw/tlb.c", 8_000_000),
        ),
        Experiment(
            "tlb_chase",
            grid(layout=["dense", "spread"],
                 lines=[16, 32, 64, 80, 96, 112, 128, 256, 512, 1024, 1536, 2048, 3072, 4096, 8192]),
            15, per_access("vm-tlbs/hw/tlb_chase.c", 4_000_000),
        ),
        Experiment("approximate_counter", by_threads + by_threshold, 15, approximate_counter),
        Experiment("mutex_counter", grid(threads=[1, 2, 4, 8, 16, 32, 64, 100]), 9,
                   lambda config: elapsed_ms(out(f"{locks}/q2.c", config["threads"]))),
        Experiment("list", grid(lock=["one lock", "hand over hand"], threads=threads), 7,
                   lambda config: elapsed_ms(out(f"{locks}/q4.c", config["threads"], int(config["lock"] != "one lock")))),
        Experiment("hash_table", grid(lock=["one lock", "lock per bucket"], threads=threads), 15,
                   lambda config: elapsed_ms(out(f"{locks}/q5_6.c", config["threads"], int(config["lock"] != "one lock")))),
        Experiment("checksum", grid(checksum=list(checksums), megabytes=[10, 100]), 15, checksum),
        Experiment("timers", [{}], 15, timers),
        Experiment("kernel", grid(operation=list(kernel)), 9, kernel_cost),
        Experiment("servers", grid(server=["blocking", "asynchronous"], request=["1 MiB alone", "small file alone", "small file during a big one"]),
                   5, lambda config: servers.measure(programs, config)),
        Experiment("locality", paging.CONFIGS, 1, paging.measure),
    ]


def write(path, rows):
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    folder = Path(sys.argv[1])
    wanted = sys.argv[2:]
    folder.mkdir(parents=True, exist_ok=True)
    now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    with tempfile.TemporaryDirectory() as build:
        chosen = [e for e in experiments(Programs(build)) if not wanted or e.name in wanted]
        for experiment in chosen:
            started = now()
            rows = collect(experiment, random.shuffle, lambda: round(os.getloadavg()[0], 2))
            write(folder / f"{experiment.name}.csv", rows)
            print(f"{experiment.name}: {len(rows)} results, {started} to {now()}", flush=True)
    machine.write(folder / "machine.json", now())


if __name__ == "__main__":
    main()
