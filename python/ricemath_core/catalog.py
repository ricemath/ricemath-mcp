"""Read the catalog and answer search and describe questions."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from .errors import ToolError
from .install import load_library
from .typeform import analyse, user_name

QUERY_MAX = 200
NAME_MAX = 100
LIMIT_MIN, LIMIT_MAX = 1, 50


def catalog_path() -> Path:
    """Return the catalog file: the copy in the package, else the one in the repository."""
    here = Path(__file__).resolve().parent
    for path in (here / "pilot.json", here.parent.parent / "catalog" / "pilot.json"):
        if path.is_file():
            return path
    raise ToolError("InputError", "the catalog file is missing")


@lru_cache(maxsize=1)
def entries() -> tuple[dict[str, Any], ...]:
    """Return all catalog entries."""
    return tuple(json.loads(catalog_path().read_text(encoding="utf-8")))


def _flat() -> list[dict[str, Any]]:
    """Return one row for each function name, with its signature."""
    rows = []
    for entry in entries():
        sigs = {signature_name(s): s for s in entry["signatures"]}
        for name in entry["functions"]:
            rows.append(
                {
                    "library": entry["library"],
                    "function": name,
                    "summary": entry["summary"],
                    "entry": entry,
                    "signature": sigs.get(name),
                    "python": entry.get("python", {}).get(name),
                }
            )
    return rows


def signature_name(signature: str) -> str:
    """Return the function name of a signature line."""
    head = signature.split("(", 1)[0].replace("pub fn", "").replace("def", "")
    return head.split("<", 1)[0].strip()


def parameter_names(signature: str) -> list[str]:
    """Return the parameter names of a signature line, in order."""
    inner = signature.split("(", 1)[1].rsplit(")", 1)[0]
    names, depth, cur = [], 0, ""
    for ch in inner + ",":
        if ch in "<[(":
            depth += 1
        elif ch in ">])":
            depth -= 1
        if ch == "," and depth == 0:
            name = cur.split(":", 1)[0].strip()
            if name:
                names.append(name)
            cur = ""
        else:
            cur += ch
    return names


def search_functions(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Return at most `limit` rows {library, function, summary} whose text has every query word."""
    if not isinstance(query, str) or not 1 <= len(query) <= QUERY_MAX:
        raise ToolError(
            "LimitError",
            "query must have 1 to 200 characters",
            field="query",
            limit={"name": "query", "min": 1, "max": QUERY_MAX, "got": len(query) if isinstance(query, str) else None},
        )
    if isinstance(limit, bool) or not isinstance(limit, int) or not LIMIT_MIN <= limit <= LIMIT_MAX:
        raise ToolError(
            "LimitError",
            "limit must be an integer from 1 to 50",
            field="limit",
            limit={"name": "limit", "min": LIMIT_MIN, "max": LIMIT_MAX, "got": limit},
        )
    words = query.lower().split()
    out = []
    for row in _flat():
        text = f"{row['function']} {row['summary'] or ''} {row['entry']['name']}".lower().replace("_", " ")
        if all(w in text or w in row["function"].lower() for w in words):
            out.append({"library": row["library"], "function": row["function"], "summary": row["summary"]})
            if len(out) == limit:
                break
    return out


def find_function(library: str, function: str) -> dict[str, Any]:
    """Return the flat row of a function or raise a structured error that names the field."""
    if not isinstance(library, str) or not library or len(library) > NAME_MAX:
        raise ToolError("InputError", "library must be a text of 1 to 100 characters", field="library")
    if not isinstance(function, str) or not function or len(function) > NAME_MAX:
        raise ToolError("InputError", "function must be a text of 1 to 100 characters", field="function")
    rows = [r for r in _flat() if r["library"] == library]
    if not rows:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    for row in rows:
        if row["function"] == function:
            return row
    raise ToolError("InputError", f"unknown function {function} in library {library}", field="function")


def _installed_has(library: str, function: str) -> bool:
    """Return False only when the package is installed and has no such function."""
    try:
        return hasattr(load_library(library), function)
    except ToolError:
        return True


def describe_function(library: str, function: str) -> dict[str, Any]:
    """Return the entry of a function: the Python inputs, the Rust signature, and whether it can be called."""
    row = find_function(library, function)
    python = row["python"]
    can_call, reason = analyse(python)
    if can_call and not _installed_has(library, function):
        can_call, reason = False, "the function is not in the installed Python package"
    inputs = []
    if python:
        for param in python["params"]:
            inputs.append(
                {"name": user_name(param["name"]), "type": param["type"], "required": param["default"] is None}
            )
    entry = {k: v for k, v in row["entry"].items() if k != "python"}
    return {
        **entry,
        "function": function,
        "rust_signature": row["signature"] if row["entry"]["kind"] == "spec" else None,
        "returns": python["returns"] if python else None,
        "inputs": inputs,
        "callable": can_call,
        "reason": reason,
    }
