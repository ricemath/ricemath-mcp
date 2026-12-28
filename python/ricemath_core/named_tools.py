"""Whole-task tools made from named_tools.toml and the catalog."""

from __future__ import annotations

import inspect
import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from pydantic import Field  # pyright: ignore[reportMissingImports]

from . import calls, catalog
from .errors import ToolError
from .install import load_library
from .typeform import input_kind, user_name

MAX_TOOLS = 30
MODES = ("all", "named", "general")
_TYPES: dict[str, Any] = {"float": float, "int": int, "str": str, "bool": bool}


@lru_cache(maxsize=1)
def rows() -> tuple[dict[str, Any], ...]:
    """Return the rows of named_tools.toml."""
    path = Path(__file__).resolve().parent / "named_tools.toml"
    return tuple(tomllib.loads(path.read_text(encoding="utf-8")).get("tool", []))


def in_catalog(row: dict[str, Any]) -> dict[str, Any] | None:
    """Return the catalog row of the function of a list row, or None when no library has it."""
    try:
        return catalog.find_function(row["library"], row["function"])
    except ToolError:
        return None


def installed(row: dict[str, Any]) -> bool:
    """Say whether the package of the library is installed."""
    try:
        load_library(row["library"])
    except ToolError:
        return False
    return True


def active(only_installed: bool, names: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Return the list rows that have a catalog entry (and an installed package when asked)."""
    return [r for r in (rows() if names is None else names) if in_catalog(r) and (installed(r) or not only_installed)]


def _annotation(param: dict[str, Any], meaning: dict[str, Any], classes: dict[str, Any] | None = None) -> Any:
    """Return the annotated type of one argument, with unit, type and limit in its description."""
    kind = input_kind(param["type"], classes) or "float"
    base = kind.split(":", 1)[-1]
    typ: Any = _TYPES.get(base, Any)
    if kind.startswith("list"):
        typ = list[typ]
    parts = [f"Type {param['type']}."]
    if meaning.get("meaning"):
        parts.insert(0, str(meaning["meaning"]).rstrip(".") + ".")
    if meaning.get("unit"):
        parts.append(f"Unit: {meaning['unit']}.")
    parts.append("Limit: numbers up to 1e300 in size, texts up to 200 characters, lists up to 10000 numbers.")
    return Annotated[typ, Field(description=" ".join(parts))]


def make_tool(row: dict[str, Any], crow: dict[str, Any]) -> Any:
    """Return a function for the tool of one list row. Its signature has the argument names of the catalog."""
    library, function = row["library"], row["function"]
    units = {user_name(i["name"]): i for i in crow["entry"].get("assistant_inputs", [])}
    params = []
    for p in crow["python"]["params"]:
        name = user_name(p["name"])
        default = inspect.Parameter.empty if p["default"] is None else None
        params.append(
            inspect.Parameter(
                name,
                inspect.Parameter.KEYWORD_ONLY,
                default=default,
                annotation=_annotation(p, units.get(name, {}), crow["python"].get("classes")),
            )
        )
    params.sort(key=lambda q: q.default is not inspect.Parameter.empty)

    def tool(**kwargs: Any) -> Any:
        """Call the library function; a missing package gives the install line."""
        try:
            return calls.call_function(library, function, {k: v for k, v in kwargs.items() if v is not None})
        except ToolError as exc:
            return exc.to_dict()

    example = row.get("example")
    meta = {
        "__name__": row["name"],
        "__signature__": inspect.Signature(params),
        "__annotations__": {q.name: q.annotation for q in params},
        "__doc__": row["text"] + (f" Example inputs: {example}." if example else ""),
    }
    for key, value in meta.items():
        setattr(tool, key, value)
    return tool


def register(app: Any, annotations: Any, mode: str, present: int, only_installed: bool | None = None) -> list[str]:
    """Add the whole-task tools to the server; add no more than MAX_TOOLS tools in all. Return their names."""
    if only_installed is None:
        only_installed = mode != "all"
    added = []
    for row in active(only_installed):
        crow = in_catalog(row)
        if crow is None or not crow["python"] or present + len(added) >= MAX_TOOLS:
            continue
        app.add_tool(
            make_tool(row, crow), name=row["name"], title=row["title"], description=None, annotations=annotations
        )
        added.append(row["name"])
    return added
