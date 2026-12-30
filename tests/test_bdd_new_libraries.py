"""Steps of tests/features/new_libraries.feature."""

import re
import sys
import tomllib
from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then, when  # pyright: ignore[reportMissingImports]

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "tools"))

from ricemath_core import catalog  # pyright: ignore[reportMissingImports]

scenarios("features/new_libraries.feature")

# Each page number that the tool writes: (file, library count, function count, callable count).
CALLABLE_PLACES = {
    "README.md": "local",
    "python/README.md": "local",
    ".actor/actor.json": "hosted",
    ".actor/README.md": "hosted",
    "docs/apify-readme-short.md": "hosted",
}


CALLABLE_NUMBERS = {"hosted": 2168, "local": 2181}


def _pattern(name: str) -> str:
    """Return the number pattern of a page from the tool (the one place for numbers)."""
    import new_libraries  # pyright: ignore[reportMissingImports]  # tools/ is on sys.path

    for place, pattern, _template in new_libraries.NUMBER_PLACES:
        if place == name:
            return pattern
    raise AssertionError(f"no number place for {name}")


@given("the catalog", target_fixture="rows")
def _catalog_rows():
    """Step: the catalog index rows; the only step that reads the index."""
    return catalog.index()


@then("it has 85 libraries")
def _libraries(rows):
    """Step: the catalog has 85 libraries; the count is the published number."""
    assert len(rows) == 85


@then("helmholtz and nufft are found by search_functions with at least one callable function each")
def _search(rows):
    """Step: each of the two new libraries has a callable hit from search_functions."""
    for library in ("helmholtz", "nufft"):
        hits = [h for h in catalog.search_functions(library, limit=8) if h["library"] == library]
        assert hits, library
        assert any(h["callable"] for h in hits), library


@given("the README pages, actor.json, the tests and the catalog", target_fixture="numbers")
def _numbers():
    """Step: collect the numbers of each page, the test and the catalog; new because no step reads them together."""
    rows = catalog.index()
    funcs = sum(r["functions"] for r in rows)
    callable_total = sum(r["callable"] for r in rows)
    return {"libs": len(rows), "funcs": funcs, "callable": callable_total, "rows": rows}


@when("their library and function numbers are compared")
def _compare(numbers):
    """Step: each page is matched with its pattern; a page without a match fails the test."""
    numbers["pages"] = {}
    for name in CALLABLE_PLACES:
        text = (ROOT / name).read_text(encoding="utf-8")
        found = re.findall(_pattern(name), text)
        assert len(found) == 1, name
        numbers["pages"][name] = found[0]


@then("each one has the same numbers as the catalog")
def _same(numbers):
    """Step: each page and the test show the catalog library and function numbers."""
    assert numbers["libs"] == 85 and numbers["funcs"] == 2860
    counts = {n: [int(x) for x in re.findall(r"\d+", text)] for n, text in numbers["pages"].items()}
    for name, nums in counts.items():
        assert numbers["libs"] in nums and numbers["funcs"] in nums, name
        # The published callable numbers: 2168 in the hosted mode, 2181 in the local package.
        expected = CALLABLE_NUMBERS[CALLABLE_PLACES[name]]
        assert expected in nums, name
    test_text = (ROOT / "tests/test_callable_counts.py").read_text(encoding="utf-8")
    assert f"assert total == {numbers['funcs']}" in test_text


@given("the root pyproject.toml", target_fixture="pyproject")
def _pyproject():
    """Step: read the root pyproject.toml once."""
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


@when("its lint settings are read")
def _lint(pyproject):
    """Step: nothing to read beyond the table; kept so the scenario reads as the feature says."""
    assert "tool" in pyproject


@then(parsers.parse('[tool.ruff] has extend-exclude = ["tests/fixtures", "catalog/sources"] and force-exclude = true'))
def _ruff(pyproject):
    """Step: the ruff table excludes the generated stubs and forces the exclude list."""
    ruff = pyproject["tool"]["ruff"]
    assert ruff["extend-exclude"] == ["tests/fixtures", "catalog/sources"]
    assert ruff["force-exclude"] is True


@then(parsers.parse('[tool.pyright] has ignore = ["catalog/sources"]'))
def _pyright(pyproject):
    """Step: the pyright table ignores the generated stubs."""
    assert pyproject["tool"]["pyright"]["ignore"] == ["catalog/sources"]
