"""Turn the raw data of both runs into the tables in results.md."""

from functools import lru_cache
from pathlib import Path

import analysis

HERE = Path(__file__).resolve().parent
PAGING = HERE.parent / "vm-beyondphys-policy/hw"
RUNS = ("run-1", "run-2")
LS_SIZES = (1, 2, 3, 4, 8, 16, 32, 64, 128)
LS_TRACES = {"short": "vpn_trace.txt", "full": "vpn_trace_full.txt.gz"}

# title, experiment, row keys, value, unit, filter
TABLES = [
    ("TLB program: ns per access", "tlb", ["pages", "layout"], "ns_per_access", {}),
    ("Pointer chase: ns per load", "tlb_chase", ["lines", "layout"], "ns_per_access", {}),
    ("Approximate counter, threshold 1024: ms", "approximate_counter", ["threads", "layout"], "ms", {"threshold": "1024"}),
    ("Approximate counter, 8 threads: ms", "approximate_counter", ["threshold", "layout"], "ms", {"threads": "8"}),
    ("Mutex counter: ms", "mutex_counter", ["threads"], "ms", {}),
    ("Linked list: ms", "list", ["threads", "lock"], "ms", {}),
    ("Hash table: ms", "hash_table", ["threads", "lock"], "ms", {}),
    ("Checksums: ms", "checksum", ["megabytes", "checksum"], "ms", {}),
    ("Timers: ns per call", "timers", ["timer"], "ns_per_call", {}),
    ("System call and context switch: us", "kernel", ["operation"], "us", {}),
    ("File servers: ms", "servers", ["request", "server"], "ms", {}),
    ("80/20 workload: hit rate in %", "locality", ["references", "cache", "policy"], "hit_rate", {}),
]


@lru_cache(maxsize=None)
def _rows(run, experiment):
    return analysis.load(HERE / "data" / run, experiment)


def summary(run, experiment, keys, value, **only):
    rows = [row for row in _rows(run, experiment) if all(row[key] == wanted for key, wanted in only.items())]
    return analysis.summarise(rows, keys, value)


@lru_cache(maxsize=None)
def ls_trace(name):
    return analysis.read_trace(PAGING / LS_TRACES[name])


def ls_hit_rates(name):
    return {size: analysis.lru_hit_rate(ls_trace(name), size) for size in LS_SIZES}


def _cell(cell):
    digits = 1 if cell.median >= 100 else 2
    return f"{cell.median:.{digits}f} ({cell.low:.{digits}f} to {cell.high:.{digits}f})"


def _order(key):
    return [(0, int(part), "") if part.isdigit() else (1, 0, part) for part in key]


def _markdown(headers, rows):
    lines = [headers, ["---"] * len(headers), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def _measured(title, experiment, keys, value, only):
    runs = [summary(run, experiment, keys, value, **only) for run in RUNS]
    count = next(iter(runs[0].values())).count
    rows = [[*key, *(_cell(run[key]) for run in runs)] for key in sorted(runs[0], key=_order)]
    return f"## {title}\n\n{count} repeats in each run.\n\n" + _markdown([*keys, "run 1", "run 2"], rows)


def _ls_table():
    short, full = ls_hit_rates("short"), ls_hit_rates("full")
    rows = [[str(size), f"{short[size]:.2f}", f"{full[size]:.2f}"] for size in LS_SIZES]
    return "## ls trace: LRU hit rate in %\n\n" + _markdown(["pages", "first 5,000 references", "whole trace"], rows)


def results():
    intro = (
        "# Results\n\n"
        "`make graphs` writes this file from the raw data in `data/`. "
        "Each cell is the median, with the middle half of the repeats in brackets."
    )
    return "\n\n".join([intro, *(_measured(*table) for table in TABLES), _ls_table()]) + "\n"
