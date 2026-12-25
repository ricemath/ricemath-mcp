# Copyright (c) 2026 Kevin J. Rice
from collections.abc import Sequence
from dataclasses import dataclass

from ._errors import ErrorKind as ErrorKind
from ._errors import InvalidInputError as InvalidInputError
from ._errors import NoValueError as NoValueError
from ._errors import NullPointerError as NullPointerError
from ._errors import PanicError as PanicError
from ._errors import ParaxialError as ParaxialError
from ._errors import UnknownError as UnknownError
from ._library import LibraryNotFoundError as LibraryNotFoundError

# The functions come from pyrmathparaxial._native_pyo3 when it is present, else from the ctypes
# layer; both have the signatures below.

__version__: str
__all__ = []

@dataclass(frozen=True)
class RayMatrix:
    a: float
    b: float
    c: float
    d: float

@dataclass(frozen=True)
class Ray:
    height: float
    slope: float

@dataclass(frozen=True)
class Complex:
    re: float
    im: float

@dataclass(frozen=True)
class Waist:
    radius: float
    position: float

@dataclass(frozen=True)
class Image:
    distance: float
    magnification: float

@dataclass(frozen=True)
class CardinalPoints:
    power: float
    front_focal_point: float
    back_focal_point: float
    front_principal_point: float
    back_principal_point: float
    front_nodal_point: float
    back_nodal_point: float

@dataclass(frozen=True)
class SeidelSums:
    spherical: float
    coma: float
    astigmatism: float
    petzval: float
    distortion: float

def propagation(distance: float) -> RayMatrix: ...

propagation_f32 = propagation

def thin_lens(focal_length: float) -> RayMatrix: ...

thin_lens_f32 = thin_lens

def curved_mirror(curvature: float) -> RayMatrix: ...

curved_mirror_f32 = curved_mirror

def curved_interface(curvature: float, index_before: float, index_after: float) -> RayMatrix: ...

curved_interface_f32 = curved_interface

def compose(second: RayMatrix, first: RayMatrix) -> RayMatrix: ...

compose_f32 = compose

def trace_ray(m: RayMatrix, ray: Ray) -> Ray: ...

trace_ray_f32 = trace_ray

def determinant(m: RayMatrix) -> float: ...

determinant_f32 = determinant

def rayleigh_range(waist_radius: float, wavelength: float, index: float) -> float: ...

rayleigh_range_f32 = rayleigh_range

def beam_radius(waist_radius: float, rayleigh_range: float, z: float) -> float: ...

beam_radius_f32 = beam_radius

def wavefront_curvature(rayleigh_range: float, z: float) -> float: ...

wavefront_curvature_f32 = wavefront_curvature

def gouy_phase(rayleigh_range: float, z: float) -> float: ...

gouy_phase_f32 = gouy_phase

def divergence_half_angle(waist_radius: float, wavelength: float, index: float) -> float: ...

divergence_half_angle_f32 = divergence_half_angle

def waist_from_beam(
    beam_radius: float,
    curvature: float,
    wavelength: float,
    index: float,
) -> Waist: ...

waist_from_beam_f32 = waist_from_beam

def transform_q(m: RayMatrix, q: Complex) -> Complex: ...

transform_q_f32 = transform_q

def waist_after_system(
    m: RayMatrix,
    waist: Waist,
    wavelength: float,
    index_in: float,
    index_out: float,
) -> Waist: ...

waist_after_system_f32 = waist_after_system

def g_parameter(length: float, curvature: float) -> float: ...

g_parameter_f32 = g_parameter

def cavity_waist(
    length: float,
    curvature_1: float,
    curvature_2: float,
    wavelength: float,
) -> Waist: ...

cavity_waist_f32 = cavity_waist

def gouy_phase_one_pass(length: float, curvature_1: float, curvature_2: float) -> float: ...

gouy_phase_one_pass_f32 = gouy_phase_one_pass

def thick_lens_matrix(
    curvature_1: float,
    curvature_2: float,
    thickness: float,
    lens_index: float,
    medium_index: float,
) -> RayMatrix: ...

thick_lens_matrix_f32 = thick_lens_matrix

def thick_lens_focal_length(
    curvature_1: float,
    curvature_2: float,
    thickness: float,
    lens_index: float,
    medium_index: float,
) -> float: ...

thick_lens_focal_length_f32 = thick_lens_focal_length

def thin_lens_image(focal_length: float, object_distance: float) -> Image: ...

thin_lens_image_f32 = thin_lens_image

def cardinal_points(m: RayMatrix, index_in: float, index_out: float) -> CardinalPoints: ...

cardinal_points_f32 = cardinal_points

def surface_seidel(
    curvature: float,
    index_before: float,
    index_after: float,
    marginal: Ray,
    chief: Ray,
) -> SeidelSums: ...

surface_seidel_f32 = surface_seidel

def grin_medium(length: float, gradient: float) -> RayMatrix: ...

grin_medium_f32 = grin_medium

def real_refract(curvature: float, index_before: float, index_after: float, ray: Ray) -> Ray: ...

real_refract_f32 = real_refract

def real_transfer(distance: float, ray: Ray) -> Ray: ...

real_transfer_f32 = real_transfer

def abbe_number(index_d: float, index_f: float, index_c: float) -> float: ...

abbe_number_f32 = abbe_number

def partial_dispersion(
    index_short: float,
    index_long: float,
    index_f: float,
    index_c: float,
) -> float: ...

partial_dispersion_f32 = partial_dispersion

def axial_colour(focal_length: float, abbe: float) -> float: ...

axial_colour_f32 = axial_colour

def secondary_spectrum(
    focal_length: float,
    partial_1: float,
    abbe_1: float,
    partial_2: float,
    abbe_2: float,
) -> float: ...

secondary_spectrum_f32 = secondary_spectrum

def stop_shift_seidel(sums: SeidelSums, e: float) -> SeidelSums: ...

stop_shift_seidel_f32 = stop_shift_seidel

def thin_lens_seidel(
    power: float,
    lens_index: float,
    shape: float,
    position: float,
    height: float,
    lagrange: float,
) -> SeidelSums: ...

thin_lens_seidel_f32 = thin_lens_seidel

def best_form_shape(lens_index: float, position: float) -> float: ...

best_form_shape_f32 = best_form_shape

def mode_overlap(q1: Complex, q2: Complex) -> float: ...

mode_overlap_f32 = mode_overlap

def system_image(m: RayMatrix, object_distance: float) -> Image: ...

system_image_f32 = system_image

def matrix_from_cardinal(
    power: float,
    front_principal_point: float,
    back_principal_point: float,
    index_in: float,
    index_out: float,
) -> RayMatrix: ...

matrix_from_cardinal_f32 = matrix_from_cardinal

def round_trip_stability(m: RayMatrix) -> float: ...

round_trip_stability_f32 = round_trip_stability

def round_trip_q(m: RayMatrix) -> Complex: ...

round_trip_q_f32 = round_trip_q

def round_trip_gouy(m: RayMatrix) -> float: ...

round_trip_gouy_f32 = round_trip_gouy

def mirror_spot_radii(
    length: float,
    curvature_1: float,
    curvature_2: float,
    wavelength: float,
) -> tuple[float, float]: ...

mirror_spot_radii_f32 = mirror_spot_radii

def mode_matching_distances(
    waist_in: float,
    waist_out: float,
    focal_length: float,
    wavelength: float,
    index: float,
) -> tuple[float, float]: ...

mode_matching_distances_f32 = mode_matching_distances

def system_matrix(elements: Sequence[RayMatrix]) -> RayMatrix: ...

system_matrix_f32 = system_matrix
