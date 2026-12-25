# Copyright (c) 2026 Kevin J. Rice

import enum
from collections.abc import Sequence
from dataclasses import dataclass

from ._native import LibraryNotFoundError as LibraryNotFoundError
from ._shapes import Section as Section

class SectionsError(Exception):
    status: int
    status_name: str
    name: str
    reason: str
    count: int
    def __init__(
        self,
        status: int,
        status_name: str,
        name: str,
        reason: str = "",
        count: int = 0,
    ) -> None: ...

class InvalidInputError(SectionsError, ValueError): ...
class TooFewVerticesError(SectionsError, ValueError): ...
class ZeroAreaError(SectionsError, ValueError): ...
class OutOfRangeError(SectionsError, ArithmeticError): ...

__all__ = [
    "InvalidInputError",
    "LibraryNotFoundError",
    "Moments",
    "OutOfRangeError",
    "Part",
    "Plastic",
    "Principal",
    "Section",
    "SectionsError",
    "ShapeKind",
    "TooFewVerticesError",
    "ZeroAreaError",
    "angle",
    "angle_equal",
    "angle_equal_f32",
    "angle_f32",
    "channel",
    "channel_f32",
    "circle",
    "circle_f32",
    "circular_sector",
    "circular_sector_f32",
    "circular_segment",
    "circular_segment_f32",
    "composite",
    "composite_f32",
    "ellipse",
    "ellipse_f32",
    "hollow_circle",
    "hollow_circle_f32",
    "hollow_ellipse",
    "hollow_ellipse_f32",
    "hollow_rectangle",
    "hollow_rectangle_f32",
    "i_shape",
    "i_shape_f32",
    "i_shape_symmetric",
    "i_shape_symmetric_f32",
    "polygon",
    "polygon_f32",
    "polygon_plastic",
    "polygon_plastic_f32",
    "principal",
    "principal_f32",
    "rectangle",
    "rectangle_f32",
    "regular_polygon",
    "regular_polygon_f32",
    "rotate",
    "rotate_f32",
    "semicircle",
    "semicircle_f32",
    "shift",
    "shift_f32",
    "tee",
    "tee_f32",
    "torsion_circle",
    "torsion_circle_f32",
    "torsion_ellipse",
    "torsion_ellipse_f32",
    "torsion_equilateral_triangle",
    "torsion_equilateral_triangle_f32",
    "torsion_hollow_circle",
    "torsion_hollow_circle_f32",
    "torsion_rectangle",
    "torsion_rectangle_f32",
    "torsion_thin_wall_closed",
    "torsion_thin_wall_closed_f32",
    "torsion_thin_wall_open_approx",
    "torsion_thin_wall_open_approx_f32",
    "trapezoid",
    "trapezoid_f32",
    "triangle",
    "triangle_f32",
    "z_shape",
    "z_shape_f32",
]
__version__: str

def rectangle(width: float, height: float) -> Section: ...
def rectangle_f32(width: float, height: float) -> Section: ...
def circle(diameter: float) -> Section: ...
def circle_f32(diameter: float) -> Section: ...
def hollow_circle(diameter: float, thickness: float) -> Section: ...
def hollow_circle_f32(diameter: float, thickness: float) -> Section: ...
def hollow_rectangle(width: float, height: float, thickness: float) -> Section: ...
def hollow_rectangle_f32(width: float, height: float, thickness: float) -> Section: ...
def ellipse(width: float, height: float) -> Section: ...
def ellipse_f32(width: float, height: float) -> Section: ...
def hollow_ellipse(
    width: float,
    height: float,
    inner_width: float,
    inner_height: float,
) -> Section: ...
def hollow_ellipse_f32(
    width: float,
    height: float,
    inner_width: float,
    inner_height: float,
) -> Section: ...
def triangle(base: float, height: float, apex_offset: float) -> Section: ...
def triangle_f32(base: float, height: float, apex_offset: float) -> Section: ...
def trapezoid(bottom_width: float, top_width: float, height: float) -> Section: ...
def trapezoid_f32(bottom_width: float, top_width: float, height: float) -> Section: ...
def regular_polygon(sides: int, circumradius: float) -> Section: ...
def regular_polygon_f32(sides: int, circumradius: float) -> Section: ...
def circular_sector(radius: float, half_angle: float) -> Section: ...
def circular_sector_f32(radius: float, half_angle: float) -> Section: ...
def circular_segment(radius: float, half_angle: float) -> Section: ...
def circular_segment_f32(radius: float, half_angle: float) -> Section: ...
def semicircle(diameter: float) -> Section: ...
def semicircle_f32(diameter: float) -> Section: ...
def i_shape(
    depth: float,
    top_width: float,
    top_thickness: float,
    bottom_width: float,
    bottom_thickness: float,
    web_thickness: float,
) -> Section: ...
def i_shape_f32(
    depth: float,
    top_width: float,
    top_thickness: float,
    bottom_width: float,
    bottom_thickness: float,
    web_thickness: float,
) -> Section: ...
def i_shape_symmetric(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def i_shape_symmetric_f32(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def channel(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def channel_f32(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def tee(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def tee_f32(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def z_shape(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def z_shape_f32(
    depth: float,
    flange_width: float,
    flange_thickness: float,
    web_thickness: float,
) -> Section: ...
def angle(leg_x: float, leg_y: float, thickness: float) -> Section: ...
def angle_f32(leg_x: float, leg_y: float, thickness: float) -> Section: ...
def angle_equal(leg: float, thickness: float) -> Section: ...
def angle_equal_f32(leg: float, thickness: float) -> Section: ...

class ShapeKind(enum.IntEnum):
    RECTANGLE = 0
    CIRCLE = 1
    HOLLOW_CIRCLE = 2
    HOLLOW_RECTANGLE = 3
    ELLIPSE = 4
    HOLLOW_ELLIPSE = 5
    TRIANGLE = 6
    TRAPEZOID = 7
    REGULAR_POLYGON = 8
    CIRCULAR_SECTOR = 9
    CIRCULAR_SEGMENT = 10
    SEMICIRCLE = 11
    I_SHAPE = 12
    I_SHAPE_SYMMETRIC = 13
    CHANNEL = 14
    TEE = 15
    ANGLE = 16
    ANGLE_EQUAL = 17
    Z_SHAPE = 18

@dataclass(frozen=True)
class Plastic:
    zpx: float
    zpy: float
    x_pna: float
    y_pna: float

@dataclass(frozen=True)
class Part:
    shape: int
    params: Sequence[float]
    dx: float = 0.0
    dy: float = 0.0
    angle: float = 0.0
    weight: float = 1.0

@dataclass(frozen=True)
class Moments:
    ixx: float
    iyy: float
    ixy: float

@dataclass(frozen=True)
class Principal:
    i1: float
    i2: float
    theta: float

def polygon(vertices: Sequence[tuple[float, float]]) -> Section: ...
def polygon_f32(vertices: Sequence[tuple[float, float]]) -> Section: ...
def polygon_plastic(vertices: Sequence[tuple[float, float]]) -> Plastic: ...
def polygon_plastic_f32(vertices: Sequence[tuple[float, float]]) -> Plastic: ...
def composite(parts: Sequence[Part]) -> Section: ...
def composite_f32(parts: Sequence[Part]) -> Section: ...
def torsion_circle(diameter: float) -> float: ...
def torsion_circle_f32(diameter: float) -> float: ...
def torsion_hollow_circle(diameter: float, thickness: float) -> float: ...
def torsion_hollow_circle_f32(diameter: float, thickness: float) -> float: ...
def torsion_ellipse(width: float, height: float) -> float: ...
def torsion_ellipse_f32(width: float, height: float) -> float: ...
def torsion_equilateral_triangle(side: float) -> float: ...
def torsion_equilateral_triangle_f32(side: float) -> float: ...
def torsion_rectangle(width: float, height: float) -> float: ...
def torsion_rectangle_f32(width: float, height: float) -> float: ...
def torsion_thin_wall_closed(
    enclosed_area: float,
    segments: Sequence[tuple[float, float]],
) -> float: ...
def torsion_thin_wall_closed_f32(
    enclosed_area: float,
    segments: Sequence[tuple[float, float]],
) -> float: ...
def torsion_thin_wall_open_approx(segments: Sequence[tuple[float, float]]) -> float: ...
def torsion_thin_wall_open_approx_f32(segments: Sequence[tuple[float, float]]) -> float: ...
def shift(moments: Moments, area: float, dx: float, dy: float) -> Moments: ...
def shift_f32(moments: Moments, area: float, dx: float, dy: float) -> Moments: ...
def rotate(moments: Moments, angle: float) -> Moments: ...
def rotate_f32(moments: Moments, angle: float) -> Moments: ...
def principal(moments: Moments) -> Principal: ...
def principal_f32(moments: Moments) -> Principal: ...
