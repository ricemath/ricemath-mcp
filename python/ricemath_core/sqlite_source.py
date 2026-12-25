"""Read-only tools for SQLite files. The part is off until the user names a source."""

from __future__ import annotations

import re
import sqlite3
import time
import urllib.parse
from pathlib import Path
from typing import Any

from .errors import ToolError

MAX_SOURCES = 8
MAX_COUNT = 1_000_000
MAX_LIMIT = 1000
DEFAULT_LIMIT = 100
MAX_TEXT = 500
MAX_IN = 100
QUERY_SECONDS = 5.0
OPS = {"=": "=", "!=": "!=", "<": "<", "<=": "<=", ">": ">", ">=": ">=", "like": "LIKE"}
ALL_OPS = (*OPS, "in", "is_null", "not_null")
FUNCTIONS = frozenset(
    {
        "count",
        "pragma_table_info",
        "abs",
        "length",
        "lower",
        "upper",
        "typeof",
        "coalesce",
        "ifnull",
        "like",
        "min",
        "max",
    }
)
NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")

SOURCES: dict[str, str] = {}


def _bad(message: str, field: str | None = None) -> ToolError:
    """Return an InputError."""
    return ToolError("InputError", message, field=field)


def parse_specs(options: list[str], env: str | None) -> dict[str, str]:
    """Read NAME=PATH items from the option list and the RICEMATH_SQLITE text."""
    items = options.copy()
    if env:
        items.extend(part for part in env.split(";") if part.strip())
    found: dict[str, str] = {}
    for item in items:
        name, eq, path = item.partition("=")
        if not eq or not NAME.fullmatch(name) or not path:
            raise ValueError(f"use NAME=PATH, with a NAME of letters, digits, _ or -: {name!r}")
        found[name] = path
    if len(found) > MAX_SOURCES:
        raise ValueError(f"at most {MAX_SOURCES} sources")
    return found


def configure(sources: dict[str, str]) -> None:
    """Set the sources that the tools may open."""
    SOURCES.clear()
    SOURCES.update(sources)


def _authorizer(action: int, arg1: str | None, arg2: str | None, db: str | None, trigger: str | None) -> int:
    """Allow only SELECT, READ and the short list of functions."""
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or arg1 or "").lower() in FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def _schema_authorizer(action: int, arg1: str | None, arg2: str | None, db: str | None, trigger: str | None) -> int:
    """Like the main authorizer, and also allow the table_info pragma. Only the module uses it."""
    if action == sqlite3.SQLITE_PRAGMA and arg1 == "table_info":
        return sqlite3.SQLITE_OK
    return _authorizer(action, arg1, arg2, db, trigger)


def _connect(source: str) -> sqlite3.Connection:
    """Open the file of a named source read-only, with the guards on."""
    if not isinstance(source, str) or source not in SOURCES:
        raise _bad("unknown source: use a source name, not a path", "source")
    path = SOURCES[source]
    if not Path(path).is_file():
        raise _bad(f"the file of source {source} is missing", "source")
    try:
        con = sqlite3.connect("file:" + urllib.parse.quote(path) + "?mode=ro", uri=True)
        con.execute("PRAGMA query_only=ON")
        con.execute("SELECT count(*) FROM sqlite_master").fetchone()
    except sqlite3.Error as exc:
        raise _bad(f"source {source} cannot be opened: {exc}", "source") from None
    con.set_authorizer(_authorizer)
    deadline = time.monotonic() + QUERY_SECONDS
    con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 1000)
    return con


def _run(con: sqlite3.Connection, sql: str, params: list[Any] | tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    """Run one query and return all its rows. A stop or a refusal is an error."""
    try:
        return con.execute(sql, params).fetchall()
    except sqlite3.Error as exc:
        if "interrupted" in str(exc):
            raise ToolError("LimitError", f"the query took more than {QUERY_SECONDS:g} seconds") from None
        raise _bad(f"the query failed: {exc}") from None


def _quote(name: str) -> str:
    """Quote a name that is already known from the schema."""
    return '"' + name.replace('"', '""') + '"'


def _tables(con: sqlite3.Connection) -> list[str]:
    """Return the names of the tables and views."""
    rows = _run(
        con, "SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    return [r[0] for r in rows]


def _columns(con: sqlite3.Connection, table: Any) -> list[tuple[str, str]]:
    """Return (name, type) of each column. The table must be in the schema."""
    if not isinstance(table, str) or table not in _tables(con):
        raise _bad(f"unknown table: {table!r}", "table")
    con.set_authorizer(_schema_authorizer)
    try:
        rows = _run(con, "SELECT name, type FROM pragma_table_info(?)", (table,))
    finally:
        con.set_authorizer(_authorizer)
    return [(r[0], r[1]) for r in rows]


def _value(v: Any) -> Any:
    """Make one cell safe to send: a blob is its length, a long text is cut."""
    if isinstance(v, bytes):
        return {"blob_length": len(v)}
    if isinstance(v, str) and len(v) > MAX_TEXT:
        return v[:MAX_TEXT] + "... [cut: text is longer than 500 characters]"
    return v


def _rows(rows: list[tuple[Any, ...]]) -> list[list[Any]]:
    """Convert the cells of all rows."""
    return [[_value(v) for v in row] for row in rows]


def list_tables(source: str) -> dict[str, Any]:
    """List the tables and views of a source."""
    con = _connect(source)
    try:
        names = _tables(con)
    finally:
        con.close()
    return {"columns": ["table"], "rows": [[n] for n in names], "truncated": False}


def describe_table(source: str, table: str) -> dict[str, Any]:
    """Give the columns, the row count (at most 1000000 counted) and 3 sample rows of a table."""
    con = _connect(source)
    try:
        cols = _columns(con, table)
        q = _quote(table)
        count = _run(con, f"SELECT count(*) FROM (SELECT 1 FROM {q} LIMIT {MAX_COUNT})")[0][0]
        sample = _run(con, f"SELECT * FROM {q} LIMIT 3")
    finally:
        con.close()
    return {
        "columns": [{"name": n, "type": t} for n, t in cols],
        "row_count": count,
        "row_count_capped": count >= MAX_COUNT,
        "rows": _rows(sample),
        "truncated": False,
    }


def _condition(con_cols: set[str], item: Any) -> tuple[str, list[Any]]:
    """Build one where term from {column, op, value}. Values are parameters."""
    if not isinstance(item, dict) or set(item) - {"column", "op", "value"}:
        raise _bad("a where item has column, op and value", "where")
    column, op, value = item.get("column"), item.get("op"), item.get("value")
    if column not in con_cols:
        raise _bad(f"unknown column: {column!r}", "where")
    if op not in ALL_OPS:
        raise _bad(f"op must be one of: {' '.join(ALL_OPS)}", "where")
    q = _quote(column)
    if op in ("is_null", "not_null"):
        return f"{q} IS {'NOT ' if op == 'not_null' else ''}NULL", []
    if op == "in":
        if not isinstance(value, list) or not 1 <= len(value) <= MAX_IN:
            raise _bad(f"in needs a list of 1 to {MAX_IN} values", "where")
        if not all(isinstance(v, (str, int, float)) or v is None for v in value):
            raise _bad("a value is a text or a number", "where")
        return f"{q} IN ({','.join('?' * len(value))})", list(value)
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise _bad("a value is a text or a number", "where")
    return f"{q} {OPS[op]} ?", [value]


def read_rows(
    source: str,
    table: str,
    columns: list[str] | None = None,
    where: list[dict[str, Any]] | None = None,
    order_by: list[dict[str, Any]] | None = None,
    limit: int = DEFAULT_LIMIT,
    max_limit: int = MAX_LIMIT,
) -> dict[str, Any]:
    """Read rows of a table. Names are checked against the schema; values are parameters."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= max_limit:
        raise ToolError("LimitError", f"limit must be an integer from 1 to {max_limit}", field="limit")
    con = _connect(source)
    try:
        known = [n for n, _ in _columns(con, table)]
        picked = known if columns is None else columns
        if not isinstance(picked, list) or not picked or not all(c in known for c in picked):
            raise _bad("columns must be a list of column names of the table", "columns")
        terms: list[str] = []
        params: list[Any] = []
        for item in where or []:
            text, vals = _condition(set(known), item)
            terms.append(text)
            params.extend(vals)
        order: list[str] = []
        for item in order_by or []:
            if not isinstance(item, dict) or item.get("column") not in known:
                raise _bad("order_by items are {column, direction} with a column of the table", "order_by")
            direction = str(item.get("direction", "asc")).lower()
            if direction not in ("asc", "desc"):
                raise _bad("direction is asc or desc", "order_by")
            order.append(f"{_quote(item['column'])} {direction.upper()}")
        sql = f"SELECT {','.join(_quote(c) for c in picked)} FROM {_quote(table)}"
        if terms:
            sql += " WHERE " + " AND ".join(terms)
        if order:
            sql += " ORDER BY " + ",".join(order)
        rows = _run(con, sql + f" LIMIT {limit + 1}", params)
    finally:
        con.close()
    return {"columns": picked, "rows": _rows(rows[:limit]), "truncated": len(rows) > limit}
