# Copyright (c) 2026 Kevin J. Rice
# Stubs of the pyo3 extension module pyrmathfluidcompressible._native_pyo3.
# The functions and Regime are those of the ctypes stub (same names, parameters and defaults);
# the error classes below replace its classes (pyo3 classes, with all fields), hence the ignore.
from . import *  # pyright: ignore[reportAssignmentType]

class FluidCompressibleError(Exception):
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

class InvalidInputError(FluidCompressibleError, ValueError): ...
class NoValueError(FluidCompressibleError, ArithmeticError): ...
class NoConvergenceError(FluidCompressibleError, ArithmeticError): ...
class NullPointerError(FluidCompressibleError): ...
class CorePanicError(FluidCompressibleError): ...
class UnknownCoreError(FluidCompressibleError): ...

def _raise_status(code: int, field: str, reason: str) -> None: ...
def _raise_core_error(kind: int) -> None: ...
