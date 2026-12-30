"""Read the catalog and answer search and describe questions."""

from __future__ import annotations

import importlib
import json
import math
import re
from functools import cache, lru_cache
from operator import itemgetter
from pathlib import Path
from typing import Any

from . import assistant_data, withdrawn
from .errors import ToolError
from .install import load_library
from .typeform import analyse, class_fields, example_json, input_kind, user_name

QUERY_MAX = 200
NAME_MAX = 100
LIMIT_MIN, LIMIT_MAX = 1, 50
RESULT_MAX = 8
OTHER_NAME_SCORE = 1e5
WHOLE_TASK_FACTOR = 1.25
VARIANT_ENDINGS = ("_f32", "_u", "_propagate", "_batch", "_with")


def catalog_path() -> Path:
    """Return the catalog file: the copy in the package, else the one in the repository."""
    here = Path(__file__).resolve().parent
    for path in (here / "pilot.json", here.parent.parent / "catalog" / "pilot.json"):
        if path.is_file():
            return path
    raise ToolError("InputError", "the catalog file is missing")


@lru_cache(maxsize=1)
def extra_other_names() -> dict[str, list[str]]:
    """Return {"library/function": [other names]} from the small data file of this package."""
    path = Path(__file__).resolve().parent / "other_names.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


@lru_cache(maxsize=1)
def entries() -> tuple[dict[str, Any], ...]:
    """Return all catalog entries."""
    return tuple(json.loads(catalog_path().read_text(encoding="utf-8")))


def library_dir() -> Path:
    """Return the folder of the library files and the index."""
    return Path(__file__).resolve().parent / "catalog"


def callable_state(
    library: str, function: str, python: dict[str, Any] | None, package: str | None = None
) -> tuple[bool, str | None]:
    """Return (callable, reason) of one function. The one rule of index, list_groups, search and describe_function.

    A function is callable when each input has a JSON form, the installed package has the function,
    and the hosted mode has not withdrawn it."""
    can_call, reason = analyse(python)
    if can_call and withdrawn.hidden(library, function):
        return False, "the function is withdrawn in the hosted mode"
    if can_call and not _installed_has(library, function, package):
        return False, "the function is not in the installed Python package"
    return can_call, reason


def count_callable(
    entries: list[dict[str, Any]] | tuple[dict[str, Any], ...], library: str | None = None, package: str | None = None
) -> tuple[int, int]:
    """Return (functions, callable functions) of the entries of one library."""
    total = callable_total = 0
    for entry in entries:
        python = entry.get("python", {})
        for name in entry["functions"]:
            total += 1
            callable_total += callable_state(library or entry["library"], name, python.get(name), package)[0]
    return total, callable_total


@lru_cache(maxsize=1)
def index() -> tuple[dict[str, Any], ...]:
    """Return the index rows {library, title, package, version, functions, callable}.

    `functions` counts every function of the library. `callable` counts the functions that `call_function` accepts.
    """
    path = library_dir() / "index.json"
    if not path.is_file():
        raise ToolError("InputError", "the catalog index is missing")
    rows = json.loads(path.read_text(encoding="utf-8"))
    found = installed_assistant()
    rows = [r for r in rows if r["library"] not in found]  # the file of the installed package wins
    rows += [row for row, _ in found.values()]
    out = []
    for row in rows:
        entries = _raw_entries(row["library"])
        out.append(row | {"callable": count_callable(entries, row["library"], row["package"])[1]})
    return tuple(sorted(out, key=itemgetter("library")))


def _raw_entries(library: str) -> tuple[dict[str, Any], ...]:
    """Return the entries of a library from the installed package or the library file, without the index check."""
    if library in installed_assistant():
        return tuple(installed_assistant()[library][1])
    return tuple(json.loads((library_dir() / f"{library}.json").read_text(encoding="utf-8")))


@cache
def installed_assistant() -> dict[str, Any]:
    """Return {library: (index row, entries)} read from assistant.json of the installed packages."""
    return assistant_data.read_installed()


def clear_caches() -> None:
    """Forget what was read, so the next question reads the installed packages again."""
    for func in (index, installed_assistant, library_entries, _search_rows):
        func.cache_clear()


@cache
def library_entries(library: str) -> tuple[dict[str, Any], ...]:
    """Return the entries of one library. The file is read at the first use."""
    if library not in {row["library"] for row in index()}:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    return _raw_entries(library)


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


def all_rows() -> list[dict[str, Any]]:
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
        "can",
        "you",
        "we",
        "get",
        "give",
        "show",
        "find",
        "want",
        "need",
        "use",
        "using",
        "calculate",
        "compute",
        "please",
        "way",
        "which",
        "when",
        "where",
        "should",
        "would",
    ]
)
# Names of languages are not search words. They choose the install line that comes first.
PYTHON_WORDS = frozenset(["python", "python3", "py", "pip", "pypi"])
NPM_WORDS = frozenset(["npm", "node", "nodejs", "javascript", "js", "typescript", "ts"])
OTHER_LANGUAGE_WORDS = frozenset(["rust", "cargo", "java", "go", "golang", "ruby", "swift", "kotlin", "php", "julia"])
LANGUAGE_WORDS = PYTHON_WORDS | NPM_WORDS | OTHER_LANGUAGE_WORDS
SITE = "https://ricemath.com"
PHRASE_BONUS = 20.0
FIELD_WEIGHTS = (("name", 3.0), ("others", 3.0), ("summary", 1.0), ("group", 1.0), ("title", 0.5))


def _inputs(row: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the inputs of a function as {name, type, unit}; the unit is None when the catalog has none."""
    python = row.get("python")
    entry = row["entry"]
    units = {user_name(i["name"]): i.get("unit") for i in entry.get("assistant_inputs", [])}
    out = []
    for param in python["params"] if python else []:
        name = user_name(param["name"])
        out.append({"name": name, "type": param["type"], "unit": units.get(name)})
    return out


def _words(text: str | None) -> set[str]:
    """Return the lower-case words of a text; an underscore is a space."""
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


@lru_cache(maxsize=1)
def _search_rows() -> tuple[tuple[dict[str, Any], dict[str, Any]], ...]:
    """Return (row, words by field) for each main function; `_f32`, `_u` and `_propagate` forms are under it."""
    titles = {item["library"]: item["title"] for item in index()}
    out = []
    for item in index():
        library = item["library"]
        rows = _rows(library)
        names = {r["function"] for r in rows}
        for row in rows:
            name = row["function"]
            if withdrawn.hidden(library, name):
                continue
            if any(name.endswith(e) and name[: -len(e)] in names for e in VARIANT_ENDINGS):
                continue
            entry = row["entry"]
            group = entry.get("group") or entry.get("name")
            others_list = list(entry.get("other_names", [])) + extra_other_names().get(f"{library}/{name}", [])
            shown = {"library": library, "function": name, "summary": row["summary"], "group": group}
            shown["inputs"] = _inputs(row)
            if others_list:
                shown["_others"] = tuple("_".join(re.findall(r"[a-z0-9]+", o.lower())) for o in others_list)
            if entry.get("whole_task"):
                shown["_whole"] = True
            fields: dict[str, Any] = {
                "name": _words(name),
                "summary": _words(row["summary"]),
                "group": _words(group),
                "title": _words(titles[library]),
            }
            others = " ".join(others_list)
            fields["others"] = _words(others)
            fields["phrase"] = " ".join(
                re.findall(r"[a-z0-9]+", f"{titles[library]} {row['summary']} {others}".lower())
            )
            shown["callable"] = callable_state(library, name, row["python"])[0]
            out.append((shown, fields))
    return tuple(out)


def _matches(word: str, words: set[str]) -> bool:
    """Return True when a query word is a word of the field, or the start of one (4 letters or more)."""
    return word in words or (len(word) >= 4 and any(w.startswith(word) for w in words))


def _check_search_args(query: str, limit: int, library: str | None, group: str | None = None) -> None:
    """Raise a ToolError when the query, the limit or the library is not valid."""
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
    if group is not None and (not isinstance(group, str) or not 1 <= len(group) <= NAME_MAX):
        raise ToolError("InputError", "group must be a text of 1 to 100 characters", field="group")


def _row_score(words: list[str], fields: dict[str, Any], doc_freq: dict[str, int], total: int) -> float:
    """Return the word score of one function."""
    score = 0.0
    for word in words:
        hits = [weight for field, weight in FIELD_WEIGHTS if _matches(word, fields[field])]
        if hits:
            score += max(hits) * (1 + math.log(1 + total / (1 + doc_freq[word])))
    if score and len(words) > 1 and f" {' '.join(words)} " in f" {fields['phrase']} ":
        score += PHRASE_BONUS
    return score


def search_functions(
    query: str, limit: int = 10, library: str | None = None, group: str | None = None
) -> list[dict[str, Any]]:
    """Return at most 8 rows {library, function, summary, group, inputs, python_package, install, ...}.

    An exact function name or other name comes first, then the word score. A whole task wins when scores are near.
    """
    _check_search_args(query, limit, library, group)
    full = "_".join(re.findall(r"[a-z0-9]+", query.lower()))
    all_words = re.findall(r"[a-z0-9]+", query.lower())
    skip = STOP_WORDS | LANGUAGE_WORDS
    words = [w for w in all_words if w not in skip] or [w for w in all_words if w not in LANGUAGE_WORDS]
    npm_first = any(w in NPM_WORDS for w in all_words) and not any(w in PYTHON_WORDS for w in all_words)
    rows = [
        (s, f)
        for s, f in _search_rows()
        if (library is None or s["library"] == library) and (group is None or s["group"] == group)
    ]
    doc_freq = {
        word: sum(1 for _, f in rows if _matches(word, f["name"]) or _matches(word, f["summary"]))
        for word in set(words)
    }
    scored = []
    for shown, fields in rows:
        score = (
            1e6
            if shown["function"].lower() == full
            else OTHER_NAME_SCORE
            if full in shown.get("_others", ())
            else _row_score(words, fields, doc_freq, len(rows))
        )
        if shown.get("_whole") and score < 1e6:
            score *= WHOLE_TASK_FACTOR
        if score:
            scored.append((score, shown))
    scored.sort(key=lambda item: (-item[0], not item[1]["callable"], item[1]["library"], item[1]["function"]))
    return [
        _with_install({k: v for k, v in shown.items() if not k.startswith("_")}, npm_first)
        for _, shown in scored[: min(limit, RESULT_MAX)]
    ]


def list_groups(library: str | None = None) -> dict[str, Any]:
    """Return the groups of a library with title and count; with no library, the libraries with a line and a count."""
    if library is None:
        return {
            "libraries": [
                {"library": i["library"], "title": i["title"], "functions": i["functions"], "callable": i["callable"]}
                for i in index()
            ]
        }
    if not isinstance(library, str) or library not in {i["library"] for i in index()}:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    counts: dict[str, int] = {}
    for shown, _ in _search_rows():
        if shown["library"] == library:
            counts[shown["group"]] = counts.get(shown["group"], 0) + 1
    return {
        "library": library,
        "groups": [{"group": g, "title": g, "count": c} for g, c in sorted(counts.items())],
    }


def install_fields(library: str, npm_first: bool = False) -> dict[str, Any]:
    """Return python_package, install, npm_package, page and released of a library, from the catalog index.

    A library that is not released has no install line and no package name to install.
    """
    row = next((r for r in index() if r["library"] == library), {})
    package = row.get("package") or None
    npm = row.get("npm_package") or None
    released = bool(package) and row.get("released", True) is not False
    page = f"{SITE}/{library}/"
    if not released:
        return {"python_package": package, "install": None, "npm_package": None, "page": page, "released": False}
    pip_line = f"pip install {package}"
    install = f"npm install {npm}" if npm_first and npm else pip_line
    return {"python_package": package, "install": install, "npm_package": npm, "page": page, "released": True}


def _with_install(shown: dict[str, Any], npm_first: bool) -> dict[str, Any]:
    """Return a search row with the five install fields added."""
    return shown | install_fields(shown["library"], npm_first)


def find_function(library: str, function: str) -> dict[str, Any]:
    """Return the flat row of a function or raise a structured error that names the field."""
    if not isinstance(library, str) or not library or len(library) > NAME_MAX:
        raise ToolError("InputError", "library must be a text of 1 to 100 characters", field="library")
    if not isinstance(function, str) or not function or len(function) > NAME_MAX:
        raise ToolError("InputError", "function must be a text of 1 to 100 characters", field="function")
    withdrawn.check(library, function)
    rows = _rows(library) if library in {i["library"] for i in index()} else []
    if not rows:
        raise ToolError("InputError", f"unknown library: {library}", field="library")
    for row in rows:
        if row["function"] == function:
            return row
    raise ToolError("InputError", f"unknown function {function} in library {library}", field="function")


def _installed_has(library: str, function: str, package: str | None = None) -> bool:
    """Return False only when the package is installed and has no such function.

    With `package` the module is imported by that name and the catalog index is not read."""
    try:
        if package is not None:
            return hasattr(importlib.import_module(package), function)
        return hasattr(load_library(library), function)
    except (ToolError, ImportError):
        return True


def describe_function(library: str, function: str) -> dict[str, Any]:
    """Return the entry of a function: the Python inputs, the Rust signature, and whether it can be called."""
    row = find_function(library, function)
    python = row["python"]
    can_call, reason = callable_state(library, function, python)
    inputs = []
    if python:
        for param in python["params"]:
            item = {"name": user_name(param["name"]), "type": param["type"], "required": param["default"] is None}
            kind = input_kind(param["type"], python.get("classes"))
            if kind and any(word in kind for word in ("complex", "record:", "enum:")):
                item["json_form"] = kind
                item["fields"] = class_fields(kind, python.get("classes"))
                item["example"] = example_json(kind, python.get("classes"))
            if kind in ("mapping", "list:mapping"):
                item["json_form"] = kind
                item["limits"] = {"depth": 4, "entries": 1000, "text_length": 200}
                example = row["entry"].get("example")
                source_inputs = example.get("arguments", example.get("inputs", {})) if isinstance(example, dict) else {}
                given = source_inputs.get(item["name"]) if isinstance(source_inputs, dict) else None
                if isinstance(given, dict if kind == "mapping" else list):
                    item["example"] = given
                else:
                    item["meaning"] = "The names of the keys are on the page of the library."
                    item["page"] = f"{SITE}/{library}/"
            inputs.append(item)
    entry = {k: v for k, v in row["entry"].items() if k not in ("python", "assistant_inputs")}
    if row["entry"].get("assistant_inputs"):
        units = {user_name(i["name"]): i for i in row["entry"]["assistant_inputs"]}
        for item in inputs:
            item["unit"] = units.get(item["name"], {}).get("unit")
            item["meaning"] = units.get(item["name"], {}).get("meaning") or item.get("meaning")
    extra: dict[str, Any] = {}
    if withdrawn.is_hosted():
        from . import call_limits

        found = call_limits.limits_for(library, function)
        if found:
            extra["limits"] = [call_limits.public(row) for row in found]
    return (
        entry
        | extra
        | {
            "function": function,
            "rust_signature": row["signature"] if row["entry"]["kind"] == "spec" else None,
            "returns": python["returns"] if python else None,
            "inputs": inputs,
            "callable": can_call,
            "reason": reason,
        }
    )
