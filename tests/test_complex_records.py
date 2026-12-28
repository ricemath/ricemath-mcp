"""Calls with a complex number, a list of them, a record and an enum equal the direct Python call."""

import enum
import sys
import types
from dataclasses import dataclass
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ricemath_core import calls, catalog, jsonform, withdrawn  # pyright: ignore[reportMissingImports]
from ricemath_core.errors import ToolError  # pyright: ignore[reportMissingImports]
from ricemath_core.typeform import analyse, input_kind  # pyright: ignore[reportMissingImports]


class When(enum.IntEnum):
    """A fake enum like the one of finite-math."""

    END = 0
    BEGIN = 1


@dataclass(frozen=True)
class FiniteOverhang:
    """A fake record like the one of arch-geom."""

    projection: float
    gap: float
    left: float
    right: float


def _eta(tau: complex) -> complex:
    return tau * tau + 1


def _fidelity(d: int, j: list[complex]) -> float:
    return sum(abs(z) for z in j) / d


def _shade(overhang: FiniteOverhang, width: float, height: float, vertical_angle: float, horizontal_angle: float):
    assert vertical_angle >= 0 <= horizontal_angle
    return overhang.projection * width + overhang.gap + overhang.left - overhang.right + height


def _fv(rate: float, nper: float, payment: float, when: When) -> float:
    return rate * nper + payment + int(when)


@pytest.fixture
def fake(monkeypatch):
    """Give the libraries a fake installed package with the functions above."""
    module = types.SimpleNamespace(
        dedekind_eta=_eta,
        average_gate_fidelity=_fidelity,
        finite_overhang_shade=_shade,
        FiniteOverhang=FiniteOverhang,
        annuity_fv=_fv,
        When=When,
    )
    monkeypatch.setattr(calls, "load_library", lambda library: module)
    return module


def value_of(answer):
    return answer["outputs"]["result"]["value"]


def error_of(*args):
    with pytest.raises(ToolError) as info:
        calls.call_function(*args)
    return info.value.to_dict()


@pytest.mark.usefixtures("fake")
def test_complex_input_and_complex_answer_equal_the_direct_call():
    got = value_of(calls.call_function("elliptic-modular", "dedekind_eta", {"tau": {"re": 1.0, "im": 2.0}}))
    want = _eta(complex(1.0, 2.0))
    assert got == {"re": want.real, "im": want.imag}


@pytest.mark.usefixtures("fake")
def test_plain_number_is_the_real_part():
    got = value_of(calls.call_function("elliptic-modular", "dedekind_eta", {"tau": 3}))
    assert got == {"re": 10.0, "im": 0.0}


@pytest.mark.usefixtures("fake")
def test_list_of_complex_equals_the_direct_call():
    j = [{"re": 3.0, "im": 4.0}, 1.0]
    got = value_of(calls.call_function("diamond", "average_gate_fidelity", {"d": 2, "j": j}))
    assert got == _fidelity(2, [3 + 4j, 1 + 0j])


@pytest.mark.usefixtures("fake")
def test_record_equals_the_direct_call():
    record = {"projection": 1.5, "gap": 0.5, "left": 2.0, "right": 1.0}
    inputs = {"overhang": record, "width": 2, "height": 3, "vertical_angle": 0.1, "horizontal_angle": 0.2}
    got = value_of(calls.call_function("arch-geom", "finite_overhang_shade", inputs))
    assert got == _shade(FiniteOverhang(1.5, 0.5, 2.0, 1.0), 2, 3, 0.1, 0.2)


@pytest.mark.usefixtures("fake")
def test_enum_by_member_name_equals_the_direct_call():
    inputs = {"rate": 0.5, "nper": 4, "payment": 1, "when": "BEGIN"}
    assert value_of(calls.call_function("finite-math", "annuity_fv", inputs)) == _fv(0.5, 4, 1, When.BEGIN)
    assert When.BEGIN > When.END


@pytest.mark.usefixtures("fake")
def test_wrong_field_name_names_the_field():
    record = {"projection": 1, "gap": 0, "left": 0, "right": 0, "depth": 3}
    inputs = {"overhang": record, "width": 2, "height": 3, "vertical_angle": 0.1, "horizontal_angle": 0.2}
    err = error_of("arch-geom", "finite_overhang_shade", inputs)
    assert err["error"] == "InputError" and err["field"] == "overhang.depth"


@pytest.mark.usefixtures("fake")
def test_missing_field_names_the_field():
    inputs = {"overhang": {"projection": 1}, "width": 2, "height": 3, "vertical_angle": 0.1, "horizontal_angle": 0.2}
    err = error_of("arch-geom", "finite_overhang_shade", inputs)
    assert err["error"] == "InputError" and err["field"] == "overhang.gap"


@pytest.mark.usefixtures("fake")
def test_wrong_field_type_names_the_field():
    record = {"projection": "long", "gap": 0, "left": 0, "right": 0}
    inputs = {"overhang": record, "width": 2, "height": 3, "vertical_angle": 0.1, "horizontal_angle": 0.2}
    err = error_of("arch-geom", "finite_overhang_shade", inputs)
    assert err["error"] == "InputError" and err["field"] == "overhang.projection"


@pytest.mark.usefixtures("fake")
def test_wrong_enum_member_and_complex_part_name_the_field():
    err = error_of("finite-math", "annuity_fv", {"rate": 1, "nper": 1, "payment": 1, "when": "LATER"})
    assert err["field"] == "when" and "END" in err["message"]
    err = error_of("elliptic-modular", "dedekind_eta", {"tau": {"re": 1, "imag": 2}})
    assert err["field"] == "tau.imag"


@pytest.mark.usefixtures("fake")
def test_numbers_inside_records_count_for_the_size_limit(monkeypatch):
    monkeypatch.setattr(calls, "LIST_MAX", 5)
    record = {"projection": 1, "gap": 0, "left": 0, "right": 0}
    inputs = {"overhang": record, "width": 2, "height": 3, "vertical_angle": 0.1, "horizontal_angle": 0.2}
    err = error_of("arch-geom", "finite_overhang_shade", inputs)
    assert err["error"] == "LimitError" and err["limit"]["got"] == 8


def test_class_without_fields_stays_refused_and_names_the_type():
    python = {"params": [{"name": "x", "type": "Handle", "default": None}], "returns": "float"}
    can_call, reason = analyse(python)
    assert not can_call and "Handle" in reason
    assert input_kind("Callable[[float], float]") is None


def test_complex_answer_in_json_form():
    assert jsonform.to_json(1 + 2j) == {"re": 1.0, "im": 2.0}


def test_describe_shows_fields_and_an_example():
    data = catalog.describe_function("arch-geom", "finite_overhang_shade")
    item = data["inputs"][0]
    assert [f["name"] for f in item["fields"]] == ["projection", "gap", "left", "right"]
    assert item["example"] == {"projection": 1.0, "gap": 1.0, "left": 1.0, "right": 1.0}
    assert catalog.describe_function("elliptic-modular", "dedekind_eta")["inputs"][0]["example"] == {
        "re": 1.0,
        "im": 2.0,
    }
    assert catalog.describe_function("finite-math", "annuity_fv")["inputs"][3]["fields"] == ["END", "BEGIN"]


def test_public_text_gives_the_callable_number():
    total = sum(row["callable"] for row in catalog.index())
    root = Path(__file__).resolve().parent.parent
    for name in ("README.md", "python/README.md"):
        assert f"call {total} of" in (root / name).read_text(encoding="utf-8")
    withdrawn.set_hosted(True)
    catalog.clear_caches()
    try:
        hosted = sum(row["callable"] for row in catalog.index())
    finally:
        withdrawn.set_hosted(False)
        catalog.clear_caches()
    assert f"call {hosted} of" in (root / ".actor/actor.json").read_text(encoding="utf-8")
