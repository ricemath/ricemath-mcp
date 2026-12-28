"""Tests of the units that ricemath-mcp adds to units-glue: values, notes, refusals and the 2 pi of rpm."""

import asyncio
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from make_sample_db import make_sample_db
from ricemath_core import measure, units  # pyright: ignore[reportMissingImports]
from ricemath_core import sqlite_source as ss  # pyright: ignore[reportMissingImports]
from ricemath_core import table_compute as tc  # pyright: ignore[reportMissingImports]
from ricemath_core.hosted_workers import WorkerPool  # pyright: ignore[reportMissingImports]
from ricemath_core.install import load_library  # pyright: ignore[reportMissingImports]
from test_tools_generic import error_of

# (value, from, to, printed value, relative tolerance): the rounded number that NIST SP 811 Appendix B.8 prints.
# acre is the value of the 0.3048 m foot (85 FR 62698); eV, au and pc are the numbers of the SI Brochure and the IAU.
PRINTED = [
    (1, "yd", "m", 0.9144, 1e-15),
    (1, "nmi", "m", 1852, 1e-15),
    (1, "AU", "m", 1.495979e11, 1e-6),
    (1, "au", "km", 149597870.7, 1e-15),
    (1, "ly", "m", 9.46073e15, 1e-6),
    (1, "pc", "m", 3.085678e16, 1e-6),
    (1, "Mpc", "pc", 1e6, 1e-14),
    (1, "acre", "m^2", 4046.8564224, 1e-15),
    (640, "acre", "mi^2", 1, 1e-14),
    (1, "ha", "m^2", 1e4, 1e-15),
    (1, "oz", "kg", 2.834952e-2, 1e-6),
    (16, "oz", "lb", 1, 1e-14),
    (1, "t", "kg", 1000, 1e-15),
    (1, "short_ton", "kg", 9.071847e2, 1e-6),
    (1, "long_ton", "kg", 1.016047e3, 1e-6),
    (1, "qt", "L", 9.463529e-1, 1e-6),
    (1, "pt", "L", 4.731765e-1, 1e-6),
    (1, "fl_oz", "mL", 2.957353e1, 1e-6),
    (1, "fl oz", "mL", 2.957353e1, 1e-6),
    (1, "week", "h", 168, 1e-15),
    (1, "day", "hr", 24, 1e-15),
    (1, "julian_year", "d", 365.25, 1e-15),
    (1, "mph", "m/s", 0.44704, 1e-15),
    (1, "mph", "kph", 1.609344, 1e-14),
    (1, "kn", "m/s", 5.144444e-1, 1e-6),
    (1, "arcsec", "rad", 4.848137e-6, 1e-6),
    (1, "arcmin", "rad", 2.908882e-4, 1e-6),
    (1, "kgf", "N", 9.80665, 1e-15),
    (1, "ozf", "N", 2.780139e-1, 1e-6),
    (1, "kip", "N", 4.448222e3, 1e-6),
    (1, "ksi", "Pa", 6.894757e6, 1e-6),
    (1, "psf", "Pa", 4.788026e1, 1e-6),
    (1, "inHg", "Pa", 3.386389e3, 1e-6),
    (1, "BTU", "J", 1055.05585262, 1e-15),
    (1, "BTU", "Btu", 1, 1e-15),
    (1, "cal", "J", 4.184, 1e-15),
    (1, "kcal", "kJ", 4.184, 1e-15),
    (1, "eV", "J", 1.602176634e-19, 1e-15),
    (1, "keV", "J", 1.602176634e-16, 1e-15),
    (1, "MeV", "J", 1.602176634e-13, 1e-15),
    (1, "Wh", "J", 3600, 1e-15),
    (1, "MWh", "kWh", 1000, 1e-15),
    (1000, "mAh", "C", 3600, 1e-14),
    (1, "gpm", "m^3/s", 6.309020e-5, 1e-6),
    (1, "cfm", "m^3/s", 4.719474e-4, 1e-6),
    (1, "oz/yd^2", "kg/m^2", 3.390575e-2, 1e-6),
    (1, "lb/yd^3", "kg/m^3", 5.932764e-1, 1e-6),
    (1, "cal/g", "J/kg", 4184, 1e-14),
    (1, "mph/s", "m/s^2", 0.44704, 1e-14),
    (1, "kcal/(kg*K)", "J/(kg*K)", 4184, 1e-14),
    (212, "°F", "°C", 100, 1e-13),
    (37, "°C", "°F", 98.6, 1e-13),
    (1, "N·m", "J", 1, 1e-15),
    (1, "m²", "cm²", 1e4, 1e-15),
    (1, "kΩ", "ohm", 1000, 1e-15),
]

# Units and prefixed units that units-glue knows; the layer must leave each one alone.
KNOWN = [
    "m",
    "kg",
    "g",
    "s",
    "A",
    "K",
    "mol",
    "cd",
    "rad",
    "sr",
    "Hz",
    "N",
    "Pa",
    "J",
    "W",
    "C",
    "V",
    "F",
    "ohm",
    "S",
    "Wb",
    "T",
    "H",
    "degC",
    "degF",
    "degR",
    "delta_degC",
    "delta_degF",
    "lm",
    "lx",
    "Bq",
    "Gy",
    "Sv",
    "kat",
    "L",
    "l",
    "bar",
    "min",
    "h",
    "d",
    "deg",
    "in",
    "ft",
    "mi",
    "lb",
    "lbm",
    "lbf",
    "psi",
    "atm",
    "torr",
    "Torr",
    "mmHg",
    "Btu",
    "BTU_IT",
    "cal_IT",
    "hp",
    "gal",
    "kWh",
    "pH",
    "mbar",
    "kPa",
    "mL",
    "um",
    "µm",
    "ft^2",
    "kg*m/s^2",
    "W/(m^2*K)",
    "1/min",
    "lbf/in^2",
    "km/h",
    "mi/h",
    "1",
    "m/m",
]


@pytest.mark.parametrize(("value", "src", "dst", "expected", "rel"), PRINTED)
def test_added_unit_has_its_published_value(value, src, dst, expected, rel):
    """Given an added unit, when it converts there and back, then the published number and the start number return."""
    assert measure.convert_units(value, src, dst)["value"] == pytest.approx(expected, rel=rel)
    assert measure.convert_units(expected, dst, src)["value"] == pytest.approx(value, rel=rel * 2)
    assert measure.check_dimensions(src, dst)["same"] is True


def test_no_unit_of_the_library_changes():
    """Given each unit of units-glue, when the layer reads it, then the unit is the one of the library, bit for bit."""
    glue = load_library("units-glue")
    for text in KNOWN:
        got, want = units.parse(text, "x").unit, glue.parse_unit(text)
        for key in ("exponents", "pi", "factor_num", "factor_den", "offset_num", "offset_den", "value"):
            assert getattr(got, key) == getattr(want, key), (text, key)


def test_each_added_symbol_is_new_to_the_library():
    """Given the table, when units-glue reads a symbol, then it refuses it; a new library release shows up here."""
    glue = load_library("units-glue")
    prefixed = [p + base for base, prefixes in units.PREFIXED.items() for p in prefixes]
    for symbol in [*units.TABLE, *prefixed, *units.AMBIGUOUS]:
        if symbol == "kWh":
            assert glue.factor_value(glue.parse_unit(symbol)) == 3600000.0
            continue
        with pytest.raises(glue.UnitsGlueError):
            glue.parse_unit(symbol)


def test_the_reader_has_the_grammar_of_the_library():
    """Given library units, when the added reader reads a compound, then it gives the unit of the library."""
    glue = load_library("units-glue")
    for text in ("kg*m/s^2", "W/(m^2*K)", "m/s/s", " ( kg * m ) / s ^ -2", "1/(min)", "((m))^+3", "kg/m*s"):
        got, want = units._Reader(text).read()[0], glue.parse_unit(text)
        assert (got.exponents, got.pi, got.factor_num, got.factor_den) == (
            want.exponents,
            want.pi,
            want.factor_num,
            want.factor_den,
        ), text


def test_rpm_never_loses_two_pi_in_silence():
    """Given rpm, when it converts, then turns and radians have their own number, and the answer says which it is."""
    for dst, want in (
        ("rad/s", 2 * math.pi),
        ("deg/s", 360.0),
        ("Hz", 1.0),
        ("1/s", 1.0),
        ("1/min", 60.0),
        ("rpm", 60.0),
    ):
        out = measure.convert_units(60, "rpm", dst)
        assert out["value"] == pytest.approx(want, rel=1e-14), dst
        assert ("note" in out) is (dst != "rpm")
    assert measure.convert_units(1, "Hz", "rpm")["value"] == pytest.approx(60)
    assert measure.convert_units(1, "rad/s", "rpm")["value"] == pytest.approx(9.549296585513721)
    assert measure.convert_units(1, "N*m*rpm", "N*m*rad/s")["value"] == pytest.approx(math.pi / 30)
    err = error_of(measure.convert_units, 1, "N*m*rpm", "W")
    assert err["error"] == "AmbiguousUnitError" and "rad/s" in err["message"] and err["field"] == "to_unit"
    assert "2 pi" in measure.parse_unit("rpm")["note"]
    out = measure.convert_units(1, "rad/s", "Hz")
    assert out["value"] == 1.0 and "2 pi" in out["note"]
    err = error_of(measure.dimensionless_number, "Re", {"rho": 1, "v": {"value": 1, "unit": "rpm"}, "l": 1, "mu": 1})
    assert err["error"] == "AmbiguousUnitError" and err["field"] == "inputs.v"


def test_notes_say_which_meaning_was_used():
    """Given a unit with more than one meaning, when it is used, then the note names the meaning; m has no note."""
    for text, word in (
        ("oz", "avoirdupois"),
        ("kcal", "thermochemical"),
        ("BTU", "IT"),
        ("acre", "0.3048"),
        ("pt", "US"),
    ):
        assert word in measure.parse_unit(text)["note"]
    assert "note" not in measure.convert_units(1, "yd", "m")
    assert "note" not in measure.convert_units(1, "psi", "kPa")


@pytest.mark.parametrize(
    ("text", "say"),
    [
        ("ton", "short_ton"),
        ("year", "365.25"),
        ("kg/yr", "julian_year"),
        ("cup", "fl_oz"),
        ("Cal", "kcal"),
        ("kt", "kn"),
        ("inH2O", "Pa"),
    ],
)
def test_ambiguous_unit_is_refused_with_advice(text, say):
    """Given a text with several meanings, when it is read, then the error says what to write."""
    err = error_of(measure.parse_unit, text)
    assert err["error"] == "AmbiguousUnitError" and say in err["message"] and err["field"] == "text"


@pytest.mark.parametrize(
    "text", ["nosuchunit", "kyd", "yd/", "2*yd", "yd yd", "yd^", "yd^100", "(yd", "yd)", "10*yd", "yd^0.5"]
)
def test_bad_text_is_a_structured_error(text):
    """Given a text that is no unit, when it is read, then the error names the field."""
    err = error_of(measure.parse_unit, text)
    assert err["field"] == "text" and "not a known unit" in err["message"]


def test_temperature_in_a_compound_and_a_too_large_unit_are_refused():
    """Given °F in a compound or a factor out of range, when it is read, then the error is clear."""
    for text in ("°F/yd", "BTU/degF", "degC/m"):
        err = error_of(measure.parse_unit, text)
        assert err["error"] == "AffineInCompoundError" and "delta_degF" in err["message"], text
    assert "too large" in error_of(measure.parse_unit, "ly^9*yd")["message"]


def test_budget_takes_added_units():
    """Given a budget in added units, when it is combined, then the values convert and the notes are in the answer."""
    out = measure.uncertainty_budget(
        [{"name": "a", "std_dev": 3, "unit": "oz"}, {"name": "b", "std_dev": 0.25, "unit": "lb"}], "oz"
    )
    assert out["combined_standard_uncertainty"] == pytest.approx(5) and "avoirdupois" in out["note"]
    out = measure.uncertainty_budget([{"name": "a", "std_dev": 60, "unit": "rpm"}], "Hz")
    assert out["combined_standard_uncertainty"] == pytest.approx(1) and "1/60 Hz" in out["note"]
    part = {"name": "a", "std_dev": 1, "unit": "rpm", "sensitivity": 2, "sensitivity_unit": "N*m"}
    assert error_of(measure.uncertainty_budget, [part], "W")["error"] == "AmbiguousUnitError"
    out = measure.uncertainty_budget([part | {"sensitivity_unit": "Hz/rpm"}], "Hz")
    assert out["combined_standard_uncertainty"] == pytest.approx(2)


def test_table_answers_carry_the_note(tmp_path):
    """Given a column, when it converts with a unit of two meanings, then the answer has the note one time."""
    ss.configure({"s": str(make_sample_db(tmp_path))})
    try:
        out = tc.convert_table_column("s", "pipe", "density", "rpm", "Hz")
        assert "1/60 Hz" in out["note"]
        assert "note" not in tc.convert_table_column("s", "pipe", "density", "kg/m^3", "g/cm^3")
        inputs = {n: {"value": 1.0} for n in ("v", "l", "mu")} | {
            "rho": {"column": "density", "unit": "oz", "to_unit": "kg"}
        }
        assert "avoirdupois" in tc.compute_from_table("s", "pipe", "dimensional", "reynolds", inputs)["note"]
    finally:
        ss.configure({})


def test_hosted_worker_converts_added_units():
    """Given a real hosted worker, when added units convert, then the values and the note come back."""

    async def exercise() -> None:
        async with WorkerPool() as pool:
            for src, dst, want in (
                ("yd", "m", 0.9144),
                ("kcal", "kJ", 4.184),
                ("rpm", "Hz", 1 / 60),
                ("°C", "K", 274.15),
            ):
                result = await pool.call("convert_units", {"value": 1, "from_unit": src, "to_unit": dst})
                answer = json.loads(result.content[0].text)
                assert answer["value"] == pytest.approx(want, rel=1e-14)
                assert ("note" in answer) is (src in ("kcal", "rpm"))

    asyncio.run(exercise())
