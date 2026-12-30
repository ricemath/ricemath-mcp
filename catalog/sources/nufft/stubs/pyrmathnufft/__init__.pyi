from collections.abc import Sequence
from typing import Any, NamedTuple

class NufftError(ValueError):
    "An input error. It has the fields `kind`, `name` and `reason`."
    def __init__(self, kind: str, name: str, reason: str, expected: int = 0, found: int = 0) -> None: ...

class NufftOverflowError(NufftError, OverflowError):
    'A value does not fit. It is also an `OverflowError`; its kind is "overflow".'

class Plan1:
    "Reuse of the points for many vectors: set the points once, then execute many times."
    def __init__(
        self, modes: int, *, sign: int = -1, eps: float = 1e-06, mode_order: str = "rising", precision: int = 64
    ) -> None: ...
    def set_points(self, points: Sequence[float]) -> None:
        "Keep the points, in radians, for the next calls."
    def execute1(self, strengths: Sequence[complex], *, std_dev: Any = None, point_std_dev: Any = None) -> Any:
        "Type 1 for one vector of strengths, on the kept points."
    def execute2(self, modes: Sequence[complex], *, std_dev: Any = None, point_std_dev: Any = None) -> Any:
        "Type 2 for one vector of modes, on the kept points."

class Polar(NamedTuple):
    "Amplitude and phase with their standard uncertainties. The phase is in radians."

def nudft1_direct(
    points: Sequence[float],
    strengths: Sequence[complex],
    modes: int,
    *,
    sign: int = -1,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 1 sum, direct: y[k] = sum_j c[j] exp(sign i k x[j]), k from -modes//2."

def nudft2_direct(
    points: Sequence[float], modes: Sequence[complex], *, sign: int = -1, precision: int = 64
) -> list[complex]:
    "Type 2 sum, direct: y[j] = sum_k f[k] exp(sign i k x[j]). Points in radians."

def nufft1(
    points: Sequence[float],
    strengths: Sequence[complex],
    modes: int,
    *,
    sign: int = -1,
    eps: float = 1e-06,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 1 transform in one dimension, to the relative error `eps`."

def nufft1_2d(
    points: Sequence[Any],
    strengths: Sequence[complex],
    shape: Sequence[int],
    *,
    sign: int = -1,
    eps: float = 1e-06,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 1 transform on a grid of two axes. `points` hold (x, y) pairs in radians."

def nufft1_3d(
    points: Sequence[Any],
    strengths: Sequence[complex],
    shape: Sequence[int],
    *,
    sign: int = -1,
    eps: float = 1e-06,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 1 transform on a grid of three axes. `points` hold (x, y, z) triples in radians."

def nufft1_batch(
    points: Sequence[float],
    strengths: Sequence[complex],
    modes: int,
    *,
    count: int = 1,
    sign: int = -1,
    eps: float = 1e-06,
    mode_order: str = "rising",
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 1 for `count` vectors that share the points. `strengths` holds the vectors one after another."

def nufft2(
    points: Sequence[float],
    modes: Sequence[complex],
    *,
    sign: int = -1,
    eps: float = 1e-06,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 2 transform in one dimension. `std_dev` is the uncertainty of the modes."

def nufft2_2d(
    points: Sequence[Any],
    modes: Sequence[complex],
    shape: Sequence[int],
    *,
    sign: int = -1,
    eps: float = 1e-06,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 2 transform on a grid of two axes. One value for each (x, y) point, in radians."

def nufft2_3d(
    points: Sequence[Any],
    modes: Sequence[complex],
    shape: Sequence[int],
    *,
    sign: int = -1,
    eps: float = 1e-06,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 2 transform on a grid of three axes. One value for each (x, y, z) point, in radians."

def nufft2_batch(
    points: Sequence[float],
    modes: Sequence[complex],
    *,
    count: int = 1,
    sign: int = -1,
    eps: float = 1e-06,
    mode_order: str = "rising",
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 2 for `count` mode vectors that share the points."

def nufft3(
    points: Sequence[Any],
    strengths: Sequence[complex],
    targets: Sequence[Any],
    *,
    dimension: int = 1,
    sign: int = -1,
    eps: float = 1e-06,
    std_dev: Any = None,
    point_std_dev: Any = None,
    precision: int = 64,
) -> Any:
    "Type 3 transform: from points to any target frequencies, in 1, 2 or 3 dimensions."

def nufft3_scratch_len(
    points: Sequence[float], targets: Sequence[float], eps: float = 1e-06, *, dimension: int = 1, precision: int = 64
) -> int:
    "Work memory, in complex numbers, for a type 3 transform. Points and targets in radians."

def nufft_grid_scratch_len(shape: Sequence[int], eps: float = 1e-06, *, precision: int = 64) -> int:
    "Work memory, in complex numbers, for a grid of two or three axes."

def nufft_scratch_len(n: int, eps: float = 1e-06, *, precision: int = 64) -> int:
    "Work memory, in complex numbers, that a one-dimensional transform of `n` modes needs."

def polar(value: complex, variance: Sequence[float], *, precision: int = 64) -> Polar:
    "Amplitude and phase of `value`, with their standard uncertainties."
