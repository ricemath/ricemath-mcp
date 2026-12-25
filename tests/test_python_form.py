"""Tests of the Python form of the catalog: describe, call, refused types and the JSON answer."""

import importlib
import inspect
import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import calls, catalog, jsonform  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]
from ricemath_core.install import PACKAGES  # pyright: ignore[reportMissingImports]


def all_functions():
    """Return (library, function) for each function of the catalog."""
    return [(e["library"], f) for e in catalog.entries() for f in e["functions"]]


def error_of(*args, **kwargs) -> dict:
    """Return the structured error of a call."""
    with pytest.raises(ToolError) as info:
        calls.call_function(*args, **kwargs)
    return info.value.to_dict()


def test_catalog_version_is_2():
    assert {e["catalog_version"] for e in catalog.entries()} == {2}


def test_callable_functions_bind_to_the_installed_package():
    """Each described input name binds to the installed function."""
    count = 0
    for library, function in all_functions():
        data = catalog.describe_function(library, function)
        if not data["callable"]:
            assert data["reason"]
            continue
        func = getattr(importlib.import_module(PACKAGES[library]), function)
        names = {p for p in inspect.signature(func).parameters}
        kwargs = {}
        for item in data["inputs"]:
            key = item["name"] if item["name"] in names else item["name"] + "_"
            kwargs[key] = 0
        inspect.signature(func).bind(**kwargs)
        count += 1
    assert count >= 80


def test_archimedes_gives_a_finite_number():
    answer = calls.call_function(
        "dimensional", "archimedes", {"rho": 1000, "drho": 10, "g": 9.8, "l": 0.1, "mu": 0.001}
    )
    value = answer["outputs"]["result"]["value"]
    assert isinstance(value, float) and abs(value) < float("inf")


def test_gum_lists_equal_a_direct_call():
    gum = importlib.import_module("pyrmathgum")
    got = calls.call_function("gum", "combined_standard_uncertainty", {"c": [1, 2], "u": [0.1, 0.2]})
    assert got["outputs"]["result"]["value"] == gum.combined_standard_uncertainty([1, 2], [0.1, 0.2])


def test_names_without_underscore():
    data = catalog.describe_function("dimensional", "knudsen")
    assert [i["name"] for i in data["inputs"]] == ["lambda", "l"]
    assert data["rust_signature"].startswith("pub fn knudsen")
    answer = calls.call_function("dimensional", "knudsen", {"lambda": 1, "l": 2})
    assert answer["outputs"]["result"]["value"] == 0.5


def test_callable_parameter_is_refused_with_reason():
    data = catalog.describe_function("gum", "monte_carlo_fixed")
    assert data["callable"] is False and "no JSON form" in data["reason"]
    err = error_of("gum", "monte_carlo_fixed", {})
    assert err["error"] == "InputError" and "no JSON form" in err["message"]


@pytest.mark.parametrize(
    ("library", "function"),
    [("gum", "sample"), ("units-glue", "convert"), ("uncertain", "erf"), ("gum", "mc_summary")],
)
def test_each_refused_type(library, function):
    assert catalog.describe_function(library, function)["callable"] is False
    assert error_of(library, function, {})["error"] == "InputError"


def test_function_missing_in_python():
    assert catalog.describe_function("units-glue", "convert_slice")["callable"] is False


def test_text_for_float_names_the_field():
    err = error_of("gum", "coverage_factor", {"p": "x", "nu": 1})
    assert err["error"] == "InputError" and err["field"] == "p"
    assert calls.call_function("gum", "coverage_factor", {"p": 1 / 2, "nu": 5})


def test_list_and_type_errors():
    assert error_of("gum", "combined_standard_uncertainty", {"c": 1, "u": [1]})["field"] == "c"
    assert error_of("gum", "combined_standard_uncertainty", {"c": ["a"], "u": [1]})["field"] == "c"


def test_ten_thousand_and_one_numbers():
    err = error_of("gum", "combined_standard_uncertainty", {"c": [1.0] * 10001, "u": [1.0]})
    assert err["error"] == "LimitError" and err["limit"]["got"] >= 10001
    err = error_of("gum", "type_a_evaluation", {"values": [1.0] * 10001})
    assert err["error"] == "LimitError" and err["limit"]["got"] == 10001


def test_f32_variant():
    assert calls.call_function("dimensional", "mach", {"v": 1, "c": 2}, "f32")["variant"] == "f32"
    err = error_of("dimensional", "rank", {"vars": [[1, 0]]}, "f32")
    assert err["error"] == "InputError" and err["field"] == "variant"


def test_answers_are_json():
    cases = [
        ("units-glue", "parse_unit", {"text": "psi"}),
        ("dimensional", "catalog", {}),
        ("dimensional", "find", {"symbol": "Re"}),
        ("dimensional", "rank", {"vars": [[1, 0], [0, 1]]}),
        ("gum", "normal_cdf", {"z": 0.5}),
        ("units-glue", "convert_text", {"value": 1, "from": "psi", "to": "Pa"}),
    ]
    for library, function, inputs in cases:
        answer = calls.call_function(library, function, inputs)
        json.dumps(answer, allow_nan=False)


def test_jsonform_kinds():
    class Slotted:
        __slots__ = ("a",)

        def __init__(self) -> None:
            self.a = 1

    out, note = jsonform.with_note([Fraction(1, 3), float("nan"), (1, 2), Slotted(), {"x": float("-inf")}])
    assert out == ["1/3", "nan", [1, 2], {"a": 1}, {"x": "-inf"}]
    assert note and "nan" in note
    deep = [[[[[[[[1]]]]]]]]
    assert "depth limit" in json.dumps(jsonform.to_json(deep))
    assert "object at" not in json.dumps(jsonform.to_json(object()))
