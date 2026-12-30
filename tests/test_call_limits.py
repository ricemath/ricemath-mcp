"""Size limits of slow functions: call_limits.toml."""

import asyncio
import fnmatch
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from ricemath_core import apify_standby, batch, call_limits, calls, catalog, withdrawn  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]


class FakePool:
    """A pool that counts the calls that reach a worker."""

    def __init__(self):
        self.calls = 0

    async def call(self, name, arguments):
        self.calls += 1
        return {"ok": True}


def hosted(monkeypatch, on=True):
    monkeypatch.setattr(withdrawn, "is_hosted", lambda: on)


def test_hosted_call_over_limit_is_refused_fast_without_worker():
    pool = FakePool()
    run = apify_standby._worker_tool(pool, "call_function")
    start = time.monotonic()
    answer = asyncio.run(run(library="orthopoly", function="gauss_legendre", inputs={"n": 10**9}))
    assert time.monotonic() - start < 1
    assert pool.calls == 0
    assert answer["error"] == "LimitError"
    assert answer["field"] == "n"
    assert answer["limit"] == {"name": "n", "max": 2000, "got": 10**9}
    assert not apify_standby.is_good({"result": {"structuredContent": answer}})


def test_hosted_call_under_limit_reaches_worker():
    pool = FakePool()
    run = apify_standby._worker_tool(pool, "call_function")
    asyncio.run(run(library="orthopoly", function="gauss_legendre", inputs={"n": 5}))
    assert pool.calls == 1


def test_list_length_limit():
    with pytest.raises(ToolError) as caught:
        call_limits.check("qmc", "star_discrepancy_1d", {"points": [0.5] * 3001})
    assert caught.value.limit == {"name": "points", "max": 3000, "got": 3001}


def test_batch_rows_are_checked_in_hosted_mode(monkeypatch):
    hosted(monkeypatch)
    seen = []
    monkeypatch.setattr(calls, "call_function", lambda *a, **_k: seen.append(a[2]) or {"v": 1})
    answer = batch.batch_call("orthopoly", "gauss_legendre", [{"n": 5}, {"n": 10**6}])
    assert seen == [{"n": 5}]
    assert answer["results"][1]["error"] == "LimitError"
    assert (answer["good"], answer["failed"]) == (1, 1)


def test_local_modes_do_not_use_the_file(monkeypatch):
    hosted(monkeypatch, False)
    monkeypatch.setattr(call_limits, "check", lambda *_a: (_ for _ in ()).throw(AssertionError("used")))
    monkeypatch.setattr(calls, "call_function", lambda *_a, **_k: {"v": 1})
    answer = batch.batch_call("orthopoly", "gauss_legendre", [{"n": 10**6}])
    assert answer["good"] == 1
    assert "limits" not in catalog.describe_function("orthopoly", "gauss_legendre")


def test_describe_function_gives_limits_in_hosted_mode(monkeypatch):
    hosted(monkeypatch)
    answer = catalog.describe_function("orthopoly", "gauss_legendre")
    assert answer["limits"][0]["input"] == "n"
    assert answer["limits"][0]["max"] == 2000


def test_every_limit_names_a_library_and_function_of_the_catalog():
    libraries = {i["library"] for i in catalog.index()}
    for row in call_limits.limit_rows():
        assert row["library"] in libraries, f"library not in the catalog: {row['library']}"
        names = [r["function"] for r in catalog._rows(row["library"])]
        assert any(fnmatch.fnmatchcase(n, row["function"]) for n in names), (
            f"function not in the catalog: {row['library']} {row['function']}"
        )
        assert row["of"] in ("value", "length") and row["max"] > 0 and row["reason"]
