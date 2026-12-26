"""Tests of the library files assistant.json that installed packages carry."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import batch, calls, catalog  # type: ignore[import-not-found]  # noqa: E402  # pyright: ignore[reportMissingImports]

GOOD = {
    "library": "demo",
    "groups": [{"id": "g1", "title": "Demo group"}],
    "functions": [
        {
            "function": "double_it",
            "summary": "twice a length",
            "other_names": ["twin length"],
            "group": "g1",
            "whole_task": True,
            "inputs": [{"name": "x", "unit": "m", "meaning": "the length"}],
            "outputs": [{"name": "result", "unit": "m"}],
            "forms": ["2 x"],
            "example": {"arguments": {"x": 2}, "result": 4},
            "source": "a book",
            "notice": "check the unit",
        }
    ],
}


def make_package(root: Path, name: str, text: str, version: str = "1.2.3") -> None:
    """Write a small package with its dist-info folder below root."""
    pkg = root / name
    pkg.mkdir()
    (pkg / "__init__.py").write_text("def double_it(x):\n    return 2 * x\n", encoding="utf-8")
    (pkg / "assistant.json").write_text(text, encoding="utf-8")
    info = root / f"{name}-{version}.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n", encoding="utf-8")


@pytest.fixture
def site(tmp_path, monkeypatch):
    """Put an empty folder on sys.path and reset the catalog caches before and after."""
    monkeypatch.syspath_prepend(str(tmp_path))
    catalog.clear_caches()
    yield tmp_path
    catalog.clear_caches()
    for name in [n for n in sys.modules if n.startswith(("pyrmathdemo", "pyrmathbad"))]:
        del sys.modules[name]


def test_other_name_finds_describes_and_calls(site):
    """Given pyrmathdemo with assistant.json, when search gets an other name, then it is found, described and called."""
    make_package(site, "pyrmathdemo", json.dumps(GOOD))
    rows = catalog.search_functions("twin length")
    assert rows[0]["library"] == "demo" and rows[0]["function"] == "double_it"
    assert rows[0]["python_package"] == "pyrmathdemo"
    info = catalog.describe_function("demo", "double_it")
    assert info["inputs"][0]["unit"] == "m" and info["inputs"][0]["name"] == "x"
    assert info["outputs"] == GOOD["functions"][0]["outputs"]
    assert info["example"]["result"] == 4 and info["source"] == "a book" and info["notice"] == "check the unit"
    assert info["callable"] is True
    answer = calls.call_function("demo", "double_it", {"x": 3})
    assert answer["outputs"]["result"]["value"] == 6
    many = batch.batch_call("demo", "double_it", [{"x": 1}, {"x": 2}])
    assert "error" not in json.dumps(many)


def test_notice_is_in_the_call_result(site):
    """Given a function with a notice, when it is called, then the result has the notice."""
    make_package(site, "pyrmathdemo", json.dumps(GOOD))
    assert calls.call_function("demo", "double_it", {"x": 1})["notice"] == "check the unit"


@pytest.mark.parametrize(
    "text",
    ["{not json", json.dumps({"library": "bad", "functions": "x"}), json.dumps([1]), "x" * (4 * 1024 * 1024 + 1)],
)
def test_damaged_file_is_left_out(site, capsys, text):
    """Given a damaged, large or odd assistant.json, then the others work and stderr names the package."""
    make_package(site, "pyrmathdemo", json.dumps(GOOD))
    make_package(site, "pyrmathbad", text)
    libraries = {r["library"] for r in catalog.index()}
    assert "demo" in libraries and "bad" not in libraries
    err = capsys.readouterr().err
    assert [line for line in err.splitlines() if "pyrmathbad" in line].__len__() == 1
    assert catalog.search_functions("twin length")[0]["library"] == "demo"
    assert catalog.search_functions("psi pascal")


def test_file_of_the_package_wins_over_the_catalog(site):
    """Given a library of the catalog that has the file, then the entries of the file are used."""
    data = GOOD | {"library": "gum"}
    make_package(site, "pyrmathgum", json.dumps(data), version="9.9.9")
    row = next(r for r in catalog.index() if r["library"] == "gum")
    assert row["version"] == "9.9.9"
    assert [e["name"] for e in catalog.library_entries("gum")] == ["double_it"]
