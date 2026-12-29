class CztError(Exception):
    'A call that the C library rejected. Fields: `kind`, `name` and `reason`.'
    def __init__(self, kind: str, name: str, reason: str) -> None:
        'Keep the kind, the argument name and the reason.'
        ...
class CztInternalError(CztError, ValueError):
    'Any other failure, such as a null pointer.'
class CztInvalidInputError(CztError, ValueError):
    'An argument breaks an input rule.'
class CztLengthError(CztError, ValueError):
    'A length is wrong.'
class CztOverflowError(CztError, OverflowError):
    'A result does not fit.'
def amplitude_phase_u(value: complex, variance: tuple[float, float, float], *, precision: int=64) -> tuple[float, float]:
    'Return the standard uncertainty of the amplitude and of the phase of `value`.'
    ...
def band_frequencies(low: float, high: float, include_high: bool, m: int, *, precision: int=64) -> list[float]:
    'Return `m` equally spaced frequencies of a band, in the unit of `low` and `high`.'
    ...
def czt(x: Iterable[complex], start: float, step: float, m: int, *, precision: int=64, std_dev: Any=None) -> Any:
    "Transform `x` quickly by Bluestein's method; the same result as `czt_direct`."
    ...
def czt_batch(x: Iterable[complex], n: int, start: float, step: float, m: int, *, precision: int=64) -> list[complex]:
    'Transform rows of length `n`, one after the other in `x`, with one set of chirp factors.'
    ...
def czt_direct(x: Iterable[complex], start: float, step: float, m: int, *, precision: int=64) -> list[complex]:
    'Transform `x` by the defining sum; `start` and `step` are in cycles per sample.'
    ...
def czt_scratch_len(n: int, m: int) -> int | None:
    'Return the scratch size in complex items for `czt`, or None.'
    ...
def czt_spiral(x: Iterable[complex], a: complex, w: complex, m: int, *, precision: int=64) -> list[complex]:
    'Transform `x` on the spiral `z_k = a * w**-k`; `a` and `w` are nonzero numbers.'
    ...
def czt_u(x: Iterable[complex], std_dev: Any, start: float, step: float, m: int, *, precision: int=64) -> tuple[list[complex], list[tuple[float, float, float]]]:
    'Transform `x` as `czt` and give the variance of each output.'
    ...
def dtft_band(x: Iterable[complex], start: float, step: float, m: int, *, precision: int=64, std_dev: Any=None) -> Any:
    'Return the spectrum of real or complex samples at `m` frequencies, in cycles per sample.'
    ...
def dtft_band_u(x: Iterable[complex], std_dev: Any, start: float, step: float, m: int, *, precision: int=64) -> tuple[list[complex], list[tuple[float, float, float]]]:
    'Return `dtft_band` and the variance of each output; see `czt_u` for `std_dev`.'
    ...
def frft(x: Iterable[complex], alpha: float, *, precision: int=64, std_dev: Any=None) -> Any:
    'Return the fractional Fourier sum of `x`: `sum x[j] exp(-2 pi i j k alpha)`.'
    ...
def frft_inverse(x: Iterable[complex], *, precision: int=64) -> list[complex]:
    'Return the inverse of `frft` at `alpha = 1/n`, with the factor `1/n`.'
    ...
def frft_u(x: Iterable[complex], std_dev: Any, alpha: float, *, precision: int=64) -> tuple[list[complex], list[tuple[float, float, float]]]:
    'Return `frft` and the variance of each output; see `czt_u` for `std_dev`.'
    ...
def zoom_fft(x: Iterable[float], low: float, high: float, rate: float, include_high: bool, m: int, *, precision: int=64, std_dev: Any=None) -> Any:
    'Transform the real signal `x` in the band from `low` to `high`, in hertz.'
    ...
def zoom_fft_u(x: Iterable[float], std_dev: Any, low: float, high: float, rate: float, include_high: bool, m: int, *, precision: int=64) -> tuple[list[complex], list[tuple[float, float, float]]]:
    'Return `zoom_fft` and the variance of each output; `std_dev` is real, see `czt_u`.'
    ...
