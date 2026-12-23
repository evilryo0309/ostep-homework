"""Describe the machine a run used.

Test Exclusion: every value comes straight from the operating system.
"""

import json
import os
import platform
import re
import subprocess
from pathlib import Path


def _read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return "not available"


def _cache(index):
    folder = f"/sys/devices/system/cpu/cpu0/cache/index{index}"
    return {name: _read(f"{folder}/{name}") for name in ("level", "type", "size", "ways_of_associativity")}


def describe(finished):
    return {
        "finished": finished,
        "cpu": re.search(r"model name\s*: (.*)", _read("/proc/cpuinfo"))[1],
        "logical_cpus_visible_to_linux": os.cpu_count(),
        "virtual_machine": "hypervisor" in _read("/proc/cpuinfo"),
        "caches": [_cache(index) for index in range(4)],
        "kernel": platform.release(),
        "clocksource": _read("/sys/devices/system/clocksource/clocksource0/current_clocksource"),
        "transparent_hugepages": _read("/sys/kernel/mm/transparent_hugepage/enabled"),
        "compiler": subprocess.run(["gcc", "--version"], capture_output=True, text=True).stdout.splitlines()[0],
        "flags": "-O2 -pthread",
        "python": platform.python_version(),
    }


def write(path, finished):
    path.write_text(json.dumps(describe(finished), indent=2) + "\n")
