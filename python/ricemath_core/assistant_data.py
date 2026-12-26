"""Read assistant.json of the installed pyrmath packages. No package is imported and no text is run."""

from __future__ import annotations

import json
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

FILE_NAME = "assistant.json"
FILE_MAX = 4 * 1024 * 1024
PREFIX = "pyrmath"


def _log(package: str, reason: str) -> None:
    """Write one line to stderr that names the package and why its file is left out."""
    print(f"ricemath-mcp: assistant.json of {package} left out: {reason}", file=sys.stderr)


def _text(value: Any, name: str, optional: bool = False) -> str | None:
    """Return a text value, or raise ValueError when it is not a text."""
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a text")
    return value


def _entry(library: str, groups: dict[str, str], item: Any) -> dict[str, Any]:
    """Return the catalog entry of one function of the file, or raise ValueError."""
    if not isinstance(item, dict):
        raise ValueError("a function is not an object")  # noqa: TRY004
    function = _text(item.get("function"), "function")
    assert function is not None
    if not function.isidentifier() or function.startswith("_"):
        raise ValueError(f"function name {function[:40]!r} is not a public name")
    inputs = item.get("inputs", [])
    if not isinstance(inputs, list) or not all(isinstance(i, dict) and isinstance(i.get("name"), str) for i in inputs):
        raise ValueError(f"inputs of {function} have the wrong form")
    others = item.get("other_names", [])
    if not isinstance(others, list) or not all(isinstance(o, str) for o in others):
        raise ValueError(f"other_names of {function} have the wrong form")
    for key in ("outputs", "forms"):
        if not isinstance(item.get(key, []), list):
            raise ValueError(f"{key} of {function} has the wrong form")  # noqa: TRY004
    group = item.get("group")
    params = [{"name": i["name"], "type": str(i.get("type") or "float"), "default": i.get("default")} for i in inputs]
    return {
        "library": library,
        "kind": "assistant",
        "name": function,
        "functions": [function],
        "summary": _text(item.get("summary"), "summary"),
        "signatures": [],
        "python": {function: {"params": params, "returns": "float"}},
        "group": groups.get(group, group) if isinstance(group, str) else None,
        "other_names": others,
        "whole_task": bool(item.get("whole_task", False)),
        "assistant_inputs": [{"name": i["name"], "unit": i.get("unit"), "meaning": i.get("meaning")} for i in inputs],
        "outputs": item.get("outputs", []),
        "forms": item.get("forms", []),
        "example": item.get("example"),
        "source": item.get("source"),
        "notice": _text(item.get("notice"), "notice", optional=True),
    }


def parse(data: Any) -> tuple[str, list[dict[str, Any]]]:
    """Return (library, entries) of a decoded file, or raise ValueError."""
    if not isinstance(data, dict):
        raise ValueError("the file is not an object")  # noqa: TRY004
    library = _text(data.get("library"), "library")
    assert library is not None
    groups_raw = data.get("groups", [])
    functions = data.get("functions")
    if not isinstance(groups_raw, list) or not isinstance(functions, list):
        raise ValueError("groups and functions must be lists")  # noqa: TRY004
    groups = {
        g["id"]: g.get("title", g["id"]) for g in groups_raw if isinstance(g, dict) and isinstance(g.get("id"), str)
    }
    entries = [_entry(library, groups, item) for item in functions]
    if len({e["name"] for e in entries}) != len(entries):
        raise ValueError("a function name is used twice")
    return library, entries


def _load(dist: metadata.Distribution) -> tuple[dict[str, Any], list[dict[str, Any]]] | None:
    """Return (index row, entries) of one distribution, or None when it has no file or the file is left out."""
    name = dist.metadata["Name"] or ""
    if not name.lower().startswith(PREFIX):
        return None
    module = name.lower().replace("-", "_").replace(".", "_")
    path = Path(str(dist.locate_file(f"{module}/{FILE_NAME}")))
    if not path.is_file():
        return None
    try:
        if path.stat().st_size > FILE_MAX:
            raise ValueError("the file is larger than 4 MB")
        library, entries = parse(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        _log(name, str(exc)[:200])
        return None
    row = {"library": library, "title": library, "package": name, "version": dist.version, "functions": len(entries)}
    return row, entries


def read_installed() -> dict[str, tuple[dict[str, Any], list[dict[str, Any]]]]:
    """Return {library: (index row, entries)} of the installed pyrmath packages that have the file."""
    found: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {}
    for dist in metadata.distributions():
        try:
            item = _load(dist)
        except Exception as exc:  # noqa: BLE001 - a broken distribution never stops the server
            _log(str(getattr(dist, "_path", "?")), type(exc).__name__)
            continue
        if item is not None and item[0]["library"] not in found:
            found[item[0]["library"]] = item
    return found
