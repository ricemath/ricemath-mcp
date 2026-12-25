"""Tests of the read-only SQLite tools. Files are made in tmp_path."""

import asyncio
import hashlib
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core import server  # pyright: ignore[reportMissingImports]
from ricemath_core import sqlite_source as ss  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]

TOOLS = {
    "list_tables",
    "describe_table",
    "read_rows",
    "compute_from_table",
    "table_uncertainty",
    "convert_table_column",
}


@pytest.fixture
def db(tmp_path):
    """Make a database file with a few tables and register it as source `m`."""
    path = tmp_path / "m.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE t (id INTEGER, name TEXT, val REAL, b BLOB)")
    con.executemany(
        "INSERT INTO t VALUES (?,?,?,?)",
        [(1, "a", 1.5, b"xyz"), (2, "b", 2.5, None), (3, "x" * 600, None, None), (4, "d", 4.5, None)],
    )
    con.execute('CREATE TABLE "we ""ird täble é" ("co l""x" INTEGER, "ü ñ" TEXT)')
    con.execute('INSERT INTO "we ""ird täble é" VALUES (7, \'u\')')
    con.commit()
    con.close()
    ss.configure({"m": str(path)})
    yield path
    ss.configure({})


def error_of(fn, *args, **kwargs) -> ToolError:
    """Run fn and return the ToolError it raises."""
    with pytest.raises(ToolError) as info:
        fn(*args, **kwargs)
    return info.value


def digest(path: Path) -> tuple[str, int]:
    """Return the hash of the bytes and the modification time of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns


def test_no_source_no_tools():
    names = {t.name for t in asyncio.run(server.mcp.list_tools())}
    assert not TOOLS & names


def test_tools_listed_when_on():
    app = server.MCPServer("x")
    server.register_sqlite(app, {"m": "/nowhere"})
    try:
        tools = asyncio.run(app.list_tools())
    finally:
        ss.configure({})
    assert {t.name for t in tools} == TOOLS
    assert all(t.annotations.read_only_hint for t in tools)


def test_parse_specs():
    assert ss.parse_specs(["a=/x"], "b=/y;c=/z") == {"a": "/x", "b": "/y", "c": "/z"}
    with pytest.raises(ValueError):
        ss.parse_specs(["bad"], None)
    with pytest.raises(ValueError):
        ss.parse_specs([f"s{i}=/x" for i in range(9)], None)


def test_list_and_describe(db):
    assert ss.list_tables("m")["rows"] == [["t"], ['we "ird täble é']]
    d = ss.describe_table("m", "t")
    assert [c["name"] for c in d["columns"]] == ["id", "name", "val", "b"]
    assert d["row_count"] == 4 and len(d["rows"]) == 3
    assert d["rows"][0][3] == {"blob_length": 3}


def test_read_rows_filters_and_cut(db):
    r = ss.read_rows("m", "t", ["id", "name"], [{"column": "id", "op": "in", "value": [1, 3]}])
    assert r["columns"] == ["id", "name"] and len(r["rows"]) == 2 and not r["truncated"]
    assert r["rows"][1][1].startswith("x" * 500) and len(r["rows"][1][1]) < 600
    r = ss.read_rows("m", "t", None, [{"column": "val", "op": "is_null"}], [{"column": "id", "direction": "desc"}])
    assert [row[0] for row in r["rows"]] == [3]
    assert len(ss.read_rows("m", "t", None, [{"column": "name", "op": "like", "value": "a%"}])["rows"]) == 1
    assert len(ss.read_rows("m", "t", None, [{"column": "val", "op": "not_null"}])["rows"]) == 3


def test_quotes_spaces_unicode(db):
    r = ss.read_rows("m", 'we "ird täble é', ['co l"x', "ü ñ"], [{"column": "ü ñ", "op": "=", "value": "u"}])
    assert r["rows"] == [[7, "u"]]


def test_sql_text_names_refused(db):
    for table in ("t; DROP TABLE t", 't" --', "nope"):
        assert error_of(ss.read_rows, "m", table).error == "InputError"
    assert error_of(ss.read_rows, "m", "t", ["id FROM t; --"]).error == "InputError"
    bad = [{"column": "id) OR (1", "op": "=", "value": 1}]
    assert error_of(ss.read_rows, "m", "t", None, bad).field == "where"
    assert error_of(ss.read_rows, "m", "t", None, [{"column": "id", "op": "; x", "value": 1}]).error == "InputError"
    assert error_of(ss.read_rows, "m", "t", None, None, [{"column": "id; x"}]).error == "InputError"


def test_path_in_place_of_name(db):
    for fn, args in ((ss.list_tables, ()), (ss.describe_table, ("t",)), (ss.read_rows, ("t",))):
        e = error_of(fn, str(db), *args)
        assert e.error == "InputError" and e.field == "source"
    assert error_of(ss.list_tables, "../m.db").error == "InputError"


def test_missing_file_names_source_not_path(tmp_path):
    ss.configure({"gone": str(tmp_path / "secret_dir" / "gone.db")})
    try:
        e = error_of(ss.list_tables, "gone")
    finally:
        ss.configure({})
    assert "gone" in e.message and "secret_dir" not in e.message


def test_file_unchanged(db):
    before = digest(db)
    ss.list_tables("m")
    ss.describe_table("m", "t")
    ss.read_rows("m", "t", None, [{"column": "id", "op": ">", "value": 1}], [{"column": "id"}], 2)
    time.sleep(0.01)
    assert digest(db) == before


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO t VALUES (9,'z',0,NULL)",
        "DROP TABLE t",
        "UPDATE t SET id=0",
        "ATTACH DATABASE ':memory:' AS x",
        "PRAGMA query_only=OFF",
        "PRAGMA table_info(t)",
        "SELECT load_extension('x')",
        "SELECT randomblob(10)",
    ],
)
def test_direct_sql_refused(db, sql):
    con = ss._connect("m")
    with pytest.raises(sqlite3.Error):
        con.execute(sql)
    con.close()


def test_wal_written_by_other_connection(tmp_path):
    path = tmp_path / "w.db"
    w = sqlite3.connect(path)
    w.execute("PRAGMA journal_mode=WAL")
    w.execute("CREATE TABLE t (id INTEGER)")
    w.execute("INSERT INTO t VALUES (1)")
    w.commit()
    ss.configure({"w": str(path)})
    try:
        assert ss.read_rows("w", "t")["rows"] == [[1]]
        w.execute("INSERT INTO t VALUES (2)")
        w.commit()
        assert ss.read_rows("w", "t")["rows"] == [[1], [2]]
    finally:
        ss.configure({})
        w.close()


@pytest.mark.parametrize("n,truncated", [(1000, False), (1001, True)])
def test_limit_edges(tmp_path, n, truncated):
    path = tmp_path / "n.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE t (id INTEGER)")
    con.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(n)])
    con.commit()
    con.close()
    ss.configure({"n": str(path)})
    try:
        r = ss.read_rows("n", "t", limit=1000)
        assert len(r["rows"]) == 1000 and r["truncated"] is truncated
        assert len(ss.read_rows("n", "t")["rows"]) == 100
        assert error_of(ss.read_rows, "n", "t", limit=1001).error == "LimitError"
        assert error_of(ss.read_rows, "n", "t", limit=0).error == "LimitError"
    finally:
        ss.configure({})


def test_slow_query_stopped(db, monkeypatch):
    monkeypatch.setattr(ss, "QUERY_SECONDS", 0.2)
    con = ss._connect("m")
    start = time.monotonic()
    with pytest.raises(sqlite3.Error):
        con.execute("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c").fetchall()
    assert time.monotonic() - start < 5


def test_stdio_lists_tools_only_with_option(db):
    code = (
        "import asyncio,sys;from ricemath_core import server;"
        "sys.argv=['x'];print(sorted(t.name for t in asyncio.run(server.mcp.list_tools())))"
    )
    env = os.environ | {"PYTHONPATH": str(ROOT / "python")}
    out = subprocess.run([sys.executable, "-c", code], check=False, env=env, capture_output=True, text=True, timeout=30)
    assert "list_tables" not in out.stdout
