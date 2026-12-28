"""More everyday units for the unit tools, on top of the table of units-glue.

units-glue reads each unit text first, so a unit that it knows never changes its value here. Only a text that it
refuses is read with the table below, and its own exact product, quotient, power and convert do the arithmetic.

Sources, all free:
- [SP811] NIST Special Publication 811 (2008), Guide for the Use of the International System of Units, Appendix B.8,
  https://www.nist.gov/pml/special-publication-811
- [SF] NIST and NOAA, Deprecation of the United States Survey Foot, 85 FR 62698 (2020-10-05): from 2023 the foot is
  0.3048 m exactly in all applications, and the acre is 43560 square feet of this foot.
- [SI] BIPM, The International System of Units (SI Brochure), 9th edition, tables 1 and 8.
- [IAU] IAU 2015 Resolution B2: the parsec is 648000/pi astronomical units.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from .errors import ToolError
from .install import load_library

_LB = Fraction(45359237, 100000000)  # kg [SP811]
_LBF = _LB * Fraction(980665, 100000)  # N [SP811]
_FT = Fraction(3048, 10000)  # m [SF]
_IN = _FT / 12
_GAL = 231 * _IN**3  # m^3, the US liquid gallon, the same as `gal` of units-glue [SP811]
_AU = 149597870700  # m [SI, table 8]
_CAL = Fraction(4184, 1000)  # J, the thermochemical calorie [SP811]
_MMHG = Fraction(26664477483, 200000000)  # Pa, the same as `mmHg` of units-glue

_MASS = (1, 0, 0, 0, 0, 0, 0)
_LENGTH = (0, 1, 0, 0, 0, 0, 0)
_AREA = (0, 2, 0, 0, 0, 0, 0)
_VOLUME = (0, 3, 0, 0, 0, 0, 0)
_TIME = (0, 0, 1, 0, 0, 0, 0)
_SPEED = (0, 1, -1, 0, 0, 0, 0)
_RATE = (0, 0, -1, 0, 0, 0, 0)
_FORCE = (1, 1, -2, 0, 0, 0, 0)
_PRESSURE = (1, -1, -2, 0, 0, 0, 0)
_ENERGY = (1, 2, -2, 0, 0, 0, 0)
_CHARGE = (0, 0, 1, 1, 0, 0, 0)
_FLOW = (0, 3, -1, 0, 0, 0, 0)
_NONE = (0, 0, 0, 0, 0, 0, 0)

_US_LIQUID = "is the US liquid measure, as gal is; for the imperial or the dry measure write mL or L"

# symbol: (exponents of kg m s A K mol cd, factor to SI, power of pi)
TABLE: dict[str, tuple[tuple[int, ...], Fraction, int]] = {
    "yd": (_LENGTH, 3 * _FT, 0),  # [SP811]
    "nmi": (_LENGTH, Fraction(1852), 0),  # [SP811]
    "au": (_LENGTH, Fraction(_AU), 0),  # [SI]
    "AU": (_LENGTH, Fraction(_AU), 0),
    "ly": (_LENGTH, Fraction(299792458) * 86400 * Fraction(36525, 100), 0),  # light in one Julian year [SP811]
    "pc": (_LENGTH, Fraction(648000 * _AU), -1),  # [IAU]
    "acre": (_AREA, 43560 * _FT**2, 0),  # [SF]
    "ha": (_AREA, Fraction(10000), 0),  # [SI]
    "oz": (_MASS, _LB / 16, 0),  # [SP811]
    "t": (_MASS, Fraction(1000), 0),  # [SI]
    "tonne": (_MASS, Fraction(1000), 0),
    "short_ton": (_MASS, 2000 * _LB, 0),  # [SP811]
    "long_ton": (_MASS, 2240 * _LB, 0),  # [SP811]
    "qt": (_VOLUME, _GAL / 4, 0),  # [SP811]
    "pt": (_VOLUME, _GAL / 8, 0),  # [SP811]
    "fl_oz": (_VOLUME, _GAL / 128, 0),  # [SP811]
    "sec": (_TIME, Fraction(1), 0),
    "hr": (_TIME, Fraction(3600), 0),
    "day": (_TIME, Fraction(86400), 0),
    "week": (_TIME, Fraction(7 * 86400), 0),
    "julian_year": (_TIME, Fraction(36525 * 864), 0),  # 365.25 d [SI, as used in the light year]
    "mph": (_SPEED, 5280 * _FT / 3600, 0),  # [SP811]
    "kph": (_SPEED, Fraction(1000, 3600), 0),
    "kn": (_SPEED, Fraction(1852, 3600), 0),  # [SP811]
    "knot": (_SPEED, Fraction(1852, 3600), 0),
    "rpm": (_RATE, Fraction(2, 60), 1),  # one turn is 2 pi rad: 0.1047198 rad/s [SP811]
    "arcmin": (_NONE, Fraction(1, 180 * 60), 1),  # [SI, table 8]
    "arcsec": (_NONE, Fraction(1, 180 * 3600), 1),  # [SI, table 8]
    "kgf": (_FORCE, Fraction(980665, 100000), 0),  # [SP811]
    "ozf": (_FORCE, _LBF / 16, 0),  # [SP811]
    "kip": (_FORCE, 1000 * _LBF, 0),  # [SP811]
    "ksi": (_PRESSURE, 1000 * _LBF / _IN**2, 0),  # [SP811]
    "psf": (_PRESSURE, _LBF / _FT**2, 0),  # [SP811]
    "inHg": (_PRESSURE, Fraction(254, 10) * _MMHG, 0),  # 25.4 mmHg, conventional [SP811]
    "BTU": (_ENERGY, Fraction(52752792631, 50000000), 0),  # the same as `Btu` and `BTU_IT` of units-glue
    "cal": (_ENERGY, _CAL, 0),  # [SP811]
    "cal_th": (_ENERGY, _CAL, 0),  # [SP811]
    "eV": (_ENERGY, Fraction(1602176634, 10**28), 0),  # exact since 2019 [SI, tables 1 and 8]
    "Wh": (_ENERGY, Fraction(3600), 0),  # [SP811]
    "Ah": (_CHARGE, Fraction(3600), 0),  # [SP811]
    "gpm": (_FLOW, _GAL / 60, 0),  # [SP811]
    "cfm": (_FLOW, _FT**3 / 60, 0),  # [SP811]
}

# The symbols above that take an SI prefix, and the prefixes that are in normal use with each.
PREFIXED: dict[str, tuple[str, ...]] = {
    "cal": ("k", "M", "G"),
    "eV": ("n", "u", "µ", "m", "k", "M", "G", "T", "P", "E"),
    "Wh": ("u", "µ", "m", "k", "M", "G", "T"),
    "Ah": ("u", "µ", "m", "k"),
    "pc": ("k", "M", "G"),
    "ly": ("k", "M", "G"),
}

# What was assumed for a symbol that has more than one meaning. The answer of a tool shows the text.
NOTES: dict[str, str] = {
    "oz": "oz is the avoirdupois ounce, a mass; the volume is fl_oz and the force is ozf.",
    "cal": "cal is the thermochemical calorie, 4.184 J; the IT calorie, 4.1868 J, is cal_IT.",
    "BTU": "BTU is the IT Btu, 1055.05585262 J, the same as Btu.",
    "acre": "acre is 43560 ft^2 with the foot of 0.3048 m; the older US survey acre is 0.0004 % larger.",
    "qt": f"qt {_US_LIQUID}.",
    "pt": f"pt {_US_LIQUID}.",
    "fl_oz": f"fl_oz {_US_LIQUID}.",
    "gpm": "gpm is US liquid gallons per minute.",
}

AMBIGUOUS: dict[str, str] = {
    "ton": "ton has several meanings: write t (1000 kg), short_ton (2000 lb) or long_ton (2240 lb)",
    "tons": "ton has several meanings: write t (1000 kg), short_ton (2000 lb) or long_ton (2240 lb)",
    "yr": "a year has several lengths: write julian_year (365.25 d) or give the number of days in d",
    "year": "a year has several lengths: write julian_year (365.25 d) or give the number of days in d",
    "cup": "cup has several sizes: write mL or fl_oz (a US cup is 8 fl_oz)",
    "Cal": "Cal can mean 1000 cal: write kcal or cal",
    "kt": "kt can mean a knot or 1000 tonnes: write kn or t",
    "kts": "write kn for knots",
    "inH2O": "inH2O depends on the temperature of the water: write Pa",
}

_ANGLES = ("rad", "deg", "arcmin", "arcsec")
_TOKEN = re.compile(r"\s*(?:([A-Za-zµ][A-Za-z0-9_µ]*)|(\^\s*[+-]?\d{1,2}(?!\d))|([*/()])|(1)(?![\d.]))")
_WORD = re.compile(r"[A-Za-zµ][A-Za-z0-9_µ]*")
_REWRITE = (
    ("°C", "degC"),
    ("℃", "degC"),
    ("°F", "degF"),
    ("℉", "degF"),
    ("Ω", "ohm"),
    ("Ω", "ohm"),
    ("μ", "µ"),
    ("·", "*"),
    ("⋅", "*"),
    ("²", "^2"),
    ("³", "^3"),
)
_FLUID_OUNCE = re.compile(r"\bfl\.? ?oz\b")
_OPEN_MAX = 8


@dataclass
class Parsed:
    """A unit text that was read: its library unit, and what the 2 pi check and the answer need."""

    text: str
    unit: Any
    symbols: tuple[str, ...]
    rpm: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def exponents(self) -> tuple[int, ...]:
        """Return the exponents of kg m s A K mol cd."""
        return tuple(self.unit.exponents)

    @property
    def affine(self) -> bool:
        """Say whether the unit has an offset (degC, degF)."""
        return self.unit.offset_num != 0

    @property
    def angle(self) -> bool:
        """Say whether the text names an angle, so that a rate in it counts radians."""
        return any(s in _ANGLES or s.endswith("rad") for s in self.symbols)


class _NotReadable(Exception):
    """The text is not one of this table either; the error of units-glue stands."""


def normalise(text: str) -> str:
    """Write the common signs such as °F, Ω, · and ² in the form that units-glue reads."""
    for sign, plain in _REWRITE:
        text = text.replace(sign, plain)
    return _FLUID_OUNCE.sub("fl_oz", text)


def _table_unit(symbol: str) -> tuple[Any, str] | None:
    """Return the unit of a symbol of the table, with or without a prefix, and its name in the table."""
    glue = load_library("units-glue")
    name, scale = symbol, Fraction(1)
    if symbol not in TABLE:
        for base, prefixes in PREFIXED.items():
            if symbol.endswith(base) and symbol[: -len(base)] in prefixes:
                name, scale = base, Fraction(10) ** glue.find_prefix(symbol[: -len(base)]).exponent
                break
        else:
            return None
    exponents, factor, pi = TABLE[name]
    factor *= scale
    value = float(factor) * math.pi**pi
    return glue.Unit(exponents, pi, factor.numerator, factor.denominator, 0, 1, value), name


class _Reader:
    """Read a unit text with the grammar of units-glue: * and / from left to right, ^ with an integer, ( ) and 1."""

    def __init__(self, text: str) -> None:
        """Split the text into tokens."""
        self.glue = load_library("units-glue")
        self.tokens: list[tuple[str, str]] = []
        self.names: list[str] = []
        self.at = self.depth = 0
        place, text = 0, text.rstrip()
        while place < len(text):
            match = _TOKEN.match(text, place)
            if match is None:
                raise _NotReadable
            kind = ("symbol", "power", "sign", "one")[(match.lastindex or 1) - 1]
            self.tokens.append((kind, match.group(match.lastindex or 1)))
            place = match.end()

    def next(self) -> tuple[str, str]:
        """Return the token at the present place, or an end mark."""
        return self.tokens[self.at] if self.at < len(self.tokens) else ("end", "")

    def read(self) -> tuple[Any, int]:
        """Read the whole text: the unit and the power of rpm in it."""
        out = self.product()
        if self.next()[0] != "end":
            raise _NotReadable
        return out

    def product(self) -> tuple[Any, int]:
        """Read factors with * and / between them."""
        unit, rpm = self.power()
        while self.next() in (("sign", "*"), ("sign", "/")):
            times = self.next()[1] == "*"
            self.at += 1
            other, more = self.power()
            unit = self.glue.product(unit, other) if times else self.glue.quotient(unit, other)
            rpm += more if times else -more
        return unit, rpm

    def power(self) -> tuple[Any, int]:
        """Read a symbol, 1 or a group, with an exponent when there is one."""
        kind, word = self.next()
        self.at += 1
        if kind == "symbol":
            unit, rpm = self.symbol(word), int(word == "rpm")
        elif kind == "one":
            unit, rpm = self.glue.parse_unit("1"), 0
        elif (kind, word) == ("sign", "(") and self.depth < _OPEN_MAX:
            self.depth += 1
            unit, rpm = self.product()
            if self.next() != ("sign", ")"):
                raise _NotReadable
            self.at += 1
            self.depth -= 1
        else:
            raise _NotReadable
        if self.next()[0] == "power":
            exponent = int(self.next()[1][1:])
            self.at += 1
            unit, rpm = self.glue.power(unit, exponent), rpm * exponent
        return unit, rpm

    def symbol(self, word: str) -> Any:
        """Return the unit of one symbol: units-glue first, then the table."""
        try:
            return self.glue.parse_unit(word)
        except self.glue.UnitsGlueError:
            found = _table_unit(word)
        if found is None:
            if word in AMBIGUOUS:
                raise ToolError("AmbiguousUnitError", AMBIGUOUS[word]) from None
            raise _NotReadable
        self.names.append(found[1])
        return found[0]


def parse(text: str, where: str) -> Parsed:
    """Read a unit text with units-glue, then with the table; an error names the input `where`."""
    glue = load_library("units-glue")
    plain = normalise(text)
    symbols = tuple(_WORD.findall(plain))
    try:
        return Parsed(plain, glue.parse_unit(plain), symbols)
    except glue.UnitsGlueError as exc:
        first = exc
    try:
        reader = _Reader(plain)
        unit, rpm = reader.read()
    except ToolError as exc:
        raise ToolError(exc.error, f"{exc.message}: {text}", field=where) from first
    except _NotReadable:
        raise ToolError(type(first).__name__, f"{where} is not a known unit: {text}", field=where) from first
    except glue.UnitsGlueError as exc:
        if any(s in ("degC", "degF") for s in symbols):
            raise ToolError(
                "AffineInCompoundError",
                "degC and degF cannot be a part of a larger unit; for a temperature difference write K, "
                f"delta_degC or delta_degF: {text}",
                field=where,
            ) from exc
        raise ToolError(
            type(exc).__name__, f"{where} is a unit that is too large or too small: {text}", field=where
        ) from exc
    notes = [NOTES[name] for name in dict.fromkeys(reader.names) if name in NOTES]
    return Parsed(plain, unit, symbols, rpm, notes)


RPM_COUNT_NOTE = "rpm is read as turns per minute, 1 rpm = 1/60 Hz; the angular rate is 1 rpm = 2 pi/60 rad/s."
RPM_ANGLE_NOTE = "rpm is read as an angular rate, 1 rpm = 2 pi/60 rad/s; as a frequency 1 rpm = 1/60 Hz."
RADIAN_NOTE = (
    "a radian counts as 1 here, so 1 rad/s gives 1 Hz; the frequency of a turning body is rad/s divided by 2 pi."
)


def relate(a: Parsed, b: Parsed, where: str) -> tuple[Any, Any, list[str]]:
    """Return the units to use for a and b together, with notes. No factor of 2 pi is lost or added in silence.

    An rpm on one side only is an angular rate when the other side names an angle, and a number of turns when rpm
    stands alone against a frequency. Each other mix with rpm is refused.
    """
    notes = list(dict.fromkeys(a.notes + b.notes))
    if a.rpm == b.rpm:
        if a.angle != b.angle and any(s.endswith("Hz") for s in a.symbols + b.symbols):
            notes.append(RADIAN_NOTE)
        return a.unit, b.unit, notes
    if a.exponents != b.exponents:
        return a.unit, b.unit, notes  # the caller gives the error of the dimensions
    low, high = (a, b) if a.rpm == 0 else (b, a)
    if low.rpm == 0 and low.angle:
        return a.unit, b.unit, [*notes, RPM_ANGLE_NOTE]
    if low.rpm == 0 and high.symbols == ("rpm",) and high.exponents == _RATE:
        turns = load_library("units-glue").parse_unit("1/min")
        pair = (a.unit, turns) if low is a else (turns, b.unit)
        return *pair, [*notes, RPM_COUNT_NOTE]
    raise ToolError(
        "AmbiguousUnitError",
        "rpm can mean turns or radians here: write rad/s for an angular rate, or 1/min or Hz for turns",
        field=where,
    )


def convert(number: float, a: Parsed, b: Parsed, where: str) -> tuple[float, list[str]]:
    """Convert a number from a to b with units-glue. Its text form applies the offset of degC and degF."""
    glue = load_library("units-glue")
    first, second, notes = relate(a, b, where)
    if a.affine or b.affine:
        return glue.convert_text(number, a.text, b.text), notes
    return glue.convert(number, first, second), notes
