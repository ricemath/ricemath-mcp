# Copyright (c) 2026 Kevin J. Rice
import enum
from collections.abc import Sequence
from typing import Final

from pyrmathconv._native import Detail

__version__: Final[str]

__all__ = [
    "Complex",
    "ConvError",
    "InvalidInputError",
    "LibraryNotFoundError",
    "Method",
    "Mode",
    "NoValueError",
    "NullPointerError",
    "PanicError",
    "UnknownConvError",
    "__version__",
    "choose_method",
    "choose_method_f32",
    "circular_convolve",
    "circular_convolve_2d",
    "circular_convolve_2d_f32",
    "circular_convolve_f32",
    "circular_correlate",
    "circular_correlate_2d",
    "circular_correlate_2d_f32",
    "circular_correlate_f32",
    "convolve",
    "convolve_auto",
    "convolve_auto_f32",
    "convolve_axis",
    "convolve_axis_f32",
    "convolve_batch",
    "convolve_batch_f32",
    "convolve_f32",
    "correlate",
    "correlate_auto",
    "correlate_auto_f32",
    "correlate_axis",
    "correlate_axis_f32",
    "correlate_batch",
    "correlate_batch_f32",
    "correlate_f32",
    "direct_fir",
    "direct_fir_f32",
    "fft_len",
    "fft_len_f32",
    "fft_scratch_len",
    "fft_scratch_len_f32",
    "fftconvolve",
    "fftconvolve_f32",
    "fftcorrelate",
    "fftcorrelate_f32",
    "method_cost",
    "method_cost_f32",
    "oa_block_len",
    "oa_block_len_f32",
    "oa_scratch_len",
    "oa_scratch_len_f32",
    "oaconvolve",
    "oaconvolve_f32",
    "oacorrelate",
    "oacorrelate_f32",
    "output_len",
    "output_len_f32",
    "overlap_save",
    "overlap_save_f32",
    "richardson_lucy",
    "richardson_lucy_f32",
    "stream_scratch_len",
    "stream_scratch_len_f32",
    "tikhonov_gcv",
    "tikhonov_gcv_f32",
    "wiener_deconvolve",
    "wiener_deconvolve_f32",
    "wiener_deconvolve_nsr",
    "wiener_deconvolve_nsr_f32",
    "wiener_scratch_len",
    "wiener_scratch_len_f32",
]

class Mode(enum.IntEnum):
    FULL = 0
    SAME = 1
    VALID = 2

class Method(enum.IntEnum):
    DIRECT = 0
    FFT = 1
    OVERLAP_ADD = 2

class Complex:
    re: float
    im: float
    def __init__(self, re: float, im: float) -> None: ...

class LibraryNotFoundError(OSError): ...

class ConvError(Exception):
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
    def __init__(self, status: int, detail: Detail) -> None: ...

class InvalidInputError(ConvError, ValueError): ...
class NoValueError(ConvError, ArithmeticError): ...
class NullPointerError(ConvError, ValueError): ...
class PanicError(ConvError, RuntimeError): ...
class UnknownConvError(ConvError): ...

def output_len(nx: int, nk: int, mode: int) -> int: ...
def output_len_f32(nx: int, nk: int, mode: int) -> int: ...
def fft_len(nx: int, nk: int) -> int: ...
def fft_len_f32(nx: int, nk: int) -> int: ...
def fft_scratch_len(nx: int, nk: int) -> int: ...
def fft_scratch_len_f32(nx: int, nk: int) -> int: ...
def oa_block_len(nx: int, nk: int) -> int: ...
def oa_block_len_f32(nx: int, nk: int) -> int: ...
def oa_scratch_len(nx: int, nk: int) -> int: ...
def oa_scratch_len_f32(nx: int, nk: int) -> int: ...
def stream_scratch_len(nk: int, block: int) -> int: ...
def stream_scratch_len_f32(nk: int, block: int) -> int: ...
def wiener_scratch_len(ny: int) -> int: ...
def wiener_scratch_len_f32(ny: int) -> int: ...
def circular_convolve(x: Sequence[float], k: Sequence[float], out: memoryview) -> int: ...
def circular_convolve_f32(x: Sequence[float], k: Sequence[float], out: memoryview) -> int: ...
def circular_correlate(x: Sequence[float], k: Sequence[float], out: memoryview) -> int: ...
def circular_correlate_f32(x: Sequence[float], k: Sequence[float], out: memoryview) -> int: ...
def circular_convolve_2d(
    x: Sequence[float],
    rows: int,
    k: Sequence[float],
    k_rows: int,
    out: memoryview,
) -> int: ...
def circular_convolve_2d_f32(
    x: Sequence[float],
    rows: int,
    k: Sequence[float],
    k_rows: int,
    out: memoryview,
) -> int: ...
def circular_correlate_2d(
    x: Sequence[float],
    rows: int,
    k: Sequence[float],
    k_rows: int,
    out: memoryview,
) -> int: ...
def circular_correlate_2d_f32(
    x: Sequence[float],
    rows: int,
    k: Sequence[float],
    k_rows: int,
    out: memoryview,
) -> int: ...
def convolve(x: Sequence[float], k: Sequence[float], mode: int, out: memoryview) -> int: ...
def convolve_f32(x: Sequence[float], k: Sequence[float], mode: int, out: memoryview) -> int: ...
def correlate(x: Sequence[float], k: Sequence[float], mode: int, out: memoryview) -> int: ...
def correlate_f32(x: Sequence[float], k: Sequence[float], mode: int, out: memoryview) -> int: ...
def fftconvolve(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def fftconvolve_f32(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def fftcorrelate(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def fftcorrelate_f32(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def method_cost(
    method: int,
    nx: int,
    nk: int,
    complex: bool,
) -> int: ...
def method_cost_f32(
    method: int,
    nx: int,
    nk: int,
    complex: bool,
) -> int: ...
def choose_method(
    nx: int,
    nk: int,
    complex: bool,
    finite: bool,
) -> int: ...
def choose_method_f32(
    nx: int,
    nk: int,
    complex: bool,
    finite: bool,
) -> int: ...
def oaconvolve(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def oaconvolve_f32(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def oacorrelate(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def oacorrelate_f32(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def convolve_auto(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def convolve_auto_f32(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def correlate_auto(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def correlate_auto_f32(
    x: Sequence[float],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def convolve_batch(
    x: Sequence[float],
    lens: Sequence[int],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def convolve_batch_f32(
    x: Sequence[float],
    lens: Sequence[int],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def correlate_batch(
    x: Sequence[float],
    lens: Sequence[int],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def correlate_batch_f32(
    x: Sequence[float],
    lens: Sequence[int],
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def convolve_axis(
    x: Sequence[float],
    shape: Sequence[int],
    axis: int,
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
    lane: memoryview,
) -> int: ...
def convolve_axis_f32(
    x: Sequence[float],
    shape: Sequence[int],
    axis: int,
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
    lane: memoryview,
) -> int: ...
def correlate_axis(
    x: Sequence[float],
    shape: Sequence[int],
    axis: int,
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
    lane: memoryview,
) -> int: ...
def correlate_axis_f32(
    x: Sequence[float],
    shape: Sequence[int],
    axis: int,
    k: Sequence[float],
    mode: int,
    out: memoryview,
    scratch: memoryview,
    lane: memoryview,
) -> int: ...
def overlap_save(
    x: Sequence[float],
    k: Sequence[float],
    block: int,
    out: memoryview,
    scratch: memoryview,
    history: memoryview,
) -> int: ...
def overlap_save_f32(
    x: Sequence[float],
    k: Sequence[float],
    block: int,
    out: memoryview,
    scratch: memoryview,
    history: memoryview,
) -> int: ...
def direct_fir(
    x: Sequence[float],
    k: Sequence[float],
    out: memoryview,
    history: memoryview,
) -> int: ...
def direct_fir_f32(
    x: Sequence[float],
    k: Sequence[float],
    out: memoryview,
    history: memoryview,
) -> int: ...
def wiener_deconvolve(
    y: Sequence[float],
    k: Sequence[float],
    snr: float,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def wiener_deconvolve_f32(
    y: Sequence[float],
    k: Sequence[float],
    snr: float,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def wiener_deconvolve_nsr(
    y: Sequence[float],
    k: Sequence[float],
    nsr: Sequence[float],
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def wiener_deconvolve_nsr_f32(
    y: Sequence[float],
    k: Sequence[float],
    nsr: Sequence[float],
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def tikhonov_gcv(
    y: Sequence[float],
    k: Sequence[float],
    lambda_: float,
    scratch: memoryview,
) -> float: ...
def tikhonov_gcv_f32(
    y: Sequence[float],
    k: Sequence[float],
    lambda_: float,
    scratch: memoryview,
) -> float: ...
def richardson_lucy(
    y: Sequence[float],
    k: Sequence[float],
    iterations: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
def richardson_lucy_f32(
    y: Sequence[float],
    k: Sequence[float],
    iterations: int,
    out: memoryview,
    scratch: memoryview,
) -> int: ...
