"""Search with groups, other names and the question list."""

import csv
from pathlib import Path

import pytest
from ricemath_core import catalog  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]

QUESTIONS = list(
    csv.DictReader((Path(__file__).parent / "search_questions.tsv").open(encoding="utf-8"), delimiter="\t")
)


def test_question_list_has_at_least_60_rows():
    """Given the question file, when it is read, then it has at least 60 questions."""
    assert len(QUESTIONS) >= 60


@pytest.mark.parametrize("row", QUESTIONS, ids=[r["function"] for r in QUESTIONS])
def test_expected_function_in_first_three(row):
    """Given a question of the file, when the search runs, then the expected function is in the first three."""
    found = [(r["library"], r["function"]) for r in catalog.search_functions(row["question"], 3)]
    assert (row["library"], row["function"]) in found


def test_library_and_group_filter_and_at_most_8():
    """Given a library and a group, when the search runs, then each result is of that group and there are at most 8."""
    group = catalog.list_groups("acoustics")["groups"][0]["group"]
    rows = catalog.search_functions("level", 50, "acoustics", group)
    assert 0 < len(rows) <= 8
    assert {r["group"] for r in rows} == {group}
    assert len(catalog.search_functions("pressure", 50)) <= 8


def test_result_has_inputs():
    """Given a search, when it answers, then each row has the list inputs with a unit field."""
    row = catalog.search_functions("reynolds", 1, "dimensional")[0]
    assert isinstance(row["inputs"], list)
    assert all({"name", "type", "unit"} <= set(i) for i in row["inputs"])


def test_list_groups_counts():
    """Given list_groups with a library, when it runs, then each group has its count."""
    answer = catalog.list_groups("acoustics")
    assert answer["groups"] and all(g["count"] > 0 for g in answer["groups"])
    assert sum(g["count"] for g in answer["groups"]) <= next(
        i["functions"] for i in catalog.index() if i["library"] == "acoustics"
    )


def test_list_groups_without_library_and_unknown():
    """Given no library, when list_groups runs, then it gives the libraries; an unknown one is an error."""
    assert len(catalog.list_groups()["libraries"]) == len(catalog.index())
    with pytest.raises(ToolError):
        catalog.list_groups("nolib")


def test_other_name_beats_summary_word():
    """Given an exact other name, when it is searched, then its function is first."""
    assert catalog.search_functions("tangent of a dual number", 3)[0]["function"] == "dual_tan"
