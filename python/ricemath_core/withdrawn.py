"""Functions that the libraries withdrew. They are refused in the hosted mode only."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from .errors import ToolError

_state = {"hosted": False}
DEVICE_ARGUMENT = "meter"


def set_hosted(on: bool) -> None:
    """Turn the hosted mode on or off. The local mode is the default."""
    _state["hosted"] = on


def is_hosted() -> bool:
    """Say whether the hosted mode is on."""
    return _state["hosted"]


@lru_cache(maxsize=1)
def _table() -> tuple[dict[tuple[str, str], frozenset[str] | None], ...]:
    """Return one table: (library, name) -> None (always withdrawn) or the device kinds that are withdrawn."""
    raw = json.loads((Path(__file__).resolve().parent / "withdrawn.json").read_text(encoding="utf-8"))
    table: dict[tuple[str, str], frozenset[str] | None] = {}
    for library, names in raw.items():
        for item in names:
            name, _, rest = item.partition("[")
            table[(library, name)] = frozenset(rest.rstrip("]").split(",")) if rest else None
    return (table,)


def hidden(library: str, function: str) -> bool:
    """Say whether the hosted mode hides the function for each call: it is withdrawn for every input."""
    return is_hosted() and _table()[0].get((library, function), "x") is None


def check(library: str, function: str, inputs: dict[str, Any] | None = None) -> None:
    """Raise the structured error when the hosted mode is on and the function is withdrawn for these inputs."""
    if not is_hosted():
        return
    table = _table()[0]
    if (library, function) not in table:
        return
    kinds = table[(library, function)]
    if kinds is not None:
        device = (inputs or {}).get(DEVICE_ARGUMENT)
        if not isinstance(device, str) or device not in kinds:
            return
    raise ToolError("InputError", f"this function is withdrawn: {library}/{function}", field="function")
