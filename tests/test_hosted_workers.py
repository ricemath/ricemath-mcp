"""Given hosted workers, exercise limits and recovery through a private test hook."""

import asyncio
import importlib
import json
import os
import time
from typing import Any

import pytest

hosted_workers = importlib.import_module("ricemath_core.hosted_workers")
WorkerPool, call_seconds = hosted_workers.WorkerPool, hosted_workers.call_seconds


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
    if name == "grow":
        return bytearray(arguments["bytes"])
    return arguments


def test_timeout_and_crash_recover() -> None:
    """Given two workers, when one times out or dies, then an error returns and later calls work."""

    async def exercise() -> None:
        async with WorkerPool(seconds=1, test_hook=worker_hook) as pool:
            for name, message in (("sleep", "more than 1 seconds; ask for less"), ("crash", "smaller size")):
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


def test_answer_byte_boundary() -> None:
    """Given a JSON answer, when it reaches one MiB, then only the next UTF-8 byte is refused."""
    ToolError = importlib.import_module("ricemath_core.errors").ToolError
    MAX_ANSWER, answer_bytes = hosted_workers.MAX_ANSWER, hosted_workers.answer_bytes

    assert len(answer_bytes("a" * (MAX_ANSWER - 2))) == MAX_ANSWER
    with pytest.raises(ToolError) as error:
        answer_bytes("a" * (MAX_ANSWER - 1))
    assert error.value.field == "answer"
    assert len(answer_bytes("é" * ((MAX_ANSWER - 2) // 2))) == MAX_ANSWER


def test_cancelled_call_replaces_worker() -> None:
    """Given an active calculation, when its caller cancels, then the worker is replaced and capacity recovers."""

    async def exercise() -> None:
        async with WorkerPool(seconds=2, test_hook=worker_hook) as pool:
            task = asyncio.create_task(pool.call("sleep", {}))
            await asyncio.sleep(0.05)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert pool.pending == 0
            assert await pool.call("echo", {"ok": True}) == {"ok": True}

    asyncio.run(exercise())


def test_real_worker_converts_compound_and_temperature_units() -> None:
    """Given a real hosted worker, when compound and temperature units convert, then no call fails."""

    async def exercise() -> None:
        async with WorkerPool() as pool:
            for value, src, dst, expected in (
                (60, "mi/h", "m/s", 26.8224),
                (1, "psi", "kPa", 6.894757293168361),
                (212, "degF", "degC", 100.0),
            ):
                result = await pool.call("convert_units", {"value": value, "from_unit": src, "to_unit": dst})
                answer = json.loads(result.content[0].text)
                assert answer["value"] == pytest.approx(expected, rel=1e-12)
                assert answer["unit"] == dst

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "value, expected",
    [(None, 150), ("abc", 150), ("49", 150), ("50", 50), ("4000", 4000), ("4001", 150)],
)
def test_memory_setting(monkeypatch: pytest.MonkeyPatch, value: str | None, expected: int) -> None:
    """Given the memory setting, when read, then 50 to 4000 MB apply and anything else uses 150."""
    monkeypatch.delenv("RICEMATH_CALL_MEMORY_MB", raising=False)
    if value is not None:
        monkeypatch.setenv("RICEMATH_CALL_MEMORY_MB", value)
    assert hosted_workers.call_memory_mb() == expected


def test_memory_call_gives_limit_and_next_call_works() -> None:
    """Given the pool, when a call asks for 3 GB, then a memory LimitError returns and the next call works."""

    async def exercise() -> None:
        async with WorkerPool(seconds=5, test_hook=worker_hook, memory_mb=150) as pool:
            answer = await pool.call("grow", {"bytes": 3 * 1024**3})
            assert answer["kind"] == "LimitError" or answer["error"] == "LimitError"
            assert answer["field"] == "call"
            assert answer["limit"]["name"] == "memory"
            assert "smaller size" in answer["message"]
            assert await pool.call("echo", {"ok": True}) == {"ok": True}

    asyncio.run(exercise())


def test_huge_request_keeps_server_and_other_worker_alive() -> None:
    """Given a call that asks for 10**9 bytes, then both workers stay alive and 100 normal calls give results."""

    async def exercise() -> None:
        async with WorkerPool(seconds=5, test_hook=worker_hook, memory_mb=150) as pool:
            before = {process.pid for process, _ in pool.workers}
            answer = await pool.call("grow", {"bytes": 10**9 * 4})
            assert answer["limit"]["name"] == "memory"
            assert len(pool.workers) == 2
            assert all(process.is_alive() for process, _ in pool.workers)
            assert before & {process.pid for process, _ in pool.workers} == before & {
                process.pid for process, _ in pool.workers
            }
            for index in range(100):
                assert await pool.call("echo", {"index": index}) == {"index": index}

    asyncio.run(exercise())
