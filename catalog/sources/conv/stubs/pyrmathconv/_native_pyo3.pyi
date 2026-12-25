# Copyright (c) 2026 Kevin J. Rice
"""Stubs of the pyo3 module pyrmathconv._native_pyo3: the same functions as the ctypes layer."""

from collections.abc import Sequence

KIND_MASK: int
SET_BITS: dict[str, int]

class ConvError(Exception):
    status: int
    kind: int
    kind_name: str
    name: str
    reason: str
    position: int | None

class InvalidInputError(ConvError, ValueError): ...
class NoValueError(ConvError, ArithmeticError): ...
class NullPointerError(ConvError, ValueError): ...
class PanicError(ConvError, RuntimeError): ...
class UnknownConvError(ConvError): ...

KINDS: dict[int, type[ConvError]]

def raise_status(status: int, name: str = "", reason: str = "") -> None: ...
def raise_core_error(kind: str) -> None: ...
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
