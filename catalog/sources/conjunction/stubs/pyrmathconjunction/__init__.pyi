# Copyright (c) 2026 Kevin J. Rice
# Types of the public names.

from dataclasses import dataclass
from enum import IntEnum
from types import ModuleType

# The compiled pyo3 module in use, or None when the ctypes layer is in use.
_compiled: ModuleType | None

__all__ = [
    "Approach",
    "ConjunctionError",
    "Cov3",
    "Encounter",
    "Frame",
    "InvalidInputError",
    "Kind",
    "LibraryNotFoundError",
    "NoConvergenceError",
    "NoValueError",
    "NullPointerError",
    "Pair",
    "PanicError",
    "PcMax",
    "Principal2",
    "State",
    "UnknownError",
    "Vec3",
    "__version__",
    "apsis_gap",
    "apsis_gap_f32",
    "closest_approach",
    "closest_approach_f32",
    "cov_inertial_to_rtn",
    "cov_inertial_to_rtn_f32",
    "cov_rtn_to_inertial",
    "cov_rtn_to_inertial_f32",
    "ellipsoid_duration",
    "ellipsoid_duration_f32",
    "ellipsoid_entry_exit",
    "ellipsoid_entry_exit_f32",
    "encounter_duration",
    "encounter_duration_f32",
    "encounter_frame",
    "encounter_frame_f32",
    "encounter_plane",
    "encounter_plane_f32",
    "encounter_plane_rtn",
    "encounter_plane_rtn_f32",
    "mahalanobis_2d",
    "mahalanobis_2d_f32",
    "miss_vector_rtn",
    "miss_vector_rtn_f32",
    "normal_centred",
    "normal_centred_f32",
    "normal_interval",
    "normal_interval_f32",
    "normal_quantile",
    "normal_quantile_f32",
    "normal_upper_quantile",
    "normal_upper_quantile_f32",
    "normal_upper_tail",
    "normal_upper_tail_f32",
    "pc_chan",
    "pc_chan_f32",
    "pc_dilution_scales",
    "pc_dilution_scales_f32",
    "pc_equal_area_square",
    "pc_equal_area_square_f32",
    "pc_foster",
    "pc_foster_f32",
    "pc_max_major_axis",
    "pc_max_major_axis_f32",
    "pc_max_orientation_scale",
    "pc_max_orientation_scale_f32",
    "pc_max_small_radius",
    "pc_max_small_radius_f32",
    "pc_orientation_bounds",
    "pc_orientation_bounds_f32",
    "pc_small_radius",
    "pc_small_radius_f32",
    "pc_small_radius_scaled",
    "pc_small_radius_scaled_f32",
    "principal_2d",
    "principal_2d_f32",
    "relative_state_rtn",
    "relative_state_rtn_f32",
    "rtn_frame",
    "rtn_frame_f32",
]
__version__: str

@dataclass(frozen=True)
class State:
    r: tuple[float, ...]
    v: tuple[float, ...]

@dataclass(frozen=True)
class Cov3:
    xx: float
    xy: float
    xz: float
    yy: float
    yz: float
    zz: float

@dataclass(frozen=True)
class Approach:
    t: float
    miss: float
    speed: float

@dataclass(frozen=True)
class Frame:
    x: tuple[float, ...]
    y: tuple[float, ...]
    z: tuple[float, ...]

@dataclass(frozen=True)
class Encounter:
    xm: float
    zm: float
    sxx: float
    sxz: float
    szz: float

@dataclass(frozen=True)
class Principal2:
    var_major: float
    var_minor: float
    angle: float

@dataclass(frozen=True)
class PcMax:
    pc: float
    k: float

@dataclass(frozen=True)
class Pair:
    lo: float
    hi: float

@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float

class Kind(IntEnum):
    INVALID_INPUT = 1
    NO_VALUE = 2
    NO_CONVERGENCE = 3
    NULL_POINTER = 4
    PANIC = 5
    UNKNOWN_ERROR = 6

class LibraryNotFoundError(OSError): ...

class ConjunctionError(Exception):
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

class InvalidInputError(ConjunctionError, ValueError): ...
class NoValueError(ConjunctionError, ArithmeticError): ...
class NoConvergenceError(ConjunctionError, ArithmeticError): ...
class NullPointerError(ConjunctionError, ValueError): ...
class PanicError(ConjunctionError, RuntimeError): ...
class UnknownError(ConjunctionError, RuntimeError): ...

def principal_2d(sxx: float, sxy: float, syy: float) -> Principal2: ...
def principal_2d_f32(sxx: float, sxy: float, syy: float) -> Principal2: ...
def mahalanobis_2d(e: Encounter) -> float: ...
def mahalanobis_2d_f32(e: Encounter) -> float: ...
def pc_small_radius(e: Encounter, r: float) -> float: ...
def pc_small_radius_f32(e: Encounter, r: float) -> float: ...
def pc_max_small_radius(e: Encounter, r: float) -> PcMax: ...
def pc_max_small_radius_f32(e: Encounter, r: float) -> PcMax: ...
def pc_orientation_bounds(e: Encounter, r: float) -> Pair: ...
def pc_orientation_bounds_f32(e: Encounter, r: float) -> Pair: ...
def pc_max_major_axis(e: Encounter, r: float) -> PcMax: ...
def pc_max_major_axis_f32(e: Encounter, r: float) -> PcMax: ...
def pc_max_orientation_scale(e: Encounter, r: float) -> PcMax: ...
def pc_max_orientation_scale_f32(e: Encounter, r: float) -> PcMax: ...
def pc_small_radius_scaled(e: Encounter, r: float, k: float) -> float: ...
def pc_small_radius_scaled_f32(e: Encounter, r: float, k: float) -> float: ...
def pc_dilution_scales(e: Encounter, r: float, threshold: float) -> Pair: ...
def pc_dilution_scales_f32(e: Encounter, r: float, threshold: float) -> Pair: ...
def pc_chan(e: Encounter, r: float) -> float: ...
def pc_chan_f32(e: Encounter, r: float) -> float: ...
def normal_interval(lo: float, hi: float) -> float: ...
def normal_interval_f32(lo: float, hi: float) -> float: ...
def normal_centred(centre: float, half: float) -> float: ...
def normal_centred_f32(centre: float, half: float) -> float: ...
def normal_upper_tail(x: float) -> float: ...
def normal_upper_tail_f32(x: float) -> float: ...
def normal_upper_quantile(q: float) -> float: ...
def normal_upper_quantile_f32(q: float) -> float: ...
def normal_quantile(p: float) -> float: ...
def normal_quantile_f32(p: float) -> float: ...
def pc_foster(e: Encounter, r: float) -> float: ...
def pc_foster_f32(e: Encounter, r: float) -> float: ...
def pc_equal_area_square(e: Encounter, r: float) -> float: ...
def pc_equal_area_square_f32(e: Encounter, r: float) -> float: ...
def apsis_gap(a1: float, e1: float, a2: float, e2: float) -> float: ...
def apsis_gap_f32(a1: float, e1: float, a2: float, e2: float) -> float: ...
def encounter_duration(miss: float, speed: float, d: float) -> float: ...
def encounter_duration_f32(miss: float, speed: float, d: float) -> float: ...
def ellipsoid_entry_exit(dr: Vec3, dv: Vec3, axes: Vec3) -> Pair: ...
def ellipsoid_entry_exit_f32(dr: Vec3, dv: Vec3, axes: Vec3) -> Pair: ...
def ellipsoid_duration(dr: Vec3, dv: Vec3, axes: Vec3) -> float: ...
def ellipsoid_duration_f32(dr: Vec3, dv: Vec3, axes: Vec3) -> float: ...
def closest_approach(s1: State, s2: State) -> Approach: ...
def closest_approach_f32(s1: State, s2: State) -> Approach: ...
def encounter_frame(s1: State, s2: State) -> Frame: ...
def encounter_frame_f32(s1: State, s2: State) -> Frame: ...
def rtn_frame(s: State) -> Frame: ...
def rtn_frame_f32(s: State) -> Frame: ...
def cov_rtn_to_inertial(s: State, c: Cov3) -> Cov3: ...
def cov_rtn_to_inertial_f32(s: State, c: Cov3) -> Cov3: ...
def cov_inertial_to_rtn(s: State, c: Cov3) -> Cov3: ...
def cov_inertial_to_rtn_f32(s: State, c: Cov3) -> Cov3: ...
def encounter_plane_rtn(s1: State, s2: State, c1_rtn: Cov3, c2_rtn: Cov3) -> Encounter: ...
def encounter_plane_rtn_f32(s1: State, s2: State, c1_rtn: Cov3, c2_rtn: Cov3) -> Encounter: ...
def relative_state_rtn(s1: State, s2: State) -> State: ...
def relative_state_rtn_f32(s1: State, s2: State) -> State: ...
def miss_vector_rtn(s1: State, s2: State) -> Vec3: ...
def miss_vector_rtn_f32(s1: State, s2: State) -> Vec3: ...
def encounter_plane(s1: State, s2: State, c1: Cov3, c2: Cov3) -> Encounter: ...
def encounter_plane_f32(s1: State, s2: State, c1: Cov3, c2: Cov3) -> Encounter: ...
