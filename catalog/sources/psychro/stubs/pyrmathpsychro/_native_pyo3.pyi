# Copyright (c) 2026 ricemath contributors

from collections.abc import Mapping
from typing import SupportsFloat

from typing_extensions import Buffer

from ._errors import InconsistentInputsError as InconsistentInputsError
from ._errors import LengthMismatchError as LengthMismatchError
from ._errors import NoConvergenceError as NoConvergenceError
from ._errors import NonFiniteError as NonFiniteError
from ._errors import OutOfRangeError as OutOfRangeError
from ._errors import PsychroError as PsychroError
from ._errors import UnknownFunctionError as UnknownFunctionError
from ._errors import UnknownVariantError as UnknownVariantError
from ._state import MoistAir, MoistAir32

class FunctionInfo:
    index: int
    name: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    variants: tuple[str, ...]

names: tuple[str, ...]
functions: Mapping[str, FunctionInfo]
__version__: str

def has(name: str, variant: str) -> bool: ...
def call(name: str, variant: str, inputs: Mapping[str, SupportsFloat]) -> dict[str, float]: ...
def call32(name: str, variant: str, inputs: Mapping[str, SupportsFloat]) -> dict[str, float]: ...
def moist_air(name: str, variant: str, inputs: Mapping[str, SupportsFloat]) -> MoistAir: ...
def moist_air32(name: str, variant: str, inputs: Mapping[str, SupportsFloat]) -> MoistAir32: ...
def batch_kernel() -> str: ...
def call_batch(
    name: str,
    variant: str,
    inputs: Mapping[str, Buffer],
    out: Mapping[str, Buffer],
    out_status: Buffer,
) -> None: ...
def call32_batch(
    name: str,
    variant: str,
    inputs: Mapping[str, Buffer],
    out: Mapping[str, Buffer],
    out_status: Buffer,
) -> None: ...
