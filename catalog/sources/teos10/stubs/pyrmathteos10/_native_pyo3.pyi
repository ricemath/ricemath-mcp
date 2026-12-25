# Copyright (c) 2026 Kevin J. Rice
# The pyo3 module has every public name of the ctypes package; __init__.pyi holds those stubs.
from pyrmathteos10 import *
from pyrmathteos10 import __version__ as __version__
from pyrmathteos10._errors import Teos10Error as Teos10Error

CLASSES: dict[int, type[Teos10Error]]

def raise_for_status(status: int) -> None: ...
