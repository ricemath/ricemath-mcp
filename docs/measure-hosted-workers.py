"""Measure loaded RSS and warm small-call overhead on Linux. Run with PYTHONPATH=python."""

from __future__ import annotations

import asyncio
import importlib
import importlib.util
import json
import os
import platform
import statistics
import subprocess
import time

apify_standby, catalog, server = (
    importlib.import_module(f"ricemath_core.{name}") for name in ("apify_standby", "catalog", "server")
)
WorkerPool = importlib.import_module("ricemath_core.hosted_workers").WorkerPool


def rss(pid: int) -> int:
    """Return current resident memory in KiB without reading request or log files."""
    return int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(pid)], text=True).strip())


async def measure() -> None:
    """Load installed libraries in the parent and both workers and compare warm calls."""
    packages = []
    for row in catalog.index():
        if importlib.util.find_spec(row["package"]) is not None:
            importlib.import_module(row["package"])
            packages.append(row["package"])
    arguments = {"value": 1, "from_unit": "m", "to_unit": "m"}
    tool = server.mcp._tool_manager.get_tool("convert_units")
    async with WorkerPool() as pool:
        for _ in range(4):
            answer = await pool.call("convert_units", arguments)
            assert not answer.is_error
        direct, worker = [], []
        for _ in range(100):
            start = time.perf_counter_ns()
            tool.fn_metadata.convert_result(tool.fn(**arguments))
            direct.append((time.perf_counter_ns() - start) / 1000)
            start = time.perf_counter_ns()
            await pool.call("convert_units", arguments)
            worker.append((time.perf_counter_ns() - start) / 1000)
        parent = rss(os.getpid())
        children = [rss(process.pid) for process, _ in pool.workers]
        print(
            json.dumps(
                {
                    "python": platform.python_version(),
                    "platform": platform.system(),
                    "installed_packages": sorted(set(packages)),
                    "parent_rss_kib": parent,
                    "worker_rss_kib": children,
                    "total_rss_kib": parent + sum(children),
                    "samples": len(worker),
                    "direct_median_us": statistics.median(direct),
                    "worker_median_us": statistics.median(worker),
                    "added_median_us": statistics.median(worker) - statistics.median(direct),
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    apify_standby.prepare()
    asyncio.run(measure())
