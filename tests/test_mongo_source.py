"""Tests of the read-only MongoDB tools. A stand-in driver is used; no server and no network."""

import asyncio
import datetime
import decimal
import os
import sys
from pathlib import Path
from typing import ClassVar

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core import mongo_source as ms  # pyright: ignore[reportMissingImports]
from ricemath_core import server  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]

SECRET = "mongodb://user:p4ssw0rd@db.example.invalid:27017/lab"
TOOLS = {"list_collections", "describe_collection", "find_documents", "aggregate_documents", "collection_uncertainty"}


class FakeObjectId:
    """Looks like an ObjectId to the converter: no known type."""

    def __str__(self) -> str:
        return "64b0c0ffee0000000000abcd"


class FakeDecimal128:
    """Looks like a Decimal128: it has to_decimal."""

    def to_decimal(self) -> decimal.Decimal:
        return decimal.Decimal("1.25")


class Stand:
    """A stand-in for the driver class. It records each call."""

    calls: ClassVar[list[tuple]] = []
    docs: ClassVar[list[dict]] = []
    error: Exception | None = None

    def __init__(self, uri: str) -> None:
        self.uri = uri

    def list_collection_names(self, max_time_ms):
        Stand.calls.append(("list", max_time_ms))
        if Stand.error:
            raise Stand.error
        return ["readings", "other"]

    def find(self, collection, flt, projection, sort, limit, max_time_ms):
        Stand.calls.append(("find", flt, limit, max_time_ms))
        if Stand.error:
            raise Stand.error
        return Stand.docs[:limit]

    def aggregate(self, collection, pipeline, max_time_ms, allow_disk_use):
        Stand.calls.append(("aggregate", pipeline, max_time_ms, allow_disk_use))
        if Stand.error:
            raise Stand.error
        return Stand.docs

    def close(self):
        pass


@pytest.fixture
def mongo(monkeypatch):
    """Turn on source `lab` with the stand-in driver."""
    Stand.calls, Stand.docs, Stand.error = [], [], None
    monkeypatch.setattr(ms, "DRIVER", Stand)
    monkeypatch.setenv("RICEMATH_MONGODB_LAB", SECRET)
    ms.configure(["lab"])
    yield Stand
    ms.configure([])


def err(fn, *args, **kwargs) -> ToolError:
    """Run fn and return the ToolError it raises."""
    with pytest.raises(ToolError) as info:
        fn(*args, **kwargs)
    return info.value


def test_tools_only_with_option():
    assert not TOOLS & {t.name for t in asyncio.run(server.mcp.list_tools())}
    app = server.MCPServer("x")
    server.register_mongodb(app, ["lab"])
    try:
        tools = asyncio.run(app.list_tools())
    finally:
        ms.configure([])
    assert {t.name for t in tools} == TOOLS
    assert all(t.annotations.read_only_hint for t in tools)


def test_parse_specs():
    assert ms.parse_specs(["a", "b-1", "a"]) == ["a", "b-1"]
    for bad in ("", "a b", "a=b"):
        with pytest.raises(ValueError):
            ms.parse_specs([bad])
    with pytest.raises(ValueError):
        ms.parse_specs([f"s{i}" for i in range(9)])


@pytest.mark.parametrize("word", sorted(ms.REFUSED))
def test_refused_word_at_any_depth_in_pipeline(mongo, word):
    shapes = [
        [{word: "x"}],
        [{"$match": {word: 1}}],
        [{"$match": {"$and": [{"a": {"$not": {word: 1}}}]}}],
        [{"$project": {"a": {"$sum": [{"$avg": [{word: 1}]}]}}}],
        [{"$group": {"_id": None, "t": {"$sum": {"x": [{"y": {word: 1}}]}}}}],
    ]
    for pipeline in shapes:
        e = err(ms.aggregate_documents, "lab", "readings", pipeline)
        assert e.error == "InputError"
    assert mongo.calls == []


@pytest.mark.parametrize("word", sorted(ms.REFUSED))
def test_refused_word_at_any_depth_in_filter(mongo, word):
    for flt in ({word: 1}, {"a": {word: 1}}, {"$or": [{"b": 1}, {"$and": [{"c": {"$not": {word: 1}}}]}]}):
        assert err(ms.find_documents, "lab", "readings", flt).error == "InputError"
    assert mongo.calls == []


def test_other_operators_and_stages_refused(mongo):
    assert err(ms.find_documents, "lab", "readings", {"a": {"$regex": "x"}}).error == "InputError"
    assert err(ms.find_documents, "lab", "readings", {"a": {"$text": 1}}).error == "InputError"
    assert err(ms.aggregate_documents, "lab", "readings", [{"$bucket": {}}]).error == "InputError"
    assert err(ms.aggregate_documents, "lab", "readings", [{"$project": {"a": {"$toInt": "$b"}}}]).error == "InputError"
    assert err(ms.aggregate_documents, "lab", "readings", [{"$project": {"a": "$$ROOT"}}]).error == "InputError"
    assert err(ms.aggregate_documents, "lab", "readings", []).error == "InputError"
    assert mongo.calls == []


def test_allowed_filter_and_pipeline(mongo):
    flt = {"$or": [{"a": {"$gte": 1, "$lt": 5}}, {"b": {"$in": [1, 2]}}], "c": {"$not": {"$exists": False}}, "d": "x"}
    ms.find_documents("lab", "readings", flt)
    pipe = [
        {"$match": {"a": {"$ne": 2}}},
        {"$unwind": "$items"},
        {"$group": {"_id": "$k", "m": {"$avg": "$v"}, "s": {"$stdDevSamp": "$v"}, "n": {"$sum": 1}}},
        {"$project": {"m": 1, "x": {"$max": ["$m", "$s"]}}},
        {"$sort": {"m": -1}},
        {"$skip": 1},
        {"$limit": 5},
        {"$count": "n"},
    ]
    ms.aggregate_documents("lab", "readings", pipe)


def test_limits_always_set(mongo):
    mongo.docs = [{"a": i} for i in range(5)]
    ms.list_collections("lab")
    ms.describe_collection("lab", "readings")
    ms.find_documents("lab", "readings", {"a": 1}, limit=3)
    ms.aggregate_documents("lab", "readings", [{"$match": {"a": 1}}], limit=2)
    ms.collection_uncertainty("lab", "readings", "a")
    kinds = {c[0] for c in mongo.calls}
    assert kinds == {"list", "find", "aggregate"}
    for call in mongo.calls:
        if call[0] == "list":
            assert call[1] == 5000
        elif call[0] == "find":
            assert call[3] == 5000 and 1 <= call[2] <= 1001
        else:
            assert call[2] == 5000 and call[3] is False
            assert call[1][-1] == {"$limit": 3}


@pytest.mark.parametrize("limit", [0, -1, 1001, True, "5", None])
def test_limit_edges(mongo, limit):
    assert err(ms.find_documents, "lab", "readings", None, None, None, limit).error == "LimitError"
    assert err(ms.aggregate_documents, "lab", "readings", [{"$limit": 1}], limit).error == "LimitError"
    assert mongo.calls == []


def test_limit_truncated(mongo):
    mongo.docs = [{"a": i} for i in range(10)]
    assert ms.find_documents("lab", "readings", limit=1000)["truncated"] is False
    out = ms.find_documents("lab", "readings", limit=4)
    assert len(out["documents"]) == 4 and out["truncated"] is True


def test_values_become_text(mongo):
    when = datetime.datetime(2024, 1, 2, 3, 4, 5)
    mongo.docs = [{"_id": FakeObjectId(), "t": when, "d": FakeDecimal128(), "x": decimal.Decimal("2.5"), "b": b"ab"}]
    doc = ms.find_documents("lab", "readings")["documents"][0]
    assert doc == {
        "_id": "64b0c0ffee0000000000abcd",
        "t": "2024-01-02T03:04:05",
        "d": "1.25",
        "x": "2.5",
        "b": {"binary_length": 2},
    }


def test_describe(mongo):
    mongo.docs = [{"a": 1, "b": "x"}, {"a": 2.5}, {"a": None}]
    out = ms.describe_collection("lab", "readings")
    fields = {f["name"]: f for f in out["fields"]}
    assert out["documents_sampled"] == 3
    assert fields["a"]["count"] == 3 and fields["a"]["types"] == {"int": 1, "double": 1, "null": 1}
    assert fields["b"]["types"] == {"string": 1}


def test_unknown_collection_and_source(mongo):
    assert err(ms.find_documents, "lab", "nope").field == "collection"
    assert err(ms.list_collections, "/etc/x").field == "source"
    assert err(ms.list_collections, "other").field == "source"


def test_no_connection_text(mongo, monkeypatch):
    monkeypatch.delenv("RICEMATH_MONGODB_LAB")
    e = err(ms.list_collections, "lab")
    assert e.error == "InputError" and "RICEMATH_MONGODB_LAB" in e.message


@pytest.mark.parametrize(
    "text",
    [
        SECRET,
        f"cannot reach {SECRET} now",
        "bad mongodb+srv://u:pw@cluster.example.invalid/db?x=1 end",
        "secret-only-text",
    ],
)
def test_error_text_hides_connection_text(mongo, monkeypatch, text):
    monkeypatch.setenv("RICEMATH_MONGODB_LAB", "secret-only-text" if text == "secret-only-text" else SECRET)
    mongo.error = RuntimeError(text)
    for fn, args in (
        (ms.list_collections, ("lab",)),
        (ms.find_documents, ("lab", "readings")),
        (ms.aggregate_documents, ("lab", "readings", [{"$limit": 1}])),
    ):
        e = err(fn, *args)
        out = str(e.to_dict())
        assert "p4ssw0rd" not in out and "pw@" not in out and "secret-only-text" not in out and "mongodb://" not in out


def test_time_limit_error(mongo):
    class ExecutionTimeout(Exception):
        pass

    mongo.error = ExecutionTimeout("operation exceeded time limit")
    assert err(ms.find_documents, "lab", "readings").error == "LimitError"


def test_no_pymongo_tool_answers_not_installed(monkeypatch):
    monkeypatch.setitem(sys.modules, "pymongo", None)
    monkeypatch.setenv("RICEMATH_MONGODB_LAB", SECRET)
    app = server.MCPServer("x")
    server.register_mongodb(app, ["lab"])
    try:
        result = asyncio.run(app.call_tool("list_collections", {"source": "lab"}))
    finally:
        ms.configure([])
    text = str(result)
    assert "NotInstalledError" in text and "pip install pymongo" in text


def test_no_pymongo_server_starts(monkeypatch):
    import subprocess

    code = (
        "import sys,asyncio;sys.modules['pymongo']=None;from ricemath_core import server;"
        "app=server.mcp;server.register_mongodb(app,['lab']);"
        "print(sorted(t.name for t in asyncio.run(app.list_tools())))"
    )
    env = os.environ | {"PYTHONPATH": str(ROOT / "python")}
    out = subprocess.run([sys.executable, "-c", code], check=False, env=env, capture_output=True, text=True, timeout=30)
    assert "list_collections" in out.stdout


def test_uncertainty(mongo):
    mongo.docs = [{"r": {"v": 10.0}}, {"r": {"v": 10.2}}, {"r": {"v": 9.9}}, {"r": {}}, {"r": {"v": FakeDecimal128()}}]
    out = ms.collection_uncertainty("lab", "readings", "r.v", {"a": {"$gt": 0}}, "mm")
    assert out["count"] == 4 and out["null_left_out"] == 1 and out["unit"] == "mm"
    assert out["expanded_uncertainty"] > 0 and out["coverage_probability"] == 0.95


def test_uncertainty_errors(mongo):
    mongo.docs = [{"v": 1.0}]
    assert err(ms.collection_uncertainty, "lab", "readings", "v").field == "field"
    mongo.docs = [{"v": 1.0}, {"v": "x"}]
    assert err(ms.collection_uncertainty, "lab", "readings", "v").field == "field"
    mongo.docs = [{"v": 1.0}] * 1001
    assert err(ms.collection_uncertainty, "lab", "readings", "v").error == "LimitError"


@pytest.mark.skipif(
    not os.environ.get("RICEMATH_TEST_MONGODB"), reason="RICEMATH_TEST_MONGODB is not set: no real server test"
)
def test_real_server(monkeypatch):
    monkeypatch.setenv("RICEMATH_MONGODB_REAL", os.environ["RICEMATH_TEST_MONGODB"])
    ms.configure(["real"])
    try:
        assert ms.list_collections("real")["columns"] == ["collection"]
    finally:
        ms.configure([])
