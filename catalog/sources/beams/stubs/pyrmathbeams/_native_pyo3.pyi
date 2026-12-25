# Copyright (c) 2026 Kevin J. Rice
from collections.abc import Sequence
from typing import TypeAlias

from . import BeamsError as BeamsError
from . import InvalidInputError as InvalidInputError
from . import LengthMismatchError as LengthMismatchError
from . import MovingMoment, Response, SpanEnds, SpanLoad
from . import NoValueError as NoValueError
from . import NullPointerError as NullPointerError
from . import PanicError as PanicError
from . import UnknownError as UnknownError

ERRORS: tuple[type[BeamsError], ...]
ABI_TAG: str

Seq: TypeAlias = Sequence[float]
Spans: TypeAlias = Sequence[SpanLoad | Seq]

def check(
    status: int,
    field: str = "",
    reason: str = "",
    expected: int | None = None,
    found: int | None = None,
) -> None: ...
def raise_core_error(
    variant: str, name: str = "", reason: str = "", expected: int = 0, found: int = 0
) -> None: ...
def influence_reaction_a(span: float, load_x: float) -> float: ...
def influence_reaction_b(span: float, load_x: float) -> float: ...
def influence_shear(span: float, section: float, load_x: float) -> float: ...
def influence_moment(span: float, section: float, load_x: float) -> float: ...
def moving_max_moment_at(
    span: float, section: float, axles: Seq, spacings: Seq
) -> MovingMoment: ...
def moving_max_moment(span: float, axles: Seq, spacings: Seq) -> MovingMoment: ...
def continuous_span_ends(spans: Spans) -> tuple[SpanEnds, ...]: ...
def continuous_at(spans: Spans, span: int, x: float, e: float, i: float) -> Response: ...

influence_reaction_a_f32 = influence_reaction_a
influence_reaction_b_f32 = influence_reaction_b
influence_shear_f32 = influence_shear
influence_moment_f32 = influence_moment
moving_max_moment_at_f32 = moving_max_moment_at
moving_max_moment_f32 = moving_max_moment
continuous_span_ends_f32 = continuous_span_ends
continuous_at_f32 = continuous_at
