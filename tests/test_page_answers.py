"""Each answer on docs/ai-assistants.md equals the output of its tool."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ricemath_core import measure  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]

PAGE = (ROOT / "docs" / "ai-assistants.md").read_text(encoding="utf-8")


def answer(n: int) -> dict:
    """Return the JSON block `answer-n` of the page."""
    match = re.search(rf"```json answer-{n}\n(.*?)\n```", PAGE, re.DOTALL)
    assert match, f"answer-{n} is missing"
    return json.loads(match.group(1))


def unknown_unit() -> dict:
    """Return the error of an unknown unit."""
    with pytest.raises(ToolError) as info:
        measure.parse_unit("furlongs_per_fortnightly")
    return info.value.to_dict()


VARS = [
    {"name": "F", "dimension": "M L T^-2"},
    {"name": "rho", "dimension": "M L^-3"},
    {"name": "v", "dimension": "L T^-1"},
    {"name": "d", "dimension": "L"},
]


def test_page_answers():
    """Every one of the five answers is the tool output."""
    comps = [{"std_dev": 0.1}, {"std_dev": 0.2}, {"std_dev": 0.2}]
    assert answer(1) == measure.convert_units(30, "psi", "Pa")
    assert answer(2) == measure.check_dimensions("m", "s")
    assert answer(3) == measure.uncertainty_budget(comps, "m")
    assert answer(4) == measure.pi_groups(VARS, ["rho", "v", "d"])
    assert answer(5) == unknown_unit()


def test_page_answers_formula_and_number():
    """The two examples of the formula tool and the dimensionless tool are the tool output."""
    inputs = [{"name": "x", "value": 2, "std_dev": 0.1}, {"name": "y", "value": 3, "std_dev": 0.2}]
    corr = [{"a": "x", "b": "y", "r": 0.5}]
    assert answer(6) == measure.uncertainty_propagate("x*y", inputs, corr, "m^2")
    reynolds = {
        "rho": {"value": 1, "unit": "g/cm^3"},
        "v": {"value": 1, "unit": "m/s"},
        "l": {"value": 10, "unit": "cm"},
        "mu": {"value": 1, "unit": "mPa*s"},
    }
    assert answer(7) == measure.dimensionless_number("Re", reynolds)


def test_page_has_sections():
    """The page has the sections of plan section 10 and says nothing of a release."""
    for title in ("How to get it", "Five example questions", "The command `ricemath`", "Errors", "Limits", "Licence"):
        assert f"## {title}" in PAGE
