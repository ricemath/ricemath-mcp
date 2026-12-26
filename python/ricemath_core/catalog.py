"""Read the catalog and answer search and describe questions."""

from __future__ import annotations

import json
import math
import re
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

from .errors import ToolError
from .install import load_library
from .typeform import analyse, user_name

QUERY_MAX = 200
NAME_MAX = 100
LIMIT_MIN, LIMIT_MAX = 1, 50
RESULT_MAX = 20
VARIANT_ENDINGS = ("_f32", "_u", "_propagate")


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


def library_dir() -> Path:
    """Return the folder of the library files and the index."""
    return Path(__file__).resolve().parent / "catalog"


@lru_cache(maxsize=1)
def index() -> tuple[dict[str, Any], ...]:
    """Return the index rows {library, title, package, version, functions}. Only this file is read at the start."""
    path = library_dir() / "index.json"
    if not path.is_file():
        raise ToolError("InputError", "the catalog index is missing")
    return tuple(json.loads(path.read_text(encoding="utf-8")))


@cache
def library_entries(library: str) -> tuple[dict[str, Any], ...]:
    """Return the entries of one library. The file is read at the first use."""
    if library not in {row["library"] for row in index()}:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    return tuple(json.loads((library_dir() / f"{library}.json").read_text(encoding="utf-8")))


def _rows(library: str) -> list[dict[str, Any]]:
    """Return one row for each function name of one library, with its signature."""
    rows = []
    for entry in library_entries(library):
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


def _flat() -> list[dict[str, Any]]:
    """Return one row for each function name of every library."""
    return [row for item in index() for row in _rows(item["library"])]


def signature_name(signature: str) -> str:
    """Return the function name of a signature line."""
    head = signature.split("(", 1)[0].replace("pub fn", "").replace("def", "")
    return head.split("<", 1)[0].strip()


STOP_WORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "of",
        "for",
        "to",
        "in",
        "on",
        "and",
        "or",
        "is",
        "are",
        "how",
        "what",
        "do",
        "does",
        "i",
        "my",
        "me",
        "with",
        "from",
        "by",
        "at",
        "as",
        "it",
    ]
)
FIELD_WEIGHTS = (("name", 3.0), ("summary", 1.0), ("group", 1.0), ("title", 0.5))


def _words(text: str | None) -> set[str]:
    """Return the lower-case words of a text; an underscore is a space."""
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


@lru_cache(maxsize=1)
def _search_rows() -> tuple[tuple[dict[str, Any], dict[str, set[str]]], ...]:
    """Return (row, words by field) for each main function; `_f32`, `_u` and `_propagate` forms are under it."""
    titles = {item["library"]: item["title"] for item in index()}
    out = []
    for item in index():
        library = item["library"]
        rows = _rows(library)
        names = {r["function"] for r in rows}
        for row in rows:
            name = row["function"]
            if any(name.endswith(e) and name[: -len(e)] in names for e in VARIANT_ENDINGS):
                continue
            entry = row["entry"]
            group = entry.get("group") or entry.get("name")
            shown = {"library": library, "function": name, "summary": row["summary"], "group": group}
            fields = {
                "name": _words(name),
                "summary": _words(row["summary"]),
                "group": _words(group),
                "title": _words(titles[library]),
            }
            out.append((shown, fields))
    return tuple(out)


def _matches(word: str, words: set[str]) -> bool:
    """Return True when a query word is a word of the field, or the start of one (4 letters or more)."""
    return word in words or (len(word) >= 4 and any(w.startswith(word) for w in words))


def search_functions(query: str, limit: int = 10, library: str | None = None) -> list[dict[str, Any]]:
    """Return at most 20 rows {library, function, summary, group}: a full name match first, then the best word score."""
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
    if library is not None and library not in {item["library"] for item in index()}:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    full = "_".join(re.findall(r"[a-z0-9]+", query.lower()))
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP_WORDS] or _words(query)
    rows = [(s, f) for s, f in _search_rows() if library is None or s["library"] == library]
    total = len(rows)
    scored = []
    doc_freq: dict[str, int] = {}
    for word in set(words):
        doc_freq[word] = sum(1 for _, f in rows if _matches(word, f["name"]) or _matches(word, f["summary"]))
    for shown, fields in rows:
        if shown["function"].lower() == full:
            scored.append((1e6, shown))
            continue
        score = 0.0
        for word in words:
            hits = [weight for field, weight in FIELD_WEIGHTS if _matches(word, fields[field])]
            if hits:
                df = doc_freq[word]
                score += max(hits) * (1 + math.log(1 + total / (1 + df)))
        if score:
            scored.append((score, shown))
    scored.sort(key=lambda item: (-item[0], item[1]["library"], item[1]["function"]))
    return [shown for _, shown in scored[: min(limit, RESULT_MAX)]]


def find_function(library: str, function: str) -> dict[str, Any]:
    """Return the flat row of a function or raise a structured error that names the field."""
    if not isinstance(library, str) or not library or len(library) > NAME_MAX:
        raise ToolError("InputError", "library must be a text of 1 to 100 characters", field="library")
    if not isinstance(function, str) or not function or len(function) > NAME_MAX:
        raise ToolError("InputError", "function must be a text of 1 to 100 characters", field="function")
    rows = _rows(library) if library in {i["library"] for i in index()} else []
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
    return entry | {
        "function": function,
        "rust_signature": row["signature"] if row["entry"]["kind"] == "spec" else None,
        "returns": python["returns"] if python else None,
        "inputs": inputs,
        "callable": can_call,
        "reason": reason,
    }
