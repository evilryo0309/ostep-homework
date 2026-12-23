"""Read the raw data and reduce it to the numbers the graphs and answers use."""

import csv
import gzip
import statistics
from collections import OrderedDict, defaultdict
from pathlib import Path
from typing import NamedTuple


class Summary(NamedTuple):
    """The median of the repeats, and the bounds of the middle half of them."""

    median: float
    low: float
    high: float
    count: int


def load(folder, experiment):
    with open(Path(folder) / f"{experiment}.csv", newline="") as file:
        return list(csv.DictReader(file))


def summarise(rows, keys, value):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in keys)].append(float(row[value]))
    return {key: _summary(values) for key, values in groups.items()}


def _summary(values):
    if len(values) == 1:
        return Summary(values[0], values[0], values[0], 1)
    low, median, high = statistics.quantiles(values, n=4, method="inclusive")
    return Summary(median, low, high, len(values))


def read_trace(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as file:
        return [int(line) for line in file]


def lru_hit_rate(trace, size):
    """The percentage of references that find their page in an LRU cache of `size` pages."""
    cache = OrderedDict()
    hits = 0
    for page in trace:
        if page in cache:
            hits += 1
            cache.move_to_end(page)
        else:
            if len(cache) == size:
                cache.popitem(last=False)
            cache[page] = True
    return 100 * hits / len(trace)
