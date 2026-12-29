"""Mapping arguments and object results use bounded JSON forms, with no network."""

import importlib.util
import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from ricemath_core import calls, catalog  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]


@pytest.fixture
def library(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[types.ModuleType]:
    """Build a helmholtz shaped catalog from a typed stub and a local module."""
    spec = importlib.util.spec_from_file_location("mapping_gen", Path("tools/gen_catalog.py"))
    assert spec and spec.loader
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    stub = tmp_path / "__init__.pyi"
    stub.write_text(
        "def alpha0(ideal: Mapping[str, object], delta: float = 1.0) -> object: ...\n"
        "def power_terms(terms: Sequence[Mapping[str, object]]) -> object: ...\n"
    )
    entries = gen.stub_entries("helmholtz", stub)
    module = types.ModuleType("pyrmathhelmholtz")
    exec(  # noqa: S102 - only the fixed local stub below is run
        "class Record:\n    def __init__(self):\n        self.value = 2.0\n"
        "def alpha0(ideal, delta=1.0): return ideal\n"
        "def power_terms(terms): return terms\n",
        module.__dict__,
    )
    monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(calls, "load_library", lambda name: module)
    monkeypatch.setattr(catalog, "load_library", lambda name: module)
    monkeypatch.setattr(
        catalog,
        "installed_assistant",
        lambda: {
            "helmholtz": (
                {
                    "library": "helmholtz",
                    "title": "Helmholtz",
                    "package": module.__name__,
                    "functions": 2,
                    "callable": 0,
                },
                entries,
            )
        },
    )
    catalog.index.cache_clear()
    catalog.library_entries.cache_clear()
    catalog._search_rows.cache_clear()
    yield module
    catalog.index.cache_clear()
    catalog.library_entries.cache_clear()
    catalog._search_rows.cache_clear()


def call(value: Any, function: str = "alpha0") -> dict:
    """Call one of the stub functions with its named mapping input."""
    return calls.call_function("helmholtz", function, {"ideal" if function == "alpha0" else "terms": value})


def test_mapping_and_sequence_calls_agree_with_catalog(library: types.ModuleType) -> None:
    """Given mapping forms, when called, then both forms run and all counts agree."""
    value = {"number": 2.0, "text": "ok", "flag": True, "nested": [{"x": False}]}
    for function, data in (("alpha0", value), ("power_terms", [value])):
        assert call(data, function)["outputs"]["result"]["value"] == data
        assert catalog.describe_function("helmholtz", function)["callable"]
        assert catalog.search_functions(function, library="helmholtz")[0]["callable"]
    assert next(row for row in catalog.index() if row["library"] == "helmholtz")["callable"] == 2


@pytest.mark.parametrize(
    "value,field,error",
    [
        ([], "ideal", "InputError"),
        ({1: 2}, "ideal", "InputError"),
        ({"x": None}, "ideal.x", "InputError"),
        ({"x": (1,)}, "ideal.x", "InputError"),
        ({"x": float("inf")}, "ideal.x", "InputError"),
        ({"x": "a" * 201}, "ideal.x", "LimitError"),
        ({"a" * 201: 1}, "ideal", "LimitError"),
        ({"x": {"x": {"x": {"x": {}}}}}, "ideal.x.x.x.x", "LimitError"),
        ({str(i): False for i in range(1001)}, "ideal", "LimitError"),
        ({"x": [False] * 1000}, "ideal.x", "LimitError"),
    ],
)
def test_invalid_mapping_names_field(library: types.ModuleType, value: Any, field: str, error: str) -> None:
    """Given an invalid mapping, when called, then a structured error names its field."""
    with pytest.raises(ToolError) as caught:
        call(value)
    answer = caught.value.to_dict()
    assert answer["field"] == field and answer["error"] == error


def test_mapping_boundaries(library: types.ModuleType) -> None:
    """Given inputs at each limit, when called, then all are accepted."""
    for value in ({"x": "a" * 200}, {"a" * 200: True}, {"x": {"x": {"x": {}}}}, {str(i): False for i in range(1000)}):
        assert call(value)["outputs"]["result"]["value"] == value


@pytest.mark.parametrize("value", [2, 2.5, "text", [1, "a"], (1, 2), {"x": [1]}])
def test_allowed_object_results(library: types.ModuleType, value: Any) -> None:
    """Given an allowed result form, when returned as object, then it is shown."""
    setattr(library, "alpha0", lambda **kwargs: value)
    assert call({})["outputs"]["result"]["value"] == (list(value) if isinstance(value, tuple) else value)


def test_library_record_result(library: types.ModuleType) -> None:
    """Given a record of the library, when returned, then its fields are shown."""
    setattr(library, "alpha0", lambda **kwargs: getattr(library, "Record")())
    assert call({})["outputs"]["result"]["value"] == {"value": 2.0}


@pytest.mark.parametrize("value", [object(), {1, 2}, b"abc", {object(): 1}, types.SimpleNamespace(x=1)])
def test_unsupported_object_has_no_repr(library: types.ModuleType, value: Any) -> None:
    """Given an unsupported result, when returned, then the error contains no representation."""
    setattr(library, "alpha0", lambda **kwargs: value)
    with pytest.raises(ToolError) as caught:
        call({})
    answer = caught.value.to_dict()
    assert answer["field"] == "result" and answer["error"] == "ResultError"
    assert "0x" not in answer["message"] and "namespace(" not in answer["message"]


def test_mapping_description_links_to_keys(library: types.ModuleType) -> None:
    """Given no source example, when described, then the library page explains the keys."""
    item = catalog.describe_function("helmholtz", "alpha0")["inputs"][0]
    assert item["page"] == "https://ricemath.com/helmholtz/"
    assert "keys" in item["meaning"]


@pytest.mark.parametrize(
    "value,field,error",
    [
        ({}, "terms", "InputError"),
        ([{}, 1], "terms[1]", "InputError"),
        ([{}] * 1001, "terms", "LimitError"),
        ([{"x": "a" * 201}], "terms[0].x", "LimitError"),
        ([{"x": {"x": {"x": {}}}}], "terms[0].x.x.x", "LimitError"),
    ],
)
def test_sequence_invalid_forms(library: types.ModuleType, value: Any, field: str, error: str) -> None:
    """Given a bad sequence, when called, then the error names its invalid field."""
    with pytest.raises(ToolError) as caught:
        call(value, "power_terms")
    assert caught.value.field == field and caught.value.error == error


def test_sequence_boundaries(library: types.ModuleType) -> None:
    """Given a sequence at its entry and depth limits, when called, then it runs."""
    for value in ([{}] * 1000, [{"x": {"x": {}}}]):
        assert call(value, "power_terms")["outputs"]["result"]["value"] == value


def test_description_uses_source_example(library: types.ModuleType) -> None:
    """Given an example in source data, when described, then its object is shown unchanged."""
    row = catalog.find_function("helmholtz", "alpha0")
    row["entry"]["example"] = {"arguments": {"ideal": {"coefficient": [2, 3]}}}
    assert catalog.describe_function("helmholtz", "alpha0")["inputs"][0]["example"] == {"coefficient": [2, 3]}


def test_recursive_mapping_is_bounded(library: types.ModuleType) -> None:
    """Given a recursive object, when validated, then depth fails before number counting."""
    value = {}
    value["x"] = value
    with pytest.raises(ToolError, match="nesting") as caught:
        call(value)
    assert caught.value.error == "LimitError"


def test_recursive_result_and_failing_property_are_safe(library: types.ModuleType) -> None:
    """Given an unreadable record or cyclic result, when returned, then a safe error is shown."""
    value = []
    value.append(value)
    setattr(library, "alpha0", lambda **kwargs: value)
    with pytest.raises(ToolError) as caught:
        call({})
    assert caught.value.error == "ResultError"

    def unreadable(self: Any) -> Any:
        """Raise text that must not reach the client."""
        raise RuntimeError("private representation 0x1234")

    setattr(getattr(library, "Record"), "broken", property(unreadable))
    setattr(library, "alpha0", lambda **kwargs: getattr(library, "Record")())
    with pytest.raises(ToolError) as caught:
        call({})
    assert caught.value.error == "ResultError" and "0x1234" not in caught.value.message


def test_missing_function_uses_the_shared_callable_rule(library: types.ModuleType) -> None:
    """Given a missing export, when listed, searched or called, then every path refuses it."""
    delattr(library, "alpha0")
    assert next(row for row in catalog.index() if row["library"] == "helmholtz")["callable"] == 1
    assert not catalog.describe_function("helmholtz", "alpha0")["callable"]
    assert not catalog.search_functions("alpha0", library="helmholtz")[0]["callable"]
    with pytest.raises(ToolError, match="not in the installed"):
        call({})
