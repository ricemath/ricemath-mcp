# Copyright (c) 2026 Kevin J. Rice

from dataclasses import dataclass

from ._errors import InvalidInputError as InvalidInputError
from ._errors import NullPointerError as NullPointerError
from ._errors import PanicError as PanicError
from ._errors import PlatesShellsError as PlatesShellsError
from ._errors import UnknownError as UnknownError
from ._functions import Edge as Edge
from ._native import LibraryNotFoundError as LibraryNotFoundError

_F = float

__version__: str

@dataclass(frozen=True)
class Plate:
    e: _F
    h: _F
    nu: _F

@dataclass(frozen=True)
class Result5:
    w: _F
    slope: _F
    mr: _F
    mt: _F
    shear: _F

@dataclass(frozen=True)
class Result4:
    w: _F
    slope: _F
    mx: _F
    qx: _F

@dataclass(frozen=True)
class Result2:
    n_meridian: _F
    n_hoop: _F

def circular_uniform(plate: Plate, edge: int, a: _F, q: _F, r: _F) -> Result5: ...
def annular_uniform(plate: Plate, edge: int, a: _F, b: _F, q: _F, r: _F) -> Result5: ...
def annular_inner_load(plate: Plate, edge: int, a: _F, b: _F, p: _F, r: _F) -> Result5: ...
def circular_point(plate: Plate, edge: int, a: _F, p: _F, r: _F) -> Result5: ...
def circular_patch(plate: Plate, edge: int, a: _F, q: _F, c: _F, r: _F) -> Result5: ...
def cylinder_edge(plate: Plate, radius: _F, loads: tuple[_F, _F], x: _F) -> Result4: ...
def spherical_dome_weight(g: _F, radius: _F, phi: _F) -> Result2: ...
def spherical_dome_snow(s: _F, radius: _F, phi: _F) -> Result2: ...
def conical_roof_weight(g: _F, alpha: _F, s: _F) -> Result2: ...

circular_uniform_f32 = circular_uniform
annular_uniform_f32 = annular_uniform
annular_inner_load_f32 = annular_inner_load
circular_point_f32 = circular_point
circular_patch_f32 = circular_patch
cylinder_edge_f32 = cylinder_edge
spherical_dome_weight_f32 = spherical_dome_weight
spherical_dome_snow_f32 = spherical_dome_snow
conical_roof_weight_f32 = conical_roof_weight

@dataclass(frozen=True)
class RectangularResult:
    w: _F
    mx: _F
    my: _F
    mxy: _F

def levy_simply_supported(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def levy_simply_supported_f32(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def levy_clamped(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def levy_clamped_f32(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def sphere_pressure(p: _F, radius: _F) -> Result2: ...
def sphere_pressure_f32(p: _F, radius: _F) -> Result2: ...
def cylinder_pressure(p: _F, radius: _F) -> Result2: ...
def cylinder_pressure_f32(p: _F, radius: _F) -> Result2: ...
def cone_pressure(p: _F, alpha: _F, r0: _F) -> Result2: ...
def cone_pressure_f32(p: _F, alpha: _F, r0: _F) -> Result2: ...
def ellipsoid_pressure(p: _F, a: _F, b: _F, phi: _F) -> Result2: ...
def ellipsoid_pressure_f32(p: _F, a: _F, b: _F, phi: _F) -> Result2: ...
def torus_pressure(p: _F, a: _F, r0: _F, phi: _F) -> Result2: ...
def torus_pressure_f32(p: _F, a: _F, r0: _F, phi: _F) -> Result2: ...
def navier_uniform(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def navier_uniform_f32(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def navier_patch(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    patch: tuple[_F, _F, _F, _F],
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def navier_patch_f32(
    plate: Plate,
    size: tuple[_F, _F],
    q: _F,
    patch: tuple[_F, _F, _F, _F],
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def navier_point(
    plate: Plate,
    size: tuple[_F, _F],
    p: _F,
    load: tuple[_F, _F],
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
def navier_point_f32(
    plate: Plate,
    size: tuple[_F, _F],
    p: _F,
    load: tuple[_F, _F],
    at: tuple[_F, _F],
    terms: int,
) -> RectangularResult: ...
