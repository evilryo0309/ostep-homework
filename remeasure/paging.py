"""Ask the book's simulator how each policy does on 80/20 traces, with more seeds and longer traces.

Test Exclusion: the simulator does the work. The recorded results are tested in test_recorded_data.py.
"""

import random
import subprocess
import sys
import tempfile
from itertools import product
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "vm-beyondphys-policy"
POLICIES = {"LRU": [], "RAND": [], "FIFO": [], "CLOCK, 1 bit": ["-b", "1"], "CLOCK, 2 bits": ["-b", "2"], "CLOCK, 3 bits": ["-b", "3"]}
CONFIGS = [
    {"references": references, "seed": seed, "cache": cache, "policy": policy}
    for references, seed, cache, policy in product([200, 5000], range(10), [10, 20, 40], POLICIES)
]


def trace(references, seed):
    """The rule of generate_locality.py: 80% of the references go to pages 0 to 19, the rest to 20 to 99."""
    rng = random.Random(seed)
    return [rng.randint(0, 19) if rng.random() < 0.8 else rng.randint(20, 99) for _ in range(references)]


def measure(config):
    policy = config["policy"].split(",")[0]
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as file:
        file.write("\n".join(map(str, trace(config["references"], config["seed"]))))
        file.flush()
        output = subprocess.run(
            [sys.executable, "paging-policy.py", "-f", file.name, "-C", str(config["cache"]), "-p", policy,
             "-s", str(config["seed"]), *POLICIES[config["policy"]], "-c", "-N"],
            cwd=FOLDER, check=True, capture_output=True, text=True,
        ).stdout
    return [{"hit_rate": float(output.split("hitrate")[1])}]
