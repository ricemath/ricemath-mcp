"""Read-only tools for a MongoDB database. The part is off until the user names a source.

The user must also make a database user with the role `read`. The checks here are a second guard.
"""

from __future__ import annotations

import contextlib
import datetime
import decimal
import math
import os
import re
import uuid
from collections.abc import Callable
from typing import Any

from . import calls
from .errors import ToolError
from .install import NotInstalledError
from .sqlite_source import MAX_SOURCES, MAX_TEXT

MAX_TIME_MS = 5000
MAX_LIMIT = 1000
DEFAULT_LIMIT = 100
DESCRIBE_DOCS = 100
STAT_DOCS_MAX = 1000
MIN_VALUES = 2
PROBABILITY = 0.95
MAX_STAGES = 20
MAX_DEPTH = 20
ENV_PREFIX = "RICEMATH_MONGODB_"
NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")

FILTER_OPS = frozenset(["$eq", "$ne", "$gt", "$gte", "$lt", "$lte", "$in", "$nin", "$exists", "$and", "$or", "$not"])
STAGES = frozenset(["$match", "$project", "$group", "$sort", "$limit", "$skip", "$unwind", "$count"])
REFUSED = frozenset(
    ["$where", "$function", "$accumulator", "$expr", "$out", "$merge", "$lookup", "$unionWith", "$graphLookup"]
)
EXPR_OPS = frozenset(["$avg", "$sum", "$min", "$max", "$stdDevSamp", "$first", "$last", "$push"])

SOURCES: list[str] = []


def _bad(message: str, field: str | None = None) -> ToolError:
    """Return an InputError."""
    return ToolError("InputError", message, field=field)


def parse_specs(options: list[str]) -> list[str]:
    """Check the names of the --mongodb options."""
    names: list[str] = []
    for name in options:
        if not NAME.fullmatch(name):
            raise ValueError(f"use a NAME of letters, digits, _ or -: {name!r}")
        if name not in names:
            names.append(name)
    if len(names) > MAX_SOURCES:
        raise ValueError(f"at most {MAX_SOURCES} sources")
    return names


def configure(names: list[str]) -> None:
    """Set the sources that the tools may open."""
    SOURCES.clear()
    SOURCES.extend(names)


def env_name(source: str) -> str:
    """Return the name of the environment variable that holds the connection text of a source."""
    return ENV_PREFIX + source.upper().replace("-", "_")


class Driver:
    """The few calls of the driver. A test replaces this class with a stand-in."""

    def __init__(self, uri: str) -> None:
        """Open a client. The driver connects at its first call."""
        try:
            import pymongo  # pyright: ignore[reportMissingImports]
        except ImportError as exc:
            raise NotInstalledError("mongodb", "pymongo") from exc
        self.client: Any = pymongo.MongoClient(uri, serverSelectionTimeoutMS=MAX_TIME_MS)
        self.db: Any = self.client.get_default_database()

    def list_collection_names(self, max_time_ms: int) -> list[str]:
        """Return the names of the collections."""
        return sorted(self.db.list_collection_names(maxTimeMS=max_time_ms))

    def find(
        self,
        collection: str,
        flt: dict[str, Any],
        projection: dict[str, int] | None,
        sort: list[tuple[str, int]] | None,
        limit: int,
        max_time_ms: int,
    ) -> list[dict[str, Any]]:
        """Run a find with a time limit and a row limit."""
        cursor = self.db[collection].find(flt, projection, limit=limit, max_time_ms=max_time_ms)
        if sort:
            cursor = cursor.sort(sort)
        return list(cursor)

    def aggregate(
        self, collection: str, pipeline: list[dict[str, Any]], max_time_ms: int, allow_disk_use: bool
    ) -> list[dict[str, Any]]:
        """Run an aggregation with a time limit and without disk use."""
        return list(self.db[collection].aggregate(pipeline, maxTimeMS=max_time_ms, allowDiskUse=allow_disk_use))

    def close(self) -> None:
        """Close the client."""
        self.client.close()


DRIVER: Callable[[str], Any] = Driver


def _clean(text: str, secret: str) -> str:
    """Remove the connection text, and any URL with a password, from a text."""
    if secret:
        text = text.replace(secret, "[hidden]")
    return re.sub(r"mongodb(\+srv)?://\S+", "[hidden]", text)


class _Session:
    """One open driver for one tool call. Every driver error leaves as a clean ToolError."""

    def __init__(self, source: str) -> None:
        """Open the driver for a named source."""
        if not isinstance(source, str) or source not in SOURCES:
            raise _bad("unknown source: use a source name", "source")
        self.secret = os.environ.get(env_name(source), "")
        if not self.secret:
            raise _bad(f"source {source} has no connection text: set {env_name(source)}", "source")
        self.drv: Any = self._guard(lambda: DRIVER(self.secret))

    def _guard(self, fn: Callable[[], Any]) -> Any:
        """Run a driver call. A failure never shows the connection text."""
        try:
            return fn()
        except ToolError:
            raise
        except Exception as exc:  # noqa: BLE001 - the driver has many error types; all are turned into data
            text = _clean(str(exc), self.secret)
            if "ExecutionTimeout" in type(exc).__name__ or "time limit" in text.lower():
                raise ToolError("LimitError", f"the call took more than {MAX_TIME_MS} ms") from None
            raise _bad(f"the database call failed ({type(exc).__name__}): {text[:300]}") from None

    def names(self) -> list[str]:
        """Return the collection names."""
        return list(self._guard(lambda: self.drv.list_collection_names(MAX_TIME_MS)))

    def known(self, collection: Any) -> str:
        """Return the collection name when the database has it."""
        if not isinstance(collection, str) or collection not in self.names():
            raise _bad(f"unknown collection: {collection!r}", "collection")
        return collection

    def find(self, collection: str, flt: dict[str, Any], projection: Any, sort: Any, limit: int) -> list[Any]:
        """Run a find with the fixed time limit."""
        return self._guard(lambda: self.drv.find(collection, flt, projection, sort, limit, MAX_TIME_MS))

    def aggregate(self, collection: str, pipeline: list[dict[str, Any]]) -> list[Any]:
        """Run an aggregation with the fixed time limit and no disk use."""
        return self._guard(lambda: self.drv.aggregate(collection, pipeline, MAX_TIME_MS, False))

    def close(self) -> None:
        """Close the driver. A failure here is not an answer."""
        with contextlib.suppress(Exception):
            self.drv.close()


def _check_limit(limit: Any, field: str = "limit") -> int:
    """Return the limit when it is an integer from 1 to 1000."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_LIMIT:
        raise ToolError("LimitError", f"limit must be an integer from 1 to {MAX_LIMIT}", field=field)
    return limit


def _scan_refused(node: Any, field: str, depth: int = 0) -> None:
    """Refuse a word of the refused list as a key at any depth."""
    if depth > MAX_DEPTH:
        raise _bad(f"the {field} is nested deeper than {MAX_DEPTH} levels", field)
    if isinstance(node, dict):
        for key, value in node.items():
            if not isinstance(key, str):
                raise _bad("a key is a text", field)
            if key in REFUSED:
                raise _bad(f"{key} is not allowed", field)
            _scan_refused(value, field, depth + 1)
    elif isinstance(node, list):
        for item in node:
            _scan_refused(item, field, depth + 1)


def _check_value(value: Any, field: str) -> None:
    """Check a value of a filter: a plain JSON value without operator keys."""
    if isinstance(value, dict):
        for key, inner in value.items():
            if key.startswith("$"):
                raise _bad(f"operator {key} is not allowed here", field)
            _check_value(inner, field)
    elif isinstance(value, list):
        for inner in value:
            _check_value(inner, field)
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise _bad("a value is a text, a number, a flag, null, a list or an object", field)


def _check_field_ops(ops: dict[str, Any], field: str) -> None:
    """Check the operators that apply to one field."""
    for op, arg in ops.items():
        if op not in FILTER_OPS or op in ("$and", "$or"):
            raise _bad(f"operator {op} is not allowed; use one of: {' '.join(sorted(FILTER_OPS))}", field)
        if op in ("$in", "$nin"):
            if not isinstance(arg, list):
                raise _bad(f"{op} needs a list", field)
            _check_value(arg, field)
        elif op == "$exists":
            if not isinstance(arg, bool):
                raise _bad("$exists needs true or false", field)
        elif op == "$not":
            if not isinstance(arg, dict) or not arg or not all(k.startswith("$") for k in arg):
                raise _bad("$not needs an object of operators", field)
            _check_field_ops(arg, field)
        else:
            _check_value(arg, field)


def check_filter(flt: Any, field: str = "filter") -> dict[str, Any]:
    """Check a filter against the operator list. Refused words fail at any depth."""
    _scan_refused(flt, field)
    if not isinstance(flt, dict):
        raise _bad("filter is an object", field)
    for key, value in flt.items():
        if key in ("$and", "$or"):
            if not isinstance(value, list) or not value:
                raise _bad(f"{key} needs a list of filters", field)
            for part in value:
                check_filter(part, field)
        elif key.startswith("$"):
            raise _bad(f"operator {key} is not allowed at the top of a filter", field)
        elif isinstance(value, dict) and value and any(k.startswith("$") for k in value):
            _check_field_ops(value, field)
        else:
            _check_value(value, field)
    return flt


def _check_expr_key(key: str, field: str) -> None:
    """Check one key of an expression object."""
    if key.startswith("$"):
        if key not in EXPR_OPS:
            raise _bad(f"{key} is not allowed; use one of: {' '.join(sorted(EXPR_OPS))}", field)
    elif not key or "." in key:
        raise _bad("a field name of an expression is not empty and has no dot", field)


def _check_expr(expr: Any, field: str, depth: int = 0) -> None:
    """Check an expression of $project or $group: numbers, field paths and the short list of operators."""
    if depth > MAX_DEPTH:
        raise _bad("the expression is nested too deep", field)
    if isinstance(expr, str):
        if expr.startswith("$$"):
            raise _bad("a variable is not allowed", field)
    elif isinstance(expr, dict):
        for key, inner in expr.items():
            _check_expr_key(key, field)
            _check_expr(inner, field, depth + 1)
    elif isinstance(expr, list):
        for inner in expr:
            _check_expr(inner, field, depth + 1)
    elif expr is not None and not isinstance(expr, (int, float, bool)):
        raise _bad("an expression is a field path, a number, a flag, null or an operator object", field)


def _stage_match(body: Any) -> None:
    check_filter(body, "pipeline")


def _stage_exprs(body: Any, need_id: bool) -> None:
    """Check the body of $project or $group."""
    if not isinstance(body, dict) or not body or (need_id and "_id" not in body):
        raise _bad("$group is an object with _id" if need_id else "$project is a non-empty object", "pipeline")
    for key, value in body.items():
        if key.startswith("$"):
            raise _bad(f"{key} is not allowed here", "pipeline")
        _check_expr(value, "pipeline")


def _stage_project(body: Any) -> None:
    _stage_exprs(body, False)


def _stage_group(body: Any) -> None:
    _stage_exprs(body, True)


def _stage_sort(body: Any) -> None:
    ok = isinstance(body, dict) and body and all(v in (1, -1) and not isinstance(v, bool) for v in body.values())
    if not ok:
        raise _bad("$sort is an object of field: 1 or -1", "pipeline")


def _stage_limit(body: Any) -> None:
    _check_limit(body, "pipeline")


def _stage_skip(body: Any) -> None:
    if isinstance(body, bool) or not isinstance(body, int) or body < 0:
        raise _bad("$skip is an integer of 0 or more", "pipeline")


def _stage_unwind(body: Any) -> None:
    path = body.get("path") if isinstance(body, dict) else body
    if isinstance(body, dict) and set(body) - {"path", "preserveNullAndEmptyArrays"}:
        raise _bad("$unwind has path and preserveNullAndEmptyArrays only", "pipeline")
    if not isinstance(path, str) or not path.startswith("$") or path.startswith("$$"):
        raise _bad("$unwind needs a field path such as $items", "pipeline")


def _stage_count(body: Any) -> None:
    if not isinstance(body, str) or not body or body.startswith("$") or "." in body:
        raise _bad("$count is a field name", "pipeline")


STAGE_CHECKS: dict[str, Callable[[Any], None]] = {
    "$match": _stage_match,
    "$project": _stage_project,
    "$group": _stage_group,
    "$sort": _stage_sort,
    "$limit": _stage_limit,
    "$skip": _stage_skip,
    "$unwind": _stage_unwind,
    "$count": _stage_count,
}


def _check_stage(stage: Any) -> None:
    """Check one stage of a pipeline."""
    if not isinstance(stage, dict) or len(stage) != 1:
        raise _bad("a stage is an object with one key", "pipeline")
    name, body = next(iter(stage.items()))
    if name in REFUSED:
        raise _bad(f"{name} is not allowed", "pipeline")
    if name not in STAGES:
        raise _bad(f"stage {name} is not allowed; use one of: {' '.join(sorted(STAGES))}", "pipeline")
    STAGE_CHECKS[name](body)


def check_pipeline(pipeline: Any) -> list[dict[str, Any]]:
    """Check a pipeline. Refused words fail at any depth, before any driver call."""
    _scan_refused(pipeline, "pipeline")
    if not isinstance(pipeline, list) or not 1 <= len(pipeline) <= MAX_STAGES:
        raise _bad(f"pipeline is a list of 1 to {MAX_STAGES} stages", "pipeline")
    for stage in pipeline:
        _check_stage(stage)
    return pipeline


def _plain(value: Any, depth: int = 0) -> Any:
    """Make a value safe to send: ObjectId, dates, Decimal128 and other types become texts."""
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value if len(value) <= MAX_TEXT else value[:MAX_TEXT] + "... [cut: text is longer than 500 characters]"
    if isinstance(value, (bytes, bytearray)):
        return {"binary_length": len(value)}
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    if isinstance(value, (decimal.Decimal, uuid.UUID)):
        return str(value)
    if hasattr(value, "to_decimal"):
        return str(value.to_decimal())
    if depth > MAX_DEPTH:
        return "[too deep]"
    if isinstance(value, dict):
        return {str(k): _plain(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v, depth + 1) for v in value]
    return str(value)


def _type_name(value: Any) -> str:
    """Return a short type name for a value."""
    if value is None:
        return "null"
    if hasattr(value, "to_decimal"):
        return "decimal128"
    return {
        bool: "bool",
        int: "int",
        float: "double",
        str: "string",
        dict: "object",
        list: "array",
        bytes: "binary",
        datetime.datetime: "date",
    }.get(type(value), type(value).__name__.lower())


def list_collections(source: str) -> dict[str, Any]:
    """List the collections of a source."""
    session = _Session(source)
    try:
        names = session.names()
    finally:
        session.close()
    return {"columns": ["collection"], "rows": [[n] for n in names], "truncated": False}


def describe_collection(source: str, collection: str) -> dict[str, Any]:
    """Give the field names, types and counts from at most 100 documents."""
    session = _Session(source)
    try:
        name = session.known(collection)
        docs = session.find(name, {}, None, None, DESCRIBE_DOCS)
    finally:
        session.close()
    fields: dict[str, dict[str, int]] = {}
    for doc in docs:
        for key, value in doc.items():
            counts = fields.setdefault(str(key), {})
            kind = _type_name(value)
            counts[kind] = counts.get(kind, 0) + 1
    return {
        "collection": name,
        "documents_sampled": len(docs),
        "fields": [{"name": k, "count": sum(v.values()), "types": v} for k, v in fields.items()],
        "truncated": len(docs) >= DESCRIBE_DOCS,
    }


def find_documents(
    source: str,
    collection: str,
    filter: dict[str, Any] | None = None,
    fields: list[str] | None = None,
    sort: list[dict[str, Any]] | None = None,
    limit: int = DEFAULT_LIMIT,
) -> dict[str, Any]:
    """Read documents. The filter uses a short operator list; there is no server-side code."""
    _check_limit(limit)
    flt = check_filter({} if filter is None else filter)
    projection: dict[str, int] | None = None
    if fields is not None:
        ok = (
            isinstance(fields, list)
            and fields
            and all(isinstance(f, str) and f and not f.startswith("$") for f in fields)
        )
        if not ok:
            raise _bad("fields is a list of field names", "fields")
        projection = dict.fromkeys(fields, 1)
    order: list[tuple[str, int]] | None = None
    if sort is not None:
        order = []
        for item in sort:
            name = item.get("field") if isinstance(item, dict) else None
            direction = str(item.get("direction", "asc")).lower() if isinstance(item, dict) else ""
            if not isinstance(name, str) or not name or name.startswith("$") or direction not in ("asc", "desc"):
                raise _bad("sort items are {field, direction} with direction asc or desc", "sort")
            order.append((name, 1 if direction == "asc" else -1))
    session = _Session(source)
    try:
        name = session.known(collection)
        docs = session.find(name, flt, projection, order, limit + 1)
    finally:
        session.close()
    return {"collection": name, "documents": [_plain(d) for d in docs[:limit]], "truncated": len(docs) > limit}


def aggregate_documents(
    source: str, collection: str, pipeline: list[dict[str, Any]], limit: int = DEFAULT_LIMIT
) -> dict[str, Any]:
    """Run a pipeline of the short stage list. The answer has at most `limit` documents."""
    _check_limit(limit)
    stages = check_pipeline(pipeline) + [{"$limit": limit + 1}]
    session = _Session(source)
    try:
        name = session.known(collection)
        docs = session.aggregate(name, stages)
    finally:
        session.close()
    return {"collection": name, "documents": [_plain(d) for d in docs[:limit]], "truncated": len(docs) > limit}


def _path_value(doc: dict[str, Any], path: str) -> Any:
    """Return the value at a dotted path, or None when a step is missing."""
    node: Any = doc
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def collection_uncertainty(
    source: str,
    collection: str,
    field: str,
    filter: dict[str, Any] | None = None,
    unit: str | None = None,
) -> dict[str, Any]:
    """Give the mean, the standard uncertainty of the mean and the 95 % expanded uncertainty of repeated readings."""
    if unit is not None and not isinstance(unit, str):
        raise _bad("unit must be a text or null", "unit")
    if not isinstance(field, str) or not field or field.startswith("$"):
        raise _bad("field is a field name", "field")
    flt = check_filter({} if filter is None else filter)
    session = _Session(source)
    try:
        name = session.known(collection)
        docs = session.find(name, flt, {field: 1}, None, STAT_DOCS_MAX + 1)
    finally:
        session.close()
    if len(docs) > STAT_DOCS_MAX:
        raise ToolError(
            "LimitError",
            f"the collection has more than {STAT_DOCS_MAX} documents for this filter; a statistic of a part is wrong",
            field="filter",
            limit={"name": "documents", "max": STAT_DOCS_MAX, "got": STAT_DOCS_MAX + 1},
        )
    raw = [_path_value(d, field) for d in docs]
    values = [v for v in raw if v is not None]
    numbers = [_number(v, field) for v in values]
    if len(numbers) < MIN_VALUES:
        raise _bad(f"at least {MIN_VALUES} values that are not null are needed; got {len(numbers)}", "field")
    type_a = calls.call_function("gum", "type_a_evaluation", {"values": numbers})["outputs"]["result"]["value"]
    mean, s, u, dof = type_a
    expanded = calls.call_function("gum", "expanded_uncertainty", {"u_c": u, "p": PROBABILITY, "nu": dof})
    return {
        "collection": name,
        "documents_used": len(docs),
        "truncated": False,
        "field": field,
        "unit": unit,
        "count": len(numbers),
        "null_left_out": len(raw) - len(values),
        "mean": mean,
        "std_dev": s,
        "std_uncertainty_of_mean": u,
        "degrees_of_freedom": dof,
        "coverage_probability": PROBABILITY,
        "expanded_uncertainty": expanded["outputs"]["result"]["value"],
    }


def _number(value: Any, field: str) -> float:
    """Return a value as a finite float. A text and a flag are errors."""
    if hasattr(value, "to_decimal"):
        value = float(value.to_decimal())
    elif isinstance(value, decimal.Decimal):
        value = float(value)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise _bad(f"field {field} has a value that is not a number", "field")
    number = float(value)
    if not math.isfinite(number):
        raise _bad(f"field {field} has a value that is not finite", "field")
    return number
