# Copyright (c) 2026 Kevin J. Rice

from collections.abc import Buffer, Callable, Sequence
from enum import Enum
from typing import TypeAlias

__version__: str

class RootsError(Exception):
    status: int
    status_name: str

class NoSignChangeError(RootsError):
    lo: float
    hi: float
    f_lo: float
    f_hi: float

class NonFiniteValueError(RootsError):
    x: float
    value: float

class InvalidInputError(RootsError):
    reason: str

class IterationLimitError(RootsError):
    best: float
    lo: float
    hi: float
    iterations: int
    evaluations: int

class Stop(Enum):
    NONE = 0
    EXACT_ZERO = 1
    TOLERANCE = 2
    NO_PROGRESS = 3

class Options:
    xtol: float
    rtol: float
    max_iter: int
    def __init__(self, xtol: float, rtol: float, max_iter: int) -> None: ...

class Root:
    root: float
    value: float
    lo: float
    hi: float
    iterations: int
    evaluations: int
    stop: Stop
    def __init__(
        self,
        root: float,
        value: float,
        lo: float,
        hi: float,
        iterations: int,
        evaluations: int,
        stop: Stop,
    ) -> None: ...

def default_options() -> Options: ...
def default_options_f32() -> Options: ...
def bisect(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def bisect_f32(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...

class LengthMismatchError(ValueError):
    a: int
    b: int
    out: int

class Bracket:
    lo: float
    hi: float
    f_lo: float
    f_hi: float
    evaluations: int
    def __init__(
        self,
        lo: float,
        hi: float,
        f_lo: float,
        f_hi: float,
        evaluations: int,
    ) -> None: ...

_Fn: TypeAlias = Callable[[float], float]
_D1: TypeAlias = Callable[[float], tuple[float, float]]
_D2: TypeAlias = Callable[[float], tuple[float, float, float]]
_BatchFn: TypeAlias = Callable[[int, list[float]], Sequence[float]]

def brent(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def brent_f32(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def toms748(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def toms748_f32(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def chandrupatla(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def chandrupatla_f32(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def itp(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def itp_f32(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def ridders(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def ridders_f32(f: _Fn, a: float, b: float, options: Options | None = None) -> Root: ...
def newton(f: _D1, a: float, b: float, x0: float, options: Options | None = None) -> Root: ...
def newton_f32(f: _D1, a: float, b: float, x0: float, options: Options | None = None) -> Root: ...
def halley(f: _D2, a: float, b: float, x0: float, options: Options | None = None) -> Root: ...
def halley_f32(f: _D2, a: float, b: float, x0: float, options: Options | None = None) -> Root: ...
def expand_bracket(
    f: _Fn,
    a: float,
    b: float,
    factor: float = 2.0,
    max_steps: int = 60,
) -> Bracket: ...
def expand_bracket_f32(
    f: _Fn,
    a: float,
    b: float,
    factor: float = 2.0,
    max_steps: int = 60,
) -> Bracket: ...
def bisect_batch(
    f: _BatchFn,
    a: Buffer,
    b: Buffer,
    out_root: Buffer,
    out_status: Buffer,
    options: Options | None = None,
) -> None: ...
def bisect_batch_f32(
    f: _BatchFn,
    a: Buffer,
    b: Buffer,
    out_root: Buffer,
    out_status: Buffer,
    options: Options | None = None,
) -> None: ...
def chandrupatla_batch(
    f: _BatchFn,
    a: Buffer,
    b: Buffer,
    out_root: Buffer,
    out_status: Buffer,
    options: Options | None = None,
) -> None: ...
def chandrupatla_batch_f32(
    f: _BatchFn,
    a: Buffer,
    b: Buffer,
    out_root: Buffer,
    out_status: Buffer,
    options: Options | None = None,
) -> None: ...
def batch_kernel() -> str: ...
