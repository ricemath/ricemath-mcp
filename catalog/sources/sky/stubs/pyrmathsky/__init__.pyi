# Copyright (c) 2026 Kevin J. Rice

from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum

from . import _events

__version__: str
BACKEND: str

class SkyError(Exception):
    code: int
    kind: int
    kind_name: str
    position: int
    field: str
    reason: str

class InvalidInputError(SkyError, ValueError): ...
class NoValueError(SkyError, ArithmeticError): ...
class NoConvergenceError(SkyError, ArithmeticError): ...
class LibraryNotFoundError(OSError): ...

@dataclass(frozen=True)
class CalendarDate:
    year: int
    month: int
    day: float

@dataclass(frozen=True)
class Nutation:
    longitude: float
    obliquity: float

@dataclass(frozen=True)
class Equatorial:
    right_ascension: float
    declination: float

@dataclass(frozen=True)
class Horizontal:
    azimuth: float
    altitude: float

def calendar_date(jd: float) -> CalendarDate: ...
def delta_t(year: float) -> float: ...
def tt_from_ut1(jd_ut1: float, delta_t: float) -> float: ...
def ut1_from_tt(jd_tt: float, delta_t: float) -> float: ...
def mean_obliquity(jd_tt: float) -> float: ...
def nutation(jd_tt: float) -> Nutation: ...
def ecliptic_to_equatorial(longitude: float, latitude: float, obliquity: float) -> Equatorial: ...
def equatorial_to_horizontal(
    hour_angle: float,
    declination: float,
    latitude: float,
) -> Horizontal: ...
def greenwich_mean_sidereal_time(jd_ut1: float) -> float: ...
def greenwich_apparent_sidereal_time(jd_ut1: float, jd_tt: float) -> float: ...
def angular_separation(ra1: float, dec1: float, ra2: float, dec2: float) -> float: ...
def julian_day(year: int, month: int, day: float) -> float: ...

class Quarter(IntEnum):
    NEW = 0
    FIRST_QUARTER = 1
    FULL = 2
    LAST_QUARTER = 3

class Twilight(IntEnum):
    CIVIL = 0
    NAUTICAL = 1
    ASTRONOMICAL = 2

@dataclass(frozen=True)
class SunPosition:
    true_longitude: float
    apparent_longitude: float
    distance: float
    right_ascension: float
    declination: float

@dataclass(frozen=True)
class MoonPosition:
    longitude: float
    latitude: float
    distance: float
    parallax: float
    apparent_longitude: float
    right_ascension: float
    declination: float

@dataclass(frozen=True)
class ObserverPosition:
    rho_sin: float
    rho_cos: float

@dataclass(frozen=True)
class MoonIllumination:
    elongation: float
    phase_angle: float
    illuminated_fraction: float

@dataclass(frozen=True)
class MoonQuarter:
    quarter: Quarter
    jd_tt: float

class BodyState(_events.BodyState): ...
class DayEvents(_events.DayEvents): ...

def sun_position(jd_tt: float) -> SunPosition: ...
def moon_position(jd_tt: float) -> MoonPosition: ...
def geocentric_observer(latitude: float, height_m: float) -> ObserverPosition: ...
def topocentric_equatorial(
    right_ascension: float,
    declination: float,
    distance_km: float,
    latitude: float,
    height_m: float,
    local_sidereal_time: float,
) -> Equatorial: ...
def refraction_from_apparent(
    altitude: float,
    pressure_hpa: float,
    temperature_c: float,
) -> float: ...
def refraction_from_true(altitude: float, pressure_hpa: float, temperature_c: float) -> float: ...
def phase_angle(elongation: float, sun_distance_km: float, moon_distance_km: float) -> float: ...
def illuminated_fraction(phase_angle: float) -> float: ...
def bright_limb_angle(
    sun_right_ascension: float,
    sun_declination: float,
    moon_right_ascension: float,
    moon_declination: float,
) -> float: ...
def moon_illumination(jd_tt: float) -> MoonIllumination: ...
def next_moon_quarter(jd_tt: float) -> MoonQuarter: ...
def sun_rise_set(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
) -> DayEvents: ...
def moon_rise_set(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
) -> DayEvents: ...
def twilight(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
    kind: Twilight | int,
) -> DayEvents: ...
def rise_transit_set(
    jd_ut1_start: float,
    delta_t: float,
    latitude: float,
    longitude: float,
    body: Callable[[float], BodyState],
) -> DayEvents: ...
