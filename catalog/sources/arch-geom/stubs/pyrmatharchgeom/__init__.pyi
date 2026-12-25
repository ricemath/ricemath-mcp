# Copyright (c) 2026 Kevin J. Rice
from collections.abc import Sequence
from dataclasses import dataclass
from types import ModuleType
from typing import ClassVar, TypeAlias

__all__ = [
    "ArcSegment",
    "ArchGeomError",
    "CurvedRampSlopes",
    "HipValley",
    "InvalidInputError",
    "LibraryNotFoundError",
    "NotFiniteError",
    "NullPointerError",
    "PanicError",
    "PolygonProps",
    "RampCheck",
    "RampLayout",
    "UnknownError",
    "arc_from_chord_rise",
    "arc_from_chord_rise_f32",
    "arc_from_radius_angle",
    "arc_from_radius_angle_f32",
    "curved_ramp_slopes",
    "curved_ramp_slopes_f32",
    "gable_end_area",
    "gable_end_area_f32",
    "hip_valley",
    "hip_valley_at_corner",
    "hip_valley_at_corner_f32",
    "hip_valley_f32",
    "pitch_angle",
    "pitch_angle_f32",
    "pitch_from_angle",
    "pitch_from_angle_f32",
    "polygon_props",
    "polygon_props_f32",
    "polygon_volume_under_plane",
    "polygon_volume_under_plane_f32",
    "polygon_with_holes_props",
    "polygon_with_holes_props_f32",
    "rafter_length",
    "rafter_length_f32",
    "ramp_check",
    "ramp_check_f32",
    "ramp_layout",
    "ramp_layout_f32",
    "resultant_slope",
    "resultant_slope_f32",
    "roof_surface_area",
    "roof_surface_area_f32",
    "slope_factor",
    "slope_factor_f32",
]
__version__: str

class ArchGeomError(Exception):
    kind_value: ClassVar[int]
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

class LibraryNotFoundError(OSError): ...
class InvalidInputError(ArchGeomError, ValueError): ...
class NotFiniteError(ArchGeomError, ArithmeticError): ...
class NullPointerError(ArchGeomError): ...
class PanicError(ArchGeomError): ...
class UnknownError(ArchGeomError): ...

@dataclass(frozen=True)
class ArcSegment:
    radius: float
    angle: float
    chord: float
    rise: float
    arc_length: float
    area: float

@dataclass(frozen=True)
class CurvedRampSlopes:
    inner: float
    centre: float
    outer: float
    centre_length: float

@dataclass(frozen=True)
class HipValley:
    plan_length: float
    length: float
    pitch: float
    plan_angle: float
    dihedral: float

@dataclass(frozen=True)
class PolygonProps:
    area: float
    signed_area: float
    perimeter: float
    cx: float
    cy: float

@dataclass(frozen=True)
class RampCheck:
    slope_ok: bool
    rise_ok: bool
    all_ok: bool

@dataclass(frozen=True)
class RampLayout:
    runs: int
    run_rise: float
    run_length: float
    slope_length: float
    total_length: float
    angle: float

NATIVE_PYO3: ModuleType | None

def pitch_angle(rise: float, run: float) -> float: ...
def pitch_angle_f32(rise: float, run: float) -> float: ...
def pitch_from_angle(angle: float) -> float: ...
def pitch_from_angle_f32(angle: float) -> float: ...
def slope_factor(pitch: float) -> float: ...
def slope_factor_f32(pitch: float) -> float: ...
def rafter_length(run: float, pitch: float) -> float: ...
def rafter_length_f32(run: float, pitch: float) -> float: ...
def arc_from_chord_rise(chord: float, rise: float) -> ArcSegment: ...
def arc_from_chord_rise_f32(chord: float, rise: float) -> ArcSegment: ...
def arc_from_radius_angle(radius: float, angle: float) -> ArcSegment: ...
def arc_from_radius_angle_f32(radius: float, angle: float) -> ArcSegment: ...
def polygon_props(vertices: Sequence[Sequence[float]]) -> PolygonProps: ...
def polygon_props_f32(vertices: Sequence[Sequence[float]]) -> PolygonProps: ...
def polygon_volume_under_plane(
    vertices: Sequence[Sequence[float]],
    z0: float,
    gx: float,
    gy: float,
) -> float: ...
def polygon_volume_under_plane_f32(
    vertices: Sequence[Sequence[float]],
    z0: float,
    gx: float,
    gy: float,
) -> float: ...
def polygon_with_holes_props(
    outer: Sequence[Sequence[float]],
    holes: Sequence[Sequence[Sequence[float]]],
) -> PolygonProps: ...
def polygon_with_holes_props_f32(
    outer: Sequence[Sequence[float]],
    holes: Sequence[Sequence[Sequence[float]]],
) -> PolygonProps: ...
def curved_ramp_slopes(
    rise: float,
    turn: float,
    centre_radius: float,
    width: float,
) -> CurvedRampSlopes: ...
def curved_ramp_slopes_f32(
    rise: float,
    turn: float,
    centre_radius: float,
    width: float,
) -> CurvedRampSlopes: ...
def resultant_slope(running: float, cross: float) -> float: ...
def resultant_slope_f32(running: float, cross: float) -> float: ...
def ramp_layout(
    total_rise: float,
    max_slope: float,
    max_run_rise: float,
    landing: float,
) -> RampLayout: ...
def ramp_layout_f32(
    total_rise: float,
    max_slope: float,
    max_run_rise: float,
    landing: float,
) -> RampLayout: ...
def ramp_check(rise: float, run: float, max_slope: float, max_run_rise: float) -> RampCheck: ...
def ramp_check_f32(rise: float, run: float, max_slope: float, max_run_rise: float) -> RampCheck: ...
def hip_valley(rise: float, pitch_a: float, pitch_b: float) -> HipValley: ...
def hip_valley_f32(rise: float, pitch_a: float, pitch_b: float) -> HipValley: ...
def hip_valley_at_corner(
    rise: float,
    pitch_a: float,
    pitch_b: float,
    corner: float,
) -> HipValley: ...
def hip_valley_at_corner_f32(
    rise: float,
    pitch_a: float,
    pitch_b: float,
    corner: float,
) -> HipValley: ...
def roof_surface_area(plan_area: float, pitch: float) -> float: ...
def roof_surface_area_f32(plan_area: float, pitch: float) -> float: ...
def gable_end_area(span: float, pitch: float) -> float: ...
def gable_end_area_f32(span: float, pitch: float) -> float: ...

_F: TypeAlias = float  # Both native precisions return Python floats.
_Points: TypeAlias = Sequence[Sequence[_F]]
_Heights: TypeAlias = Sequence[_F]

@dataclass(frozen=True)
class ShadowAngles:
    horizontal: _F
    vertical: _F
    facing: bool

@dataclass(frozen=True)
class StairLayout:
    risers: int
    riser: _F
    treads: int
    total_run: _F
    angle: _F
    nosing_line: _F
    step_sum: _F

@dataclass(frozen=True)
class StairCheck:
    riser_ok: bool
    tread_ok: bool
    step_sum_ok: bool
    all_ok: bool

@dataclass(frozen=True)
class SpiralStairLayout:
    risers: int
    riser: _F
    treads: int
    tread_angle: _F
    walkline_tread: _F
    walkline_angle: _F
    rise_per_turn: _F

@dataclass(frozen=True)
class StairLimits:
    riser_min: _F
    riser_max: _F
    tread_min: _F
    tread_max: _F
    step_sum_min: _F
    step_sum_max: _F

@dataclass(frozen=True)
class FiniteOverhang:
    projection: _F
    gap: _F
    left: _F
    right: _F

def shadow_angles(altitude: _F, azimuth: _F, wall_azimuth: _F) -> ShadowAngles: ...
def shadow_angles_f32(altitude: _F, azimuth: _F, wall_azimuth: _F) -> ShadowAngles: ...
def overhang_shade(projection: _F, gap: _F, height: _F, vertical_angle: _F) -> _F: ...
def overhang_shade_f32(projection: _F, gap: _F, height: _F, vertical_angle: _F) -> _F: ...
def overhang_projection(gap: _F, height: _F, vertical_angle: _F, fraction: _F) -> _F: ...
def overhang_projection_f32(gap: _F, height: _F, vertical_angle: _F, fraction: _F) -> _F: ...
def fin_shade(projection: _F, gap: _F, width: _F, horizontal_angle: _F) -> _F: ...
def fin_shade_f32(projection: _F, gap: _F, width: _F, horizontal_angle: _F) -> _F: ...
def finite_overhang_shade(
    overhang: FiniteOverhang,
    width: _F,
    height: _F,
    vertical_angle: _F,
    horizontal_angle: _F,
) -> _F: ...
def finite_overhang_shade_f32(
    overhang: FiniteOverhang,
    width: _F,
    height: _F,
    vertical_angle: _F,
    horizontal_angle: _F,
) -> _F: ...
def stair_layout(total_rise: _F, max_riser: _F, tread: _F) -> StairLayout: ...
def stair_layout_f32(total_rise: _F, max_riser: _F, tread: _F) -> StairLayout: ...
def stair_check(riser: _F, tread: _F, limits: StairLimits) -> StairCheck: ...
def stair_check_f32(riser: _F, tread: _F, limits: StairLimits) -> StairCheck: ...
def spiral_stair_layout(
    total_rise: _F,
    max_riser: _F,
    turn: _F,
    walkline_radius: _F,
) -> SpiralStairLayout: ...
def spiral_stair_layout_f32(
    total_rise: _F,
    max_riser: _F,
    turn: _F,
    walkline_radius: _F,
) -> SpiralStairLayout: ...
def prismoidal_volume(a1: _F, am: _F, a2: _F, length: _F) -> _F: ...
def prismoidal_volume_f32(a1: _F, am: _F, a2: _F, length: _F) -> _F: ...
def average_end_area_volume(a1: _F, a2: _F, length: _F) -> _F: ...
def average_end_area_volume_f32(a1: _F, a2: _F, length: _F) -> _F: ...
def frustum_volume(a1: _F, a2: _F, height: _F) -> _F: ...
def frustum_volume_f32(a1: _F, a2: _F, height: _F) -> _F: ...
def cone_frustum_volume(r1: _F, r2: _F, height: _F) -> _F: ...
def cone_frustum_volume_f32(r1: _F, r2: _F, height: _F) -> _F: ...
def spherical_cap_volume(radius: _F, height: _F) -> _F: ...
def spherical_cap_volume_f32(radius: _F, height: _F) -> _F: ...
def grid_volume(heights: _Heights, columns: int, dx: _F, dy: _F, datum: _F) -> _F: ...
def grid_volume_f32(heights: _Heights, columns: int, dx: _F, dy: _F, datum: _F) -> _F: ...
def truncated_prism_volume(vertices: _Points, heights: _Heights) -> _F: ...
def truncated_prism_volume_f32(vertices: _Points, heights: _Heights) -> _F: ...

__all__ += ["FiniteOverhang", "ShadowAngles", "SpiralStairLayout", "StairCheck", "StairLayout"]
__all__ += ["StairLimits", "average_end_area_volume", "average_end_area_volume_f32"]
__all__ += ["cone_frustum_volume", "cone_frustum_volume_f32", "fin_shade", "fin_shade_f32"]
__all__ += ["finite_overhang_shade", "finite_overhang_shade_f32", "frustum_volume"]
__all__ += ["frustum_volume_f32", "grid_volume", "grid_volume_f32", "overhang_projection"]
__all__ += ["overhang_projection_f32", "overhang_shade", "overhang_shade_f32", "prismoidal_volume"]
__all__ += ["prismoidal_volume_f32", "shadow_angles", "shadow_angles_f32", "spherical_cap_volume"]
__all__ += ["spherical_cap_volume_f32", "spiral_stair_layout", "spiral_stair_layout_f32"]
__all__ += ["stair_check", "stair_check_f32", "stair_layout", "stair_layout_f32"]
__all__ += ["truncated_prism_volume", "truncated_prism_volume_f32"]
