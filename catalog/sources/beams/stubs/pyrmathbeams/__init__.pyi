# Copyright (c) 2026 Kevin J. Rice
from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum
from typing import TypeAlias

__version__: str
__all__: list[str] = []

class LibraryNotFoundError(OSError): ...

class BeamsError(Exception):
    status: int
    kind: int
    kind_name: str
    name: str
    reason: str
    position: int | None
    expected: int
    found: int
    index: int
    expected_value: float
    found_value: float

class InvalidInputError(BeamsError, ValueError): ...
class LengthMismatchError(BeamsError, ValueError): ...
class NoValueError(BeamsError, ArithmeticError): ...
class NullPointerError(BeamsError, ValueError): ...
class PanicError(BeamsError, Exception): ...
class UnknownError(BeamsError, Exception): ...

class BeamKind(IntEnum):
    SIMPLE_POINT = 0
    SIMPLE_UNIFORM = 1
    SIMPLE_PARTIAL_UNIFORM = 2
    SIMPLE_TRIANGULAR = 3
    SIMPLE_COUPLE = 4
    SIMPLE_END_MOMENTS = 5
    CANTILEVER_POINT = 6
    CANTILEVER_UNIFORM = 7
    CANTILEVER_END_COUPLE = 8
    CANTILEVER_PARTIAL_UNIFORM = 9
    CANTILEVER_TRIANGULAR = 10
    FIXED_POINT = 11
    FIXED_UNIFORM = 12
    PROPPED_POINT = 13
    PROPPED_UNIFORM = 14
    OVERHANG_POINT = 15
    OVERHANG_UNIFORM = 16

@dataclass(frozen=True)
class Reactions:
    force_a: float
    force_b: float
    moment_a: float
    moment_b: float

@dataclass(frozen=True)
class Response:
    shear: float
    moment: float
    slope: float
    deflection: float

@dataclass(frozen=True)
class Extremes:
    moment_value: float
    moment_x: float
    deflection_value: float
    deflection_x: float

@dataclass(frozen=True)
class MovingMoment:
    value: float
    section: float
    front: float

@dataclass(frozen=True)
class SpanLoad:
    length: float
    w: float
    p: float
    a: float

@dataclass(frozen=True)
class SpanEnds:
    moment_left: float
    moment_right: float
    shear_left: float
    shear_right: float

Seq: TypeAlias = Sequence[float]
Beam: TypeAlias = tuple[BeamKind | int, Seq]
Spans: TypeAlias = Sequence[SpanLoad | Seq]

def influence_reaction_a(span: float, load_x: float) -> float: ...
def influence_reaction_b(span: float, load_x: float) -> float: ...
def influence_shear(span: float, section: float, load_x: float) -> float: ...
def influence_moment(span: float, section: float, load_x: float) -> float: ...
def moving_max_moment_at(
    span: float,
    section: float,
    axles: Seq,
    spacings: Seq,
) -> MovingMoment: ...
def moving_max_moment(span: float, axles: Seq, spacings: Seq) -> MovingMoment: ...
def search_extremes(beam: Beam, e: float, i: float, couples: Seq) -> Extremes: ...
def continuous_span_ends(spans: Spans) -> tuple[SpanEnds, ...]: ...
def continuous_at(spans: Spans, span: int, x: float, e: float, i: float) -> Response: ...
def influence_reaction_a_f32(span: float, load_x: float) -> float: ...
def influence_reaction_b_f32(span: float, load_x: float) -> float: ...
def influence_shear_f32(span: float, section: float, load_x: float) -> float: ...
def influence_moment_f32(span: float, section: float, load_x: float) -> float: ...
def moving_max_moment_at_f32(
    span: float,
    section: float,
    axles: Seq,
    spacings: Seq,
) -> MovingMoment: ...
def moving_max_moment_f32(span: float, axles: Seq, spacings: Seq) -> MovingMoment: ...
def search_extremes_f32(beam: Beam, e: float, i: float, couples: Seq) -> Extremes: ...
def continuous_span_ends_f32(spans: Spans) -> tuple[SpanEnds, ...]: ...
def continuous_at_f32(spans: Spans, span: int, x: float, e: float, i: float) -> Response: ...
