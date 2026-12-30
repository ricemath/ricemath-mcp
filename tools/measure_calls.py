"""Measure callable functions again with growing sizes. It is not part of the gate.

Use: python tools/measure_calls.py [--seconds 5] [--memory-mb 3000] [--library NAME]
Each call runs in its own process with a time limit and an address-space limit. The tool prints the functions
that took more than the limit and that have no entry in python/ricemath_core/call_limits.toml.
"""

from __future__ import annotations

import argparse
import multiprocessing
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
SIZES = (3, 1000, 10**6, 10**9, 10**15)


def _child(library: str, function: str, inputs: dict[str, Any], memory_mb: int) -> None:
    """Call one function inside a process with a memory cap."""
    import resource

    from ricemath_core import calls  # pyright: ignore[reportMissingImports]

    resource.setrlimit(resource.RLIMIT_AS, (memory_mb << 20, memory_mb << 20))
    calls.call_function(library, function, inputs)


def timed(library: str, function: str, inputs: dict[str, Any], seconds: float, memory_mb: int) -> float | None:
    """Return the seconds taken, or None when the call passed the time limit. A fault counts as fast."""
    process = multiprocessing.get_context("spawn").Process(target=_child, args=(library, function, inputs, memory_mb))
    start = time.monotonic()
    process.start()
    process.join(seconds)
    if process.is_alive():
        process.kill()
        process.join()
        return None
    return time.monotonic() - start


def inputs_for(params: list[dict[str, Any]], size: int, length: int) -> dict[str, Any] | None:
    """Build inputs with one size for each int or float input and one list for each list input."""
    out: dict[str, Any] = {}
    for param in params:
        kind = param["type"]
        if kind in ("int", "float"):
            out[param["name"]] = size
        elif kind.startswith("Sequence[float]"):
            out[param["name"]] = [0.5] * length
        elif kind.startswith("Sequence[int]"):
            out[param["name"]] = [1] * length
        else:
            return None
    return out


def main() -> int:
    """Measure and print the slow functions that have no limit entry."""
    from ricemath_core import call_limits, catalog  # pyright: ignore[reportMissingImports]

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=5.0)
    parser.add_argument("--memory-mb", type=int, default=3000)
    parser.add_argument("--library")
    args = parser.parse_args()
    slow = 0
    for item in catalog.index():
        library = item["library"]
        if args.library and library != args.library:
            continue
        for row in catalog._rows(library):
            python = row["python"]
            if not python or not catalog.callable_state(library, row["function"], python)[0]:
                continue
            if call_limits.limits_for(library, row["function"]):
                continue
            for size, length in zip(SIZES, (3, 1000, 10000, 10000, 3000)):
                values = inputs_for(python["params"], size, length)
                if values is None:
                    break
                if timed(library, row["function"], values, args.seconds, args.memory_mb) is None:
                    print(f"{library},{row['function']},more than {args.seconds} s,n={size} list={length}")
                    slow += 1
                    break
    print(f"{slow} functions took more than {args.seconds} s and have no limit entry")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
