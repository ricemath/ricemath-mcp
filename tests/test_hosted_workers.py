"""Given hosted workers, exercise limits and recovery through a private test hook."""

import asyncio
import os
import time
from typing import Any

import pytest

from ricemath_core.hosted_workers import WorkerPool, call_seconds


def worker_hook(name: str, arguments: dict[str, Any]) -> Any:
    """Supply process faults without adding functions to the catalog."""
    if name == "sleep":
        time.sleep(arguments.get("seconds", 10))
    if name == "crash":
        os._exit(7)
    if name == "large":
        return "é" * arguments["size"]
    if name == "pid":
        return os.getpid()
    return arguments


def test_timeout_and_crash_recover() -> None:
    """Given two workers, when one times out or dies, then an error returns and later calls work."""
    async def exercise() -> None:
        async with WorkerPool(seconds=1, test_hook=worker_hook) as pool:
            for name, message in (("sleep", "more than 1 seconds; ask for less"), ("crash", "worker")):
                answer = await pool.call(name, {})
                assert message in answer["message"]
                assert answer["field"] == "call"
                assert await pool.call("echo", {"ok": True}) == {"ok": True}
            first = await pool.call("pid", {})
            await pool.call("pid", {})
            assert await pool.call("pid", {}) == first
    asyncio.run(exercise())


def test_request_and_answer_limits() -> None:
    """Given size limits, when exceeded, then named errors return before execution and later calls work."""
    async def exercise() -> None:
        async with WorkerPool(seconds=2, test_hook=worker_hook) as pool:
            answer = await pool.call("crash", {"nested": [[0] * 100001]})
            assert answer["limit"] == {"name": "numbers", "max": 100000, "got": 100001}
            assert answer["field"] == "arguments"
            assert await pool.call("echo", {"values": [False] * 100001}) == {"values": [False] * 100001}
            assert await pool.call("echo", {"values": [0] * 100000}) == {"values": [0] * 100000}
            answer = await pool.call("large", {"size": 1048576})
            assert answer["limit"]["max"] == 1048576
            assert answer["field"] == "answer"
            assert "1048576" in answer["message"]
            assert await pool.call("echo", {"ok": True}) == {"ok": True}
    asyncio.run(exercise())


def test_queue_and_other_worker() -> None:
    """Given two busy workers and eight waiting calls, when another arrives, then it is refused."""
    async def exercise() -> None:
        async with WorkerPool(seconds=2, test_hook=worker_hook) as pool:
            slow = asyncio.create_task(pool.call("sleep", {"seconds": 0.4}))
            await asyncio.sleep(0.03)
            assert await pool.call("echo", {"ok": True}) == {"ok": True}
            await slow
            tasks = [asyncio.create_task(pool.call("sleep", {"seconds": 0.1})) for _ in range(10)]
            await asyncio.sleep(0.03)
            answer = await pool.call("echo", {})
            assert answer["message"] == "busy, try again"
            assert answer["limit"]["max"] == 8
            await asyncio.gather(*tasks)
            assert await pool.call("echo", {}) == {}
    asyncio.run(exercise())


@pytest.mark.parametrize("value, expected", [(None, 20), ("1", 1), ("120", 120), ("0", 20), ("121", 20), ("bad", 20)])
def test_seconds_setting(monkeypatch: pytest.MonkeyPatch, value: str | None, expected: int) -> None:
    """Given the seconds setting, when read, then valid bounds apply and invalid values use 20."""
    monkeypatch.delenv("RICEMATH_CALL_SECONDS", raising=False)
    if value is not None:
        monkeypatch.setenv("RICEMATH_CALL_SECONDS", value)
    assert call_seconds() == expected
