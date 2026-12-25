# Copyright (c) 2026 Kevin J. Rice
import enum
from array import array
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TypeAlias

__version__: str
__all__ = [
    "AcousticsError",
    "Band",
    "DecayRange",
    "InvalidInputError",
    "LibraryNotFoundError",
    "NoValueError",
    "NullPointerError",
    "PanicError",
    "UnknownError",
    "a_weighting",
    "a_weighting_f32",
    "absorption_area",
    "absorption_area_f32",
    "air_density",
    "air_density_f32",
    "allowed_duration",
    "allowed_duration_f32",
    "amplitude_ratio_from_db",
    "amplitude_ratio_from_db_f32",
    "band_edges",
    "band_edges_f32",
    "band_filter",
    "band_filter_f32",
    "band_index",
    "band_index_f32",
    "c_weighting",
    "c_weighting_f32",
    "centre_time",
    "centre_time_f32",
    "characteristic_impedance_air",
    "characteristic_impedance_air_f32",
    "clarity",
    "clarity_f32",
    "critical_distance",
    "critical_distance_f32",
    "critical_frequency",
    "critical_frequency_f32",
    "daily_exposure_level",
    "daily_exposure_level_f32",
    "db_difference",
    "db_difference_f32",
    "db_from_amplitude_ratio",
    "db_from_amplitude_ratio_f32",
    "db_from_power_ratio",
    "db_from_power_ratio_f32",
    "db_mean",
    "db_mean_f32",
    "db_sum",
    "db_sum_f32",
    "decay_time",
    "decay_time_between",
    "decay_time_between_f32",
    "decay_time_f32",
    "definition",
    "definition_f32",
    "direct_reverberant_level",
    "direct_reverberant_level_f32",
    "dose_to_twa",
    "dose_to_twa_f32",
    "equivalent_level",
    "equivalent_level_f32",
    "exact_centre_frequency",
    "exact_centre_frequency_f32",
    "exceedance_level",
    "exceedance_level_f32",
    "exponential_mean_squares",
    "exponential_mean_squares_f32",
    "exposure_level",
    "exposure_level_f32",
    "exposure_level_from_leq",
    "exposure_level_from_leq_f32",
    "eyring_mean_coefficient",
    "eyring_mean_coefficient_f32",
    "eyring_reverberation_time",
    "eyring_reverberation_time_f32",
    "fitzroy_reverberation_time",
    "fitzroy_reverberation_time_f32",
    "frequency_weighting",
    "frequency_weighting_f32",
    "heat_capacity_ratio_humid_air",
    "heat_capacity_ratio_humid_air_f32",
    "humid_air_density",
    "humid_air_density_f32",
    "mass_law_diffuse",
    "mass_law_diffuse_f32",
    "mass_law_normal",
    "mass_law_normal_f32",
    "max_time_weighted_level",
    "max_time_weighted_level_f32",
    "mean_absorption_coefficient",
    "mean_absorption_coefficient_f32",
    "mean_free_path",
    "mean_free_path_f32",
    "millington_reverberation_time",
    "millington_reverberation_time_f32",
    "modal_density",
    "modal_density_f32",
    "mode_count",
    "mode_count_f32",
    "molar_mass_humid_air",
    "molar_mass_humid_air_f32",
    "noise_dose",
    "noise_dose_f32",
    "peak_level",
    "peak_level_f32",
    "power_ratio_from_db",
    "power_ratio_from_db_f32",
    "rectangular_mode_frequency",
    "rectangular_mode_frequency_f32",
    "room_constant",
    "room_constant_f32",
    "sabine_absorption_area",
    "sabine_absorption_area_f32",
    "sabine_reverberation_time",
    "sabine_reverberation_time_f32",
    "schroeder_decay",
    "schroeder_decay_f32",
    "schroeder_frequency",
    "schroeder_frequency_f32",
    "sos_filter",
    "sos_filter_f32",
    "sos_response_db",
    "sos_response_db_f32",
    "speed_of_sound_air",
    "speed_of_sound_air_f32",
    "speed_of_sound_humid_air",
    "speed_of_sound_humid_air_f32",
    "wavelength",
    "wavelength_f32",
    "weighted_band_levels",
    "weighted_band_levels_f32",
    "weighted_total_level",
    "weighted_total_level_f32",
    "weighting_filter",
    "weighting_filter_f32",
]

class LibraryNotFoundError(OSError): ...

class AcousticsError(Exception):
    status: int
    kind: int
    kind_name: str
    name: str
    reason: str
    position: int | None
    expected: int | None
    found: int | None
    index: int | None
    expected_value: float | None
    found_value: float | None
    def __init__(self, status: int, detail: object) -> None: ...

class InvalidInputError(AcousticsError, ValueError): ...
class NoValueError(AcousticsError, ArithmeticError): ...
class NullPointerError(AcousticsError, ValueError): ...
class PanicError(AcousticsError, RuntimeError): ...
class UnknownError(AcousticsError): ...

@dataclass(frozen=True, slots=True)
class Band:
    lower: float
    centre: float
    upper: float

class DecayRange(enum.IntEnum):
    EARLY_DECAY = 0
    T20 = 1
    T30 = 2

def db_from_power_ratio(ratio: float) -> float: ...
def db_from_power_ratio_f32(ratio: float) -> float: ...
def db_from_amplitude_ratio(ratio: float) -> float: ...
def db_from_amplitude_ratio_f32(ratio: float) -> float: ...
def power_ratio_from_db(level: float) -> float: ...
def power_ratio_from_db_f32(level: float) -> float: ...
def amplitude_ratio_from_db(level: float) -> float: ...
def amplitude_ratio_from_db_f32(level: float) -> float: ...
def db_sum(levels: Sequence[float]) -> float: ...
def db_sum_f32(levels: Sequence[float]) -> float: ...
def db_mean(levels: Sequence[float]) -> float: ...
def db_mean_f32(levels: Sequence[float]) -> float: ...
def db_difference(total: float, background: float) -> float: ...
def db_difference_f32(total: float, background: float) -> float: ...
def speed_of_sound_air(temperature: float) -> float: ...
def speed_of_sound_air_f32(temperature: float) -> float: ...
def air_density(temperature: float, pressure: float) -> float: ...
def air_density_f32(temperature: float, pressure: float) -> float: ...
def characteristic_impedance_air(temperature: float, pressure: float) -> float: ...
def characteristic_impedance_air_f32(temperature: float, pressure: float) -> float: ...
def wavelength(speed: float, frequency: float) -> float: ...
def wavelength_f32(speed: float, frequency: float) -> float: ...
def exact_centre_frequency(fraction: int, index: int) -> float: ...
def exact_centre_frequency_f32(fraction: int, index: int) -> float: ...
def band_edges(fraction: int, index: int) -> Band: ...
def band_edges_f32(fraction: int, index: int) -> Band: ...
def band_index(fraction: int, frequency: float) -> int: ...
def band_index_f32(fraction: int, frequency: float) -> int: ...
def equivalent_level(pressures: Sequence[float], reference: float) -> float: ...
def equivalent_level_f32(pressures: Sequence[float], reference: float) -> float: ...
def exposure_level(pressures: Sequence[float], sample_rate: float, reference: float) -> float: ...
def exposure_level_f32(
    pressures: Sequence[float],
    sample_rate: float,
    reference: float,
) -> float: ...
def exposure_level_from_leq(leq: float, duration: float) -> float: ...
def exposure_level_from_leq_f32(leq: float, duration: float) -> float: ...
def exceedance_level(levels: Sequence[float], percent: float) -> float: ...
def exceedance_level_f32(levels: Sequence[float], percent: float) -> float: ...
def schroeder_decay(impulse: Sequence[float], out: array[float]) -> array[float]: ...
def schroeder_decay_f32(impulse: Sequence[float], out: array[float]) -> array[float]: ...
def decay_time(
    impulse: Sequence[float],
    sample_rate: float,
    range: int,
    scratch: array[float],
) -> float: ...
def decay_time_f32(
    impulse: Sequence[float],
    sample_rate: float,
    range: int,
    scratch: array[float],
) -> float: ...
def decay_time_between(
    impulse: Sequence[float],
    sample_rate: float,
    start_db: float,
    end_db: float,
    scratch: array[float],
) -> float: ...
def decay_time_between_f32(
    impulse: Sequence[float],
    sample_rate: float,
    start_db: float,
    end_db: float,
    scratch: array[float],
) -> float: ...
def clarity(impulse: Sequence[float], sample_rate: float, early_time: float) -> float: ...
def clarity_f32(impulse: Sequence[float], sample_rate: float, early_time: float) -> float: ...
def definition(impulse: Sequence[float], sample_rate: float, early_time: float) -> float: ...
def definition_f32(impulse: Sequence[float], sample_rate: float, early_time: float) -> float: ...
def centre_time(impulse: Sequence[float], sample_rate: float) -> float: ...
def centre_time_f32(impulse: Sequence[float], sample_rate: float) -> float: ...
def molar_mass_humid_air(vapour_fraction: float) -> float: ...
def molar_mass_humid_air_f32(vapour_fraction: float) -> float: ...
def heat_capacity_ratio_humid_air(vapour_fraction: float) -> float: ...
def heat_capacity_ratio_humid_air_f32(vapour_fraction: float) -> float: ...
def speed_of_sound_humid_air(temperature: float, vapour_fraction: float) -> float: ...
def speed_of_sound_humid_air_f32(temperature: float, vapour_fraction: float) -> float: ...
def humid_air_density(temperature: float, pressure: float, vapour_fraction: float) -> float: ...
def humid_air_density_f32(temperature: float, pressure: float, vapour_fraction: float) -> float: ...
def band_filter(
    fraction: int,
    index: int,
    order: int,
    sample_rate: float,
    sos: array[float],
) -> int: ...
def band_filter_f32(
    fraction: int,
    index: int,
    order: int,
    sample_rate: float,
    sos: array[float],
) -> int: ...
def exponential_mean_squares(
    pressures: Sequence[float],
    sample_rate: float,
    time_constant: float,
    out: array[float],
) -> array[float]: ...
def exponential_mean_squares_f32(
    pressures: Sequence[float],
    sample_rate: float,
    time_constant: float,
    out: array[float],
) -> array[float]: ...
def max_time_weighted_level(
    pressures: Sequence[float],
    sample_rate: float,
    time_constant: float,
    reference: float,
) -> float: ...
def max_time_weighted_level_f32(
    pressures: Sequence[float],
    sample_rate: float,
    time_constant: float,
    reference: float,
) -> float: ...
def peak_level(pressures: Sequence[float], reference: float) -> float: ...
def peak_level_f32(pressures: Sequence[float], reference: float) -> float: ...
def daily_exposure_level(
    levels: Sequence[float],
    durations: Sequence[float],
    reference_duration: float,
) -> float: ...
def daily_exposure_level_f32(
    levels: Sequence[float],
    durations: Sequence[float],
    reference_duration: float,
) -> float: ...
def noise_dose(
    levels: Sequence[float],
    durations: Sequence[float],
    criterion_level: float,
    criterion_duration: float,
    exchange_rate: float,
    threshold: float,
) -> float: ...
def noise_dose_f32(
    levels: Sequence[float],
    durations: Sequence[float],
    criterion_level: float,
    criterion_duration: float,
    exchange_rate: float,
    threshold: float,
) -> float: ...
def allowed_duration(
    level: float,
    criterion_level: float,
    criterion_duration: float,
    exchange_rate: float,
) -> float: ...
def allowed_duration_f32(
    level: float,
    criterion_level: float,
    criterion_duration: float,
    exchange_rate: float,
) -> float: ...
def dose_to_twa(dose: float, criterion_level: float, exchange_rate: float) -> float: ...
def dose_to_twa_f32(dose: float, criterion_level: float, exchange_rate: float) -> float: ...

F: TypeAlias = float
V: TypeAlias = Sequence[F]
B: TypeAlias = array[F]

def mass_law_normal(surface_mass: F, frequency: F, impedance: F) -> F: ...
def mass_law_normal_f32(surface_mass: F, frequency: F, impedance: F) -> F: ...
def mass_law_diffuse(surface_mass: F, frequency: F, impedance: F, limit_angle: F) -> F: ...
def mass_law_diffuse_f32(surface_mass: F, frequency: F, impedance: F, limit_angle: F) -> F: ...
def critical_frequency(
    speed: F,
    thickness: F,
    young_modulus: F,
    density: F,
    poisson_ratio: F,
) -> F: ...
def critical_frequency_f32(
    speed: F,
    thickness: F,
    young_modulus: F,
    density: F,
    poisson_ratio: F,
) -> F: ...
def absorption_area(areas: V, coefficients: V) -> F: ...
def absorption_area_f32(areas: V, coefficients: V) -> F: ...
def mean_absorption_coefficient(areas: V, coefficients: V) -> F: ...
def mean_absorption_coefficient_f32(areas: V, coefficients: V) -> F: ...
def sabine_reverberation_time(volume: F, absorption_area: F, speed: F, attenuation: F) -> F: ...
def sabine_reverberation_time_f32(volume: F, absorption_area: F, speed: F, attenuation: F) -> F: ...
def eyring_reverberation_time(
    volume: F,
    surface_area: F,
    mean_coefficient: F,
    speed: F,
    attenuation: F,
) -> F: ...
def eyring_reverberation_time_f32(
    volume: F,
    surface_area: F,
    mean_coefficient: F,
    speed: F,
    attenuation: F,
) -> F: ...
def sabine_absorption_area(volume: F, reverberation_time: F, speed: F, attenuation: F) -> F: ...
def sabine_absorption_area_f32(volume: F, reverberation_time: F, speed: F, attenuation: F) -> F: ...
def eyring_mean_coefficient(
    volume: F,
    surface_area: F,
    reverberation_time: F,
    speed: F,
    attenuation: F,
) -> F: ...
def eyring_mean_coefficient_f32(
    volume: F,
    surface_area: F,
    reverberation_time: F,
    speed: F,
    attenuation: F,
) -> F: ...
def millington_reverberation_time(
    volume: F,
    areas: V,
    coefficients: V,
    speed: F,
    attenuation: F,
) -> F: ...
def millington_reverberation_time_f32(
    volume: F,
    areas: V,
    coefficients: V,
    speed: F,
    attenuation: F,
) -> F: ...
def room_constant(absorption_area: F, mean_coefficient: F) -> F: ...
def room_constant_f32(absorption_area: F, mean_coefficient: F) -> F: ...
def critical_distance(directivity: F, room_constant: F) -> F: ...
def critical_distance_f32(directivity: F, room_constant: F) -> F: ...
def direct_reverberant_level(
    power_level: F,
    directivity: F,
    distance: F,
    room_constant: F,
) -> F: ...
def direct_reverberant_level_f32(
    power_level: F,
    directivity: F,
    distance: F,
    room_constant: F,
) -> F: ...
def schroeder_frequency(reverberation_time: F, volume: F, speed: F) -> F: ...
def schroeder_frequency_f32(reverberation_time: F, volume: F, speed: F) -> F: ...
def rectangular_mode_frequency(lengths: V, orders: Sequence[int], speed: F) -> F: ...
def rectangular_mode_frequency_f32(lengths: V, orders: Sequence[int], speed: F) -> F: ...
def mode_count(volume: F, area: F, edge_length: F, frequency: F, speed: F) -> F: ...
def mode_count_f32(volume: F, area: F, edge_length: F, frequency: F, speed: F) -> F: ...
def modal_density(volume: F, area: F, edge_length: F, frequency: F, speed: F) -> F: ...
def modal_density_f32(volume: F, area: F, edge_length: F, frequency: F, speed: F) -> F: ...
def mean_free_path(volume: F, area: F) -> F: ...
def mean_free_path_f32(volume: F, area: F) -> F: ...
def fitzroy_reverberation_time(volume: F, areas: V, coefficients: V, speed: F) -> F: ...
def fitzroy_reverberation_time_f32(volume: F, areas: V, coefficients: V, speed: F) -> F: ...
def a_weighting(frequency: F) -> F: ...
def a_weighting_f32(frequency: F) -> F: ...
def c_weighting(frequency: F) -> F: ...
def c_weighting_f32(frequency: F) -> F: ...
def frequency_weighting(weighting: int, frequency: F) -> F: ...
def frequency_weighting_f32(weighting: int, frequency: F) -> F: ...
def weighting_filter(weighting: int, sample_rate: F, sos: B) -> int: ...
def weighting_filter_f32(weighting: int, sample_rate: F, sos: B) -> int: ...
def sos_response_db(sos: V, frequency: F, sample_rate: F) -> F: ...
def sos_response_db_f32(sos: V, frequency: F, sample_rate: F) -> F: ...
def sos_filter(sos: V, state: B, input: V, out: B) -> B: ...
def sos_filter_f32(sos: V, state: B, input: V, out: B) -> B: ...
def weighted_band_levels(
    weighting: int,
    fraction: int,
    first_index: int,
    band_levels: V,
    out: B,
) -> B: ...
def weighted_band_levels_f32(
    weighting: int,
    fraction: int,
    first_index: int,
    band_levels: V,
    out: B,
) -> B: ...
def weighted_total_level(weighting: int, fraction: int, first_index: int, band_levels: V) -> F: ...
def weighted_total_level_f32(
    weighting: int,
    fraction: int,
    first_index: int,
    band_levels: V,
) -> F: ...
