# Stubs of the pyo3 module pyrmaththinfilm._native_pyo3. Its functions and result classes have the
# signatures of the ctypes layer, so this file re-exports the stubs of __init__.pyi;
# python/pyo3/tests/test_pyo3_parity.py checks each name and signature against the module.
from collections.abc import Sequence

from . import *  # noqa: F403

def check(status: int, name: str, reason: str, numbers: dict[str, float] | None = None) -> None: ...
def raise_core_error(kind: str, name: str, reason: str, inputs: Sequence[str]) -> None: ...
