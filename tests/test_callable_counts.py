"""Checks that the catalog counts callable functions and that search and list_groups show them."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core import catalog  # pyright: ignore[reportMissingImports]


def test_index_counts_callable_functions_per_library_and_in_total():
    """Given the catalog index, when counted, then each library has a callable number not above its functions."""
    rows = catalog.index()
    for row in rows:
        assert 0 <= row["callable"] <= row["functions"]
    total = sum(row["functions"] for row in rows)
    callable_total = sum(row["callable"] for row in rows)
    assert total == 2678
    assert 0 < callable_total < total


def test_search_marks_each_hit_callable_and_puts_callable_first_at_same_rank():
    """Given two functions named determinant, when searched, then both show callable and the callable one comes first."""
    hits = catalog.search_functions("determinant", limit=8)
    assert all(isinstance(hit["callable"], bool) for hit in hits)
    same_name = [hit for hit in hits if hit["function"] == "determinant"]
    flags = [hit["callable"] for hit in same_name]
    assert True in flags and False in flags
    assert flags == sorted(flags, reverse=True)


def test_list_groups_gives_callable_number_beside_functions():
    """Given the libraries list, when read, then each library has functions and callable."""
    libraries = catalog.list_groups()["libraries"]
    assert libraries
    for item in libraries:
        assert set(item) >= {"library", "title", "functions", "callable"}
        assert item["callable"] <= item["functions"]
