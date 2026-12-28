"""Tests of search_functions, describe_function and call_function, with the fixture rows of the pilot libraries."""

import csv
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import calls, catalog
from ricemath_core.errors import ToolError

PILOT = Path(__file__).parent / "fixtures" / "pilot"
EPS = 2.0**-52


def error_of(fn, *args, **kwargs) -> dict:
    """Return the structured error that a call raises."""
    with pytest.raises(ToolError) as info:
        fn(*args, **kwargs)
    return info.value.to_dict()


@pytest.mark.parametrize("limit", [1, 2, 10, 50])
def test_search_returns_at_most_limit(limit):
    """The result has at most `limit` rows."""
    assert 0 < len(catalog.search_functions("uncertainty", limit)) <= limit


def test_search_limit_and_limit_plus_one():
    """Limit 50 is accepted and 51 is a LimitError; 1 is accepted and 0 is a LimitError."""
    assert len(catalog.search_functions("the", 50)) <= 50
    for bad in (0, 51):
        err = error_of(catalog.search_functions, "the", bad)
        assert err["error"] == "LimitError" and err["field"] == "limit" and err["limit"]["got"] == bad
    assert error_of(catalog.search_functions, "x" * 201)["limit"]["max"] == 200
    assert catalog.search_functions("x" * 200) == []


def test_search_row_form():
    """Each row has the library, the function, the summary and the group."""
    rows = catalog.search_functions("coverage factor", 5)
    assert rows and set(rows[0]) == {
        "library",
        "function",
        "summary",
        "group",
        "inputs",
        "python_package",
        "install",
        "npm_package",
        "page",
        "released",
        "callable",
    }


def test_describe_known_and_unknown():
    """A known function gives its inputs; an unknown one names the field."""
    assert catalog.describe_function("units-glue", "convert_text")["inputs"] == [
        {"name": "value", "type": "float", "required": True},
        {"name": "from", "type": "str", "required": True},
        {"name": "to", "type": "str", "required": True},
    ]
    assert error_of(catalog.describe_function, "gum", "nope")["field"] == "function"
    assert error_of(catalog.describe_function, "nolib", "x")["field"] == "library"
    err = error_of(catalog.describe_function, "gum", "x" * 101)
    assert err["field"] == "function" and set(err) == {"error", "message", "limit", "field", "unit"}


def test_call_limit_error_form():
    """A number out of range gives LimitError with limit set; NaN gives InputError."""
    args = ("gum", "coverage_factor")
    err = error_of(calls.call_function, *args, {"p": 1e301, "nu": 5.0})
    assert err["error"] == "LimitError" and err["field"] == "p" and err["limit"]["got"] == 1e301
    assert error_of(calls.call_function, *args, {"p": math.nan, "nu": 5.0})["error"] == "InputError"
    assert error_of(calls.call_function, *args, {"p": 0.9})["field"] == "nu"
    assert error_of(calls.call_function, *args, {"p": 0.9, "nu": 1.0, "zz": 1})["field"] == "zz"
    assert error_of(calls.call_function, "units-glue", "convert_text", {"value": 1, "from": "a" * 201, "to": "Pa"})[
        "limit"
    ] == {"name": "from", "max": 200, "got": 201}


def test_call_library_error_is_structured():
    """An error of the library is returned with its name."""
    err = error_of(calls.call_function, "units-glue", "convert_text", {"value": 1.0, "from": "psi", "to": "m"})
    assert err["error"] == "DimensionMismatchError"


def rows(library: str, name: str):
    """Yield the fixture rows of a library as dicts."""
    path = PILOT / library / "tests" / "fixtures" / name
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    yield from csv.DictReader(lines, delimiter="\t")


def replay(library: str, row: dict, args: list) -> None:
    """Call through call_function and compare with the oracle value of the row."""
    function = row["function"]
    names = [i["name"] for i in catalog.describe_function(library, function)["inputs"]]
    if len(names) != len(args):
        return
    if row["error"] != "-":
        return
    got = calls.call_function(library, function, dict(zip(names, args)))["outputs"]["result"]["value"]
    o, scale, k = float(row["o"]), float(row["scale"]), float(row["k"])
    assert abs(got - o) <= k * (EPS * scale + 2.2e-308) * 2 + 1e-300, (function, args, got, o)


def test_replay_units_glue_convert_text():
    """The convert_text rows of units-glue give the same values."""
    count = 0
    for row in rows("units-glue", "values.tsv"):
        if row["function"] == "convert_text" and row["error"] == "-":
            src, dst = row["units"].split(",")
            replay("units-glue", row, [float(row["value"]), src, dst])
            count += 1
    assert count >= 10


def test_replay_dimensional():
    """The first rows of each dimensional function give the same values."""
    seen: dict[str, int] = {}
    for row in rows("dimensional", "values.tsv"):
        if seen.get(row["function"], 0) < 2:
            seen[row["function"]] = seen.get(row["function"], 0) + 1
            replay("dimensional", row, [float(a) for a in row["args"].split(",")])
    assert len(seen) > 10


def test_replay_gum_scalar_rows():
    """The scalar rows of gum (no slice argument) give the same values."""
    seen: dict[str, int] = {}
    for row in rows("gum", "values.tsv"):
        if row["n"] == row["variant"] == "-" and row["args"] != "-" and seen.get(row["function"], 0) < 2:
            seen[row["function"]] = seen.get(row["function"], 0) + 1
            replay("gum", row, [float(a) for a in row["args"].split(",")])
    assert len(seen) >= 3
