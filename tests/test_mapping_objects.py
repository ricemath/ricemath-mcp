"""Mapping arguments and object results use bounded JSON forms, with no network."""

import importlib.util
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from ricemath_core import calls, catalog
from ricemath_core.errors import ToolError


@pytest.fixture
def library(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """Build a helmholtz shaped catalog from a typed stub and a local module."""
    spec = importlib.util.spec_from_file_location("mapping_gen", Path("tools/gen_catalog.py"))
    assert spec and spec.loader
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    stub = tmp_path / "__init__.pyi"
    stub.write_text(
        'def alpha0(ideal: Mapping[str, object], delta: float = 1.0) -> object: ...\n'
        'def power_terms(terms: Sequence[Mapping[str, object]]) -> object: ...\n'
    )
    entries = gen.stub_entries("helmholtz", stub)
    module = types.ModuleType("pyrmathhelmholtz")
    exec(
        'class Record:\n    def __init__(self):\n        self.value = 2.0\n'
        'def alpha0(ideal, delta=1.0): return ideal\n'
        'def power_terms(terms): return terms\n',
        module.__dict__,
    )
    monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(calls, "load_library", lambda name: module)
    monkeypatch.setattr(catalog, "load_library", lambda name: module)
    monkeypatch.setattr(catalog, "installed_assistant", lambda: {
        "helmholtz": ({"library": "helmholtz", "title": "Helmholtz", "package": module.__name__,
                       "functions": 2, "callable": 0}, entries)
    })
    catalog.clear_caches = catalog.clear_caches  # keep the shared cache method visible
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


@pytest.mark.parametrize("value,field,error", [
    ([], "ideal", "InputError"), ({1: 2}, "ideal", "InputError"),
    ({"x": None}, "ideal.x", "InputError"), ({"x": (1,)}, "ideal.x", "InputError"),
    ({"x": float("inf")}, "ideal.x", "InputError"),
    ({"x": "a" * 201}, "ideal.x", "LimitError"),
    ({"a" * 201: 1}, "ideal", "LimitError"),
    ({"x": {"x": {"x": {"x": {}}}}}, "ideal.x.x.x.x", "LimitError"),
    ({str(i): False for i in range(1001)}, "ideal", "LimitError"),
    ({"x": [False] * 1000}, "ideal.x", "LimitError"),
])
def test_invalid_mapping_names_field(library: types.ModuleType, value: Any, field: str, error: str) -> None:
    """Given an invalid mapping, when called, then a structured error names its field."""
    with pytest.raises(ToolError) as caught:
        call(value)
    answer = caught.value.to_dict()
    assert answer["field"] == field and answer["error"] == error


def test_mapping_boundaries(library: types.ModuleType) -> None:
    """Given inputs at each limit, when called, then all are accepted."""
    for value in ({"x": "a" * 200}, {"a" * 200: True}, {"x": {"x": {"x": {}}}},
                  {str(i): False for i in range(1000)}):
        assert call(value)["outputs"]["result"]["value"] == value


@pytest.mark.parametrize("value", [2, 2.5, "text", [1, "a"], (1, 2), {"x": [1]}])
def test_allowed_object_results(library: types.ModuleType, value: Any) -> None:
    """Given an allowed result form, when returned as object, then it is shown."""
    library.alpha0 = lambda **kwargs: value
    assert call({})["outputs"]["result"]["value"] == (list(value) if isinstance(value, tuple) else value)


def test_library_record_result(library: types.ModuleType) -> None:
    """Given a record of the library, when returned, then its fields are shown."""
    library.alpha0 = lambda **kwargs: library.Record()
    assert call({})["outputs"]["result"]["value"] == {"value": 2.0}


@pytest.mark.parametrize("value", [object(), {1, 2}, b"abc", {object(): 1}, types.SimpleNamespace(x=1)])
def test_unsupported_object_has_no_repr(library: types.ModuleType, value: Any) -> None:
    """Given an unsupported result, when returned, then the error contains no representation."""
    library.alpha0 = lambda **kwargs: value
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
