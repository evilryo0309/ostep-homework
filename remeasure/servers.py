"""Time requests to the two file servers in threads-events/hw.

Test Exclusion: it needs sockets and real transfer times. Each request checks the number of bytes it got.
"""

import socket
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

SOURCES = {"blocking": "threads-events/hw/q3.c", "asynchronous": "threads-events/hw/q4.c"}
SIZES = {"small": 10, "big": 1 << 20, "huge": 1 << 30}


def _free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@contextmanager
def _server(programs, name):
    port = _free_port()
    binary = programs.build(SOURCES[name], f"-DPORT={port}")
    with tempfile.TemporaryDirectory() as folder:
        for file, size in SIZES.items():
            with open(Path(folder, file), "wb") as handle:
                handle.truncate(size)
        process = subprocess.Popen([binary], cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            _wait(port)
            yield port
        finally:
            process.kill()
            process.wait()


def _wait(port):
    for _ in range(200):
        try:
            socket.create_connection(("127.0.0.1", port)).close()
            return
        except ConnectionRefusedError:
            time.sleep(0.01)
    raise RuntimeError("the server did not start")


def _fetch(port, file, started=None):
    """Return the milliseconds from the request to the last byte."""
    with socket.create_connection(("127.0.0.1", port)) as connection:
        start = time.monotonic()
        connection.sendall(file.encode())
        received = 0
        while received < SIZES[file]:
            data = connection.recv(1 << 16)
            if not data:
                raise RuntimeError(f"{file}: got {received} bytes")
            received += len(data)
            if started:
                started.set()
        return (time.monotonic() - start) * 1000


def _fetch_until_closed(port, started):
    try:
        _fetch(port, "huge", started)
    except (OSError, RuntimeError):
        pass


def measure(programs, config):
    with _server(programs, config["server"]) as port:
        if config["request"] == "1 MiB alone":
            return [{"ms": _fetch(port, "big")}]
        if config["request"] == "small file alone":
            return [{"ms": _fetch(port, "small")}]
        started = threading.Event()
        threading.Thread(target=_fetch_until_closed, args=(port, started), daemon=True).start()
        started.wait()
        return [{"ms": _fetch(port, "small")}]
