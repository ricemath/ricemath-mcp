# Copyright (c) 2026 Kevin J. Rice
# Precision and units: unsuffixed calls use f64; _f32 calls compute in f32,
# including intermediate sums. Inputs and callback returns round to that type;
# Python callback arithmetic itself uses Python floats. Tables convert f64 to the
# selected type once (PLAN Q7); this is separate from rounding a whole algorithm.
# Coordinates/spacing use X, samples/callbacks Y, integrals/abserr/epsabs X*Y;
# epsrel/counts/codes are dimensionless. Sequence results/errors use term units.
# See docs/python.md for input ranges and spec/*.yaml for source/read status.
# Neither Python package exposes qagp.
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import IntEnum
from typing import TypeAlias

from ._errors import InvalidInputError as InvalidInputError
from ._errors import NonFiniteValueError as NonFiniteValueError
from ._errors import QuadError as QuadError
from ._native import LibraryNotFoundError as LibraryNotFoundError
from ._sampled import Extrapolation as Extrapolation

class Status(IntEnum):
    CONVERGED = 0
    SUBDIVISION_LIMIT = 1
    ROUNDOFF = 2
    BAD_INTEGRAND = 3
    NO_CONVERGENCE = 4
    DIVERGENT = 5
    EVALUATION_LIMIT = 6
    UNKNOWN = 7

class Pair(IntEnum):
    GK15 = 1
    GK21 = 2
    GK31 = 3
    GK41 = 4
    GK51 = 5
    GK61 = 6

@dataclass(frozen=True)
class Options:
    epsabs: float
    epsrel: float
    max_evaluations: int

@dataclass(frozen=True)
class Integral:
    value: float
    abserr: float
    evaluations: int
    steps: int
    status: Status

@dataclass(frozen=True)
class RuleEstimate:
    result: float
    abserr: float
    resabs: float
    resasc: float
    evaluations: int

_F: TypeAlias = Callable[[float], float]
_O: TypeAlias = Options | None
_T: TypeAlias = float
_I: TypeAlias = Integral
_P: TypeAlias = Pair

__version__: str

def trapezoid(y: Sequence[float], dx: float) -> float: ...
def trapezoid_f32(y: Sequence[float], dx: float) -> float: ...
def trapezoid_x(x: Sequence[float], y: Sequence[float]) -> float: ...
def trapezoid_x_f32(x: Sequence[float], y: Sequence[float]) -> float: ...
def simpson(y: Sequence[float], dx: float) -> float: ...
def simpson_f32(y: Sequence[float], dx: float) -> float: ...
def epsilon_limit(terms: Sequence[float]) -> Extrapolation: ...
def epsilon_limit_f32(terms: Sequence[float]) -> Extrapolation: ...
def gauss_legendre_orders() -> tuple[int, ...]: ...
def pair_points(pair: int) -> int: ...
def default_options() -> Options: ...
def default_options_f32() -> Options: ...
def gauss_legendre(f: _F, a: _T, b: _T, n: int) -> float: ...
def gauss_legendre_f32(f: _F, a: _T, b: _T, n: int) -> float: ...
def gauss_kronrod(f: _F, a: _T, b: _T, pair: _P) -> RuleEstimate: ...
def gauss_kronrod_f32(f: _F, a: _T, b: _T, pair: _P) -> RuleEstimate: ...
def qag(f: _F, a: _T, b: _T, pair: _P = ..., limit: int = 200, options: _O = None) -> _I: ...
def qag_f32(f: _F, a: _T, b: _T, pair: _P = ..., limit: int = 200, options: _O = None) -> _I: ...
def qags(f: _F, a: _T, b: _T, limit: int = 200, options: _O = None) -> _I: ...
def qags_f32(f: _F, a: _T, b: _T, limit: int = 200, options: _O = None) -> _I: ...
def qagi(f: _F, a: _T, b: _T, limit: int = 200, options: _O = None) -> _I: ...
def qagi_f32(f: _F, a: _T, b: _T, limit: int = 200, options: _O = None) -> _I: ...
def tanh_sinh(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...
def tanh_sinh_f32(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...
def exp_sinh(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...
def exp_sinh_f32(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...
def sinh_sinh(f: _F, options: _O = None) -> _I: ...
def sinh_sinh_f32(f: _F, options: _O = None) -> _I: ...
def romberg(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...
def romberg_f32(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...
def adaptive_simpson(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...
def adaptive_simpson_f32(f: _F, a: _T, b: _T, options: _O = None) -> _I: ...

__all__ = [
    "Extrapolation",
    "Integral",
    "InvalidInputError",
    "LibraryNotFoundError",
    "NonFiniteValueError",
    "Options",
    "Pair",
    "QuadError",
    "RuleEstimate",
    "Status",
    "adaptive_simpson",
    "adaptive_simpson_f32",
    "default_options",
    "default_options_f32",
    "epsilon_limit",
    "epsilon_limit_f32",
    "exp_sinh",
    "exp_sinh_f32",
    "gauss_kronrod",
    "gauss_kronrod_f32",
    "gauss_legendre",
    "gauss_legendre_f32",
    "gauss_legendre_orders",
    "pair_points",
    "qag",
    "qag_f32",
    "qagi",
    "qagi_f32",
    "qags",
    "qags_f32",
    "romberg",
    "romberg_f32",
    "simpson",
    "simpson_f32",
    "sinh_sinh",
    "sinh_sinh_f32",
    "tanh_sinh",
    "tanh_sinh_f32",
    "trapezoid",
    "trapezoid_f32",
    "trapezoid_x",
    "trapezoid_x_f32",
]
