"""Size limits of slow functions. The hosted mode checks them before a call goes to a worker."""

from __future__ import annotations

import fnmatch
import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Any

from .errors import ToolError


@lru_cache(maxsize=1)
def rows() -> tuple[dict[str, Any], ...]:
    """Return the rows of call_limits.toml."""
    path = Path(__file__).resolve().parent / "call_limits.toml"
    return tuple(tomllib.loads(path.read_text(encoding="utf-8")).get("limit", []))


def limits_for(library: str, function: str) -> list[dict[str, Any]]:
    """Return the limit rows that match a library and a function name."""
    return [r for r in rows() if r["library"] == library and fnmatch.fnmatchcase(function, r["function"])]


def public(row: dict[str, Any]) -> dict[str, Any]:
    """Return the form of a limit row that describe_function shows."""
    return {"input": row["input"], "max": row["max"], "of": row["of"], "reason": row["reason"]}


def _size(row: dict[str, Any], value: Any) -> float | int | None:
    """Return the number, or the list length, that the limit judges; None when the value has another type."""
    if row["of"] == "length":
        return len(value) if isinstance(value, (list, tuple)) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value


def check(library: str, function: str, inputs: Any) -> None:
    """Raise a LimitError that names the input, the permitted value and the given value."""
    if not isinstance(inputs, dict):
        return
    for row in limits_for(library, function):
        if row["input"] not in inputs:
            continue
        size = _size(row, inputs[row["input"]])
        if size is not None and size > row["max"]:
            name = row["input"]
            raise ToolError(
                "LimitError",
                f"{name} is {size}; the most permitted for {function} is {row['max']}: {row['reason']}",
                field=name,
                limit={"name": name, "max": row["max"], "got": size},
            )
