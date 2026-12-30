"""Bound hosted calculations with two persistent spawned processes."""

from __future__ import annotations

import asyncio
import importlib
import importlib.util
import json
import multiprocessing
import os
from collections.abc import Callable
from multiprocessing.connection import Connection
from typing import Any, Self

from .errors import ToolError

MAX_NUMBERS = 100000
MAX_ANSWER = 1048576
WORKERS = 2
MAX_WAITING = 8
TestHook = Callable[[str, dict[str, Any]], Any]


def call_seconds() -> int:
    """Read the hosted time limit; invalid settings use the default of 20 seconds."""
    try:
        seconds = int(os.environ.get("RICEMATH_CALL_SECONDS", "20"))
    except ValueError:
        return 20
    return seconds if 1 <= seconds <= 120 else 20


def call_memory_mb() -> int:
    """Read the memory room per call in MB; invalid or out-of-range settings use 150."""
    try:
        megabytes = int(os.environ.get("RICEMATH_CALL_MEMORY_MB", "150"))
    except ValueError:
        return 150
    return megabytes if 50 <= megabytes <= 4000 else 150


def memory_limit_error(megabytes: int) -> dict[str, Any]:
    """Return the structured memory answer for a call that needs too much memory."""
    return ToolError(
        "LimitError",
        f"the calculation needs more than {megabytes} MB of memory; ask for a smaller size",
        field="call",
        limit={"name": "memory", "max": megabytes, "got": megabytes},
    ).to_dict()


def _address_space_bytes() -> int | None:
    """Return the present virtual address space of this process, or None when unknown."""
    try:
        with open("/proc/self/statm", encoding="ascii") as handle:
            pages = int(handle.read().split()[0])
        return pages * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError, IndexError, AttributeError):
        return None


def set_memory_limit(megabytes: int) -> None:
    """Cap this worker's address space at its present use plus the given MB; skip without the resource module."""
    try:
        import resource
    except ImportError:
        return
    present = _address_space_bytes()
    if present is None:
        return
    limit = present + megabytes * 1024 * 1024
    _soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    try:
        resource.setrlimit(resource.RLIMIT_AS, (limit, hard))
    except (ValueError, OSError):
        return


def limit_error(field: str, maximum: int, got: int, message: str) -> dict[str, Any]:
    """Return a structured answer that names the broken limit."""
    return ToolError(
        "LimitError",
        message,
        field=field,
        limit={"name": "numbers" if field == "arguments" else field, "max": maximum, "got": got},
    ).to_dict()


def count_numbers(value: Any) -> int:
    """Count nested request numbers without treating booleans as numbers."""
    if isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        return 1
    if isinstance(value, dict):
        return sum(count_numbers(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return sum(count_numbers(item) for item in value)
    return 0


def answer_bytes(result: Any) -> bytes:
    """Encode an answer while refusing more than one MiB of UTF-8 JSON."""
    data = bytearray()
    for chunk in json.JSONEncoder(separators=(",", ":"), ensure_ascii=False).iterencode(result):
        data.extend(chunk.encode("utf-8"))
        if len(data) > MAX_ANSWER:
            raise ToolError(
                "LimitError",
                f"answer exceeds {MAX_ANSWER} bytes (1 MiB)",
                field="answer",
                limit={"name": "answer", "max": MAX_ANSWER, "got": len(data)},
            )
    return bytes(data)


def _worker(connection: Connection, test_hook: TestHook | None, memory_mb: int) -> None:
    """Load the hosted tools once, cap memory, and serve calls until the parent closes the pipe."""
    try:
        if test_hook is None:
            from . import apify_standby, catalog, server

            apify_standby.prepare()
            for row in catalog.index():
                if importlib.util.find_spec(row["package"]) is not None:
                    importlib.import_module(row["package"])
        set_memory_limit(memory_mb)
        connection.send_bytes(b"ready")
        while True:
            name, arguments = connection.recv()
            try:
                if test_hook is not None:
                    result = test_hook(name, arguments)
                else:
                    from . import server

                    tool = server.mcp._tool_manager.get_tool(name)
                    result = tool.fn(**arguments)
                    result = tool.fn_metadata.convert_result(result).model_dump(
                        mode="json",
                        by_alias=True,
                        exclude_none=True,
                    )
                data = answer_bytes(result)
            except ToolError as exc:
                data = answer_bytes(exc.to_dict())
            except MemoryError:
                data = answer_bytes(memory_limit_error(memory_mb))
            except Exception:  # noqa: BLE001 - library faults must not expose exception text.
                data = answer_bytes(ToolError("WorkerError", "the calculation failed", field="call").to_dict())
            connection.send_bytes(data)
    except (EOFError, BrokenPipeError, OSError):
        pass
    finally:
        connection.close()


class WorkerPool:
    """Keep two workers alive and admit at most eight waiting calculations."""

    def __init__(
        self,
        seconds: int | None = None,
        test_hook: TestHook | None = None,
        memory_mb: int | None = None,
    ) -> None:
        """Set time and memory limits and an optional private callable used only by tests."""
        self.seconds = call_seconds() if seconds is None else seconds
        self.memory_mb = call_memory_mb() if memory_mb is None else memory_mb
        self.test_hook = test_hook
        self.context = multiprocessing.get_context("spawn")
        self.available: asyncio.Queue[Any] = asyncio.Queue()
        self.workers: list[Any] = []
        self.pending = 0
        self.closed = False

    async def _start(self) -> Any:
        """Start one process and wait for its imports before admitting work."""
        parent, child = self.context.Pipe()
        process = self.context.Process(
            target=_worker,
            args=(child, self.test_hook, self.memory_mb),
            daemon=True,
        )
        process.start()
        child.close()
        slot = (process, parent)
        self.workers.append(slot)
        try:
            ready = await asyncio.wait_for(asyncio.to_thread(parent.recv_bytes), timeout=30)
            if ready != b"ready":
                raise RuntimeError("worker did not become ready")
        except BaseException:
            await self._stop(slot)
            raise
        return slot

    async def _stop(self, slot: Any) -> None:
        """Kill and reap a process and close its pipe."""
        process, connection = slot
        if process.is_alive():
            process.kill()
        await asyncio.to_thread(process.join)
        connection.close()
        process.close()
        self.workers.remove(slot)

    async def __aenter__(self) -> Self:
        """Start both workers before serving requests."""
        try:
            for _ in range(WORKERS):
                self.available.put_nowait(await self._start())
        except BaseException:
            await self.__aexit__(None, None, None)
            raise
        return self

    async def __aexit__(self, *args: object) -> None:
        """Stop all workers when the hosted server shuts down."""
        self.closed = True
        for slot in self.workers.copy():
            await self._stop(slot)

    async def call(self, name: str, arguments: dict[str, Any]) -> Any:
        """Run a calculation or return a structured limit or process error."""
        total = count_numbers(arguments)
        if total > MAX_NUMBERS:
            return limit_error("arguments", MAX_NUMBERS, total, f"request exceeds {MAX_NUMBERS} numbers")
        if self.closed:
            return ToolError("WorkerError", "the calculation workers are closed", field="call").to_dict()
        if self.pending >= WORKERS + MAX_WAITING:
            return limit_error("waiting", MAX_WAITING, MAX_WAITING + 1, "busy, try again")
        self.pending += 1
        slot = None
        replace = False
        try:
            slot = await self.available.get()
            _process, connection = slot
            try:
                async with asyncio.timeout(self.seconds):
                    await asyncio.to_thread(connection.send, (name, arguments))
                    data = await asyncio.to_thread(connection.recv_bytes, MAX_ANSWER)
                return self._decode(data)
            except TimeoutError:
                replace = True
                return limit_error(
                    "call",
                    self.seconds,
                    self.seconds,
                    f"the calculation took more than {self.seconds} seconds; ask for less",
                )
            except (EOFError, OSError, ValueError):
                # A worker that dies during a call is most often one that hit its memory cap.
                replace = True
                return memory_limit_error(self.memory_mb)
            except asyncio.CancelledError:
                replace = True
                raise
        finally:
            try:
                if slot is not None:
                    await self._release(slot, replace)
            finally:
                self.pending -= 1

    def _decode(self, data: bytes) -> Any:
        """Restore an MCP result or return the private test hook's answer."""
        result = json.loads(data)
        if self.test_hook is None and "content" in result:
            types = importlib.import_module("mcp.types")
            return types.CallToolResult.model_validate(result)
        return result

    async def _release(self, slot: Any, replace: bool) -> None:
        """Replace a failed worker and return available capacity while the pool is open."""
        if replace:
            await self._stop(slot)
            if not self.closed:
                slot = await self._start()
        if not self.closed:
            self.available.put_nowait(slot)
