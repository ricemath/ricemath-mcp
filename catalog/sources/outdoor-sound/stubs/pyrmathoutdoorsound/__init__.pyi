from collections.abc import Iterable
from typing import TypeAlias

_Point: TypeAlias = Iterable[float]

__version__: str
__all__ = [
    "InvalidInputError",
    "NoValueError",
    "OutdoorSoundError",
    "__version__",
    "a_weighted_level",
    "a_weighted_level_f32",
    "attenuation_coefficient",
    "attenuation_coefficient_f32",
    "barrier_attenuation",
    "barrier_attenuation_f32",
    "barrier_path_difference",
    "barrier_path_difference_f32",
    "delany_bazley_impedance",
    "delany_bazley_impedance_f32",
    "divergence_between",
    "divergence_between_f32",
    "finite_line_source_level",
    "finite_line_source_level_f32",
    "fresnel_number",
    "fresnel_number_f32",
    "ground_attenuation_alternative",
    "ground_attenuation_alternative_f32",
    "kurze_anderson_attenuation",
    "kurze_anderson_attenuation_f32",
    "line_source_level",
    "line_source_level_f32",
    "meteorological_correction",
    "meteorological_correction_f32",
    "molar_concentration_water_vapour",
    "molar_concentration_water_vapour_f32",
    "path_length_difference",
    "path_length_difference_f32",
    "plane_wave_reflection_coefficient",
    "plane_wave_reflection_coefficient_f32",
    "point_source_level",
    "point_source_level_f32",
    "ray_height",
    "ray_height_f32",
    "ray_radius_of_curvature",
    "ray_radius_of_curvature_f32",
    "receiver_level",
    "receiver_level_f32",
    "relaxation_frequency_nitrogen",
    "relaxation_frequency_nitrogen_f32",
    "relaxation_frequency_oxygen",
    "relaxation_frequency_oxygen_f32",
    "saturation_pressure_ratio",
    "saturation_pressure_ratio_f32",
    "shadow_zone_distance",
    "shadow_zone_distance_f32",
    "specular_cos_angle",
    "specular_cos_angle_f32",
    "two_ray_excess_attenuation",
    "two_ray_excess_attenuation_f32",
]

class OutdoorSoundError(Exception):
    kind: int
    kind_name: str
    name: str
    reason: str

class InvalidInputError(OutdoorSoundError, ValueError): ...
class NoValueError(OutdoorSoundError, ArithmeticError): ...

def a_weighted_level(band_levels: Iterable[float], a_corrections: Iterable[float]) -> float: ...
def a_weighted_level_f32(band_levels: Iterable[float], a_corrections: Iterable[float]) -> float: ...
def attenuation_coefficient(
    frequency: float, temperature: float, relative_humidity: float, pressure: float
) -> float: ...
def attenuation_coefficient_f32(
    frequency: float, temperature: float, relative_humidity: float, pressure: float
) -> float: ...
def barrier_attenuation(
    path_difference: float, wavelength: float, c2: float, c3: float, meteorological_factor: float
) -> float: ...
def barrier_attenuation_f32(
    path_difference: float, wavelength: float, c2: float, c3: float, meteorological_factor: float
) -> float: ...
def barrier_path_difference(source: _Point, edge: _Point, receiver: _Point) -> float: ...
def barrier_path_difference_f32(source: _Point, edge: _Point, receiver: _Point) -> float: ...
def delany_bazley_impedance(frequency: float, flow_resistivity: float) -> complex: ...
def delany_bazley_impedance_f32(frequency: float, flow_resistivity: float) -> complex: ...
def divergence_between(reference_distance: float, distance: float) -> float: ...
def divergence_between_f32(reference_distance: float, distance: float) -> float: ...
def finite_line_source_level(
    sound_power_level: float, distance: float, start: float, end: float
) -> float: ...
def finite_line_source_level_f32(
    sound_power_level: float, distance: float, start: float, end: float
) -> float: ...
def fresnel_number(path_difference: float, wavelength: float) -> float: ...
def fresnel_number_f32(path_difference: float, wavelength: float) -> float: ...
def ground_attenuation_alternative(mean_height: float, distance: float) -> float: ...
def ground_attenuation_alternative_f32(mean_height: float, distance: float) -> float: ...
def kurze_anderson_attenuation(fresnel_number: float) -> float: ...
def kurze_anderson_attenuation_f32(fresnel_number: float) -> float: ...
def line_source_level(sound_power_level: float, distance: float) -> float: ...
def line_source_level_f32(sound_power_level: float, distance: float) -> float: ...
def meteorological_correction(
    c0: float, source_height: float, receiver_height: float, distance: float
) -> float: ...
def meteorological_correction_f32(
    c0: float, source_height: float, receiver_height: float, distance: float
) -> float: ...
def molar_concentration_water_vapour(
    relative_humidity: float, temperature: float, pressure: float
) -> float: ...
def molar_concentration_water_vapour_f32(
    relative_humidity: float, temperature: float, pressure: float
) -> float: ...
def path_length_difference(
    source_height: float, receiver_height: float, distance: float
) -> float: ...
def path_length_difference_f32(
    source_height: float, receiver_height: float, distance: float
) -> float: ...
def plane_wave_reflection_coefficient(impedance: complex, cos_angle: float) -> complex: ...
def plane_wave_reflection_coefficient_f32(impedance: complex, cos_angle: float) -> complex: ...
def point_source_level(
    sound_power_level: float, directivity_factor: float, distance: float
) -> float: ...
def point_source_level_f32(
    sound_power_level: float, directivity_factor: float, distance: float
) -> float: ...
def ray_height(
    sound_speed: float, gradient: float, launch_angle: float, distance: float
) -> float: ...
def ray_height_f32(
    sound_speed: float, gradient: float, launch_angle: float, distance: float
) -> float: ...
def ray_radius_of_curvature(sound_speed: float, gradient: float, launch_angle: float) -> float: ...
def ray_radius_of_curvature_f32(
    sound_speed: float, gradient: float, launch_angle: float
) -> float: ...
def receiver_level(
    sound_power_level: float, directivity_correction: float, attenuations: Iterable[float]
) -> float: ...
def receiver_level_f32(
    sound_power_level: float, directivity_correction: float, attenuations: Iterable[float]
) -> float: ...
def relaxation_frequency_nitrogen(
    molar_concentration: float, temperature: float, pressure: float
) -> float: ...
def relaxation_frequency_nitrogen_f32(
    molar_concentration: float, temperature: float, pressure: float
) -> float: ...
def relaxation_frequency_oxygen(molar_concentration: float, pressure: float) -> float: ...
def relaxation_frequency_oxygen_f32(molar_concentration: float, pressure: float) -> float: ...
def saturation_pressure_ratio(temperature: float) -> float: ...
def saturation_pressure_ratio_f32(temperature: float) -> float: ...
def shadow_zone_distance(
    source_height: float, receiver_height: float, sound_speed: float, gradient: float
) -> float: ...
def shadow_zone_distance_f32(
    source_height: float, receiver_height: float, sound_speed: float, gradient: float
) -> float: ...
def specular_cos_angle(source_height: float, receiver_height: float, distance: float) -> float: ...
def specular_cos_angle_f32(
    source_height: float, receiver_height: float, distance: float
) -> float: ...
def two_ray_excess_attenuation(
    source_height: float,
    receiver_height: float,
    distance: float,
    wavenumber: float,
    reflection: complex,
) -> float: ...
def two_ray_excess_attenuation_f32(
    source_height: float,
    receiver_height: float,
    distance: float,
    wavenumber: float,
    reflection: complex,
) -> float: ...
