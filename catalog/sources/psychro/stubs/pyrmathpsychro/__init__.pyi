# Copyright (c) 2026 ricemath contributors

from collections.abc import Mapping
from dataclasses import dataclass
from typing import SupportsFloat

from typing_extensions import Buffer

@dataclass(frozen=True)
class FunctionInfo:
    index: int
    name: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    variants: tuple[str, ...]

class PsychroError(Exception):
    status: int
    code: int
    kind: str
    input: str
    function: str
    variant: str
    def __init__(self, status: int, kind: str, input_: str, name: str, variant: str) -> None: ...

class OutOfRangeError(PsychroError, ValueError): ...
class InconsistentInputsError(PsychroError, ValueError): ...
class NoConvergenceError(PsychroError, ArithmeticError): ...
class NonFiniteError(PsychroError, ValueError): ...
class UnknownFunctionError(PsychroError, KeyError): ...
class UnknownVariantError(PsychroError, ValueError): ...
class LibraryNotFoundError(OSError): ...

class LengthMismatchError(PsychroError, ValueError):
    argument: str
    expected: int
    found: int
    def __init__(
        self,
        name: str,
        variant: str,
        argument: str,
        expected: int,
        found: int,
    ) -> None: ...

names: tuple[str, ...]
functions: Mapping[str, FunctionInfo]
__version__: str

def has(name: str, variant: str) -> bool: ...
def call(name: str, variant: str, inputs: Mapping[str, SupportsFloat]) -> dict[str, float]: ...

@dataclass(frozen=True)
class MoistAir:
    hum_ratio: float
    t_wet_bulb: float
    t_dew_point: float
    rel_hum: float
    vap_pres: float
    moist_air_enthalpy: float
    moist_air_volume: float
    degree_of_saturation: float

@dataclass(frozen=True)
class MoistAir32:
    hum_ratio: float
    t_wet_bulb: float
    t_dew_point: float
    rel_hum: float
    vap_pres: float
    moist_air_enthalpy: float
    moist_air_volume: float
    degree_of_saturation: float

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
