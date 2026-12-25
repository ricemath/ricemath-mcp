# Copyright (c) 2026 Kevin J. Rice

from collections.abc import Buffer, Iterable, Sequence
from typing import Final

__version__: str
SECTION_FIELDS: Final[tuple[str, ...]]

class LengthMismatchError(ValueError):
    argument: str
    expected: int
    found: int

class VertexLayoutError(ValueError):
    len: int
    polygons: int

class SectionsError(Exception):
    status: int
    status_name: str
    name: str
    reason: str
    count: int

class InvalidInputError(SectionsError): ...
class TooFewVerticesError(SectionsError): ...
class ZeroAreaError(SectionsError): ...
class OutOfRangeError(SectionsError): ...

class Section:
    area: float
    cx: float
    cy: float
    ixx: float
    iyy: float
    ixy: float
    polar: float
    i1: float
    i2: float
    theta: float
    rx: float
    ry: float
    r1: float
    r2: float
    c_left: float
    c_right: float
    c_bottom: float
    c_top: float
    zx_bottom: float
    zx_top: float
    zy_left: float
    zy_right: float
    zpx: float | None
    zpy: float | None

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

class Plastic:
    zpx: float
    zpy: float
    x_pna: float
    y_pna: float
    def __init__(self, zpx: float, zpy: float, x_pna: float, y_pna: float) -> None: ...

class Part:
    shape: int
    params: list[float]
    dx: float
    dy: float
    angle: float
    weight: float
    def __init__(
        self,
        shape: int | ShapeKind,
        params: Sequence[float],
        dx: float = 0.0,
        dy: float = 0.0,
        angle: float = 0.0,
        weight: float = 1.0,
    ) -> None: ...

class Moments:
    ixx: float
    iyy: float
    ixy: float
    def __init__(self, ixx: float, iyy: float, ixy: float) -> None: ...

class Principal:
    i1: float
    i2: float
    theta: float
    def __init__(self, i1: float, i2: float, theta: float) -> None: ...

class ShapeKind:
    RECTANGLE: ShapeKind
    CIRCLE: ShapeKind
    HOLLOW_CIRCLE: ShapeKind
    HOLLOW_RECTANGLE: ShapeKind
    ELLIPSE: ShapeKind
    HOLLOW_ELLIPSE: ShapeKind
    TRIANGLE: ShapeKind
    TRAPEZOID: ShapeKind
    REGULAR_POLYGON: ShapeKind
    CIRCULAR_SECTOR: ShapeKind
    CIRCULAR_SEGMENT: ShapeKind
    SEMICIRCLE: ShapeKind
    I_SHAPE: ShapeKind
    I_SHAPE_SYMMETRIC: ShapeKind
    CHANNEL: ShapeKind
    TEE: ShapeKind
    ANGLE: ShapeKind
    ANGLE_EQUAL: ShapeKind
    Z_SHAPE: ShapeKind

def polygon(vertices: Iterable[Sequence[float]]) -> Section: ...
def polygon_f32(vertices: Iterable[Sequence[float]]) -> Section: ...
def polygon_plastic(vertices: Iterable[Sequence[float]]) -> Plastic: ...
def polygon_plastic_f32(vertices: Iterable[Sequence[float]]) -> Plastic: ...
def composite(parts: Iterable[Part]) -> Section: ...
def composite_f32(parts: Iterable[Part]) -> Section: ...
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
    segments: Iterable[Sequence[float]],
) -> float: ...
def torsion_thin_wall_closed_f32(
    enclosed_area: float,
    segments: Iterable[Sequence[float]],
) -> float: ...
def torsion_thin_wall_open_approx(segments: Iterable[Sequence[float]]) -> float: ...
def torsion_thin_wall_open_approx_f32(segments: Iterable[Sequence[float]]) -> float: ...
def shift(moments: Moments, area: float, dx: float, dy: float) -> Moments: ...
def shift_f32(moments: Moments, area: float, dx: float, dy: float) -> Moments: ...
def rotate(moments: Moments, angle: float) -> Moments: ...
def rotate_f32(moments: Moments, angle: float) -> Moments: ...
def principal(moments: Moments) -> Principal: ...
def principal_f32(moments: Moments) -> Principal: ...
def rectangle_batch(width: Buffer, height: Buffer, out: Buffer, out_status: Buffer) -> None: ...
def rectangle_batch_f32(width: Buffer, height: Buffer, out: Buffer, out_status: Buffer) -> None: ...
def polygon_batch(x: Buffer, y: Buffer, polygons: int, out: Buffer, out_status: Buffer) -> None: ...
def polygon_batch_f32(
    x: Buffer,
    y: Buffer,
    polygons: int,
    out: Buffer,
    out_status: Buffer,
) -> None: ...
def batch_kernel() -> str: ...
