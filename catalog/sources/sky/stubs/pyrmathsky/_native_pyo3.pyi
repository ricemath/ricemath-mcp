# Copyright (c) 2026 Kevin J. Rice

from collections.abc import Callable
from typing import TypeAlias

class SkyError(Exception):
    code: int
    kind: int
    kind_name: str
    position: int
    field: str
    reason: str

class InvalidInputError(SkyError, ValueError):
    status: int

class NoValueError(SkyError, ArithmeticError):
    status: int

class NoConvergenceError(SkyError, ArithmeticError):
    status: int

class _BodyState:
    right_ascension: float
    declination: float
    standard_altitude: float

_DayEvents: TypeAlias = tuple[float | None, float | None, float | None]

# Source module time.
def calendar_date(jd: float) -> tuple[int, int, float]: ...
def delta_t(year: float) -> float: ...
def tt_from_ut1(jd_ut1: float, delta_t: float) -> float: ...
def ut1_from_tt(jd_tt: float, delta_t: float) -> float: ...
def julian_day(year: int, month: int, day: float) -> float: ...

# Source module frames.
def mean_obliquity(jd_tt: float) -> float: ...
def nutation(jd_tt: float) -> tuple[float, float]: ...
def ecliptic_to_equatorial(
    longitude: float,
    latitude: float,
    obliquity: float,
) -> tuple[float, float]: ...
def equatorial_to_horizontal(
    hour_angle: float,
    declination: float,
    latitude: float,
) -> tuple[float, float]: ...
def greenwich_mean_sidereal_time(jd_ut1: float) -> float: ...
def greenwich_apparent_sidereal_time(jd_ut1: float, jd_tt: float) -> float: ...
def angular_separation(ra1: float, dec1: float, ra2: float, dec2: float) -> float: ...

# Source modules sun, moon and parallax.
def sun_position(jd_tt: float) -> tuple[float, float, float, float, float]: ...
def moon_position(jd_tt: float) -> tuple[float, float, float, float, float, float, float]: ...
def geocentric_observer(latitude: float, height_m: float) -> tuple[float, float]: ...
def topocentric_equatorial(
    right_ascension: float,
    declination: float,
    distance_km: float,
    latitude: float,
    height_m: float,
    local_sidereal_time: float,
) -> tuple[float, float]: ...

# Source module refraction.
def refraction_from_apparent(
    altitude: float,
    pressure_hpa: float,
    temperature_c: float,
) -> float: ...
def refraction_from_true(altitude: float, pressure_hpa: float, temperature_c: float) -> float: ...

# Source modules illumination and phases.
def phase_angle(elongation: float, sun_distance_km: float, moon_distance_km: float) -> float: ...
def illuminated_fraction(phase_angle: float) -> float: ...
def bright_limb_angle(
    sun_right_ascension: float,
    sun_declination: float,
    moon_right_ascension: float,
    moon_declination: float,
) -> float: ...
def moon_illumination(jd_tt: float) -> tuple[float, float, float]: ...
def next_moon_quarter(jd_tt: float) -> tuple[int, float]: ...

# Source modules sun_events, moon_events and riseset.
def sun_rise_set(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
) -> _DayEvents: ...
def moon_rise_set(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
) -> _DayEvents: ...
def twilight(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
    kind: int,
) -> _DayEvents: ...
def rise_transit_set(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
    body: Callable[[float], _BodyState],
) -> _DayEvents: ...
