class AnalyticUncertainty(NamedTuple):
    'The analytic signal and the `ComplexVariance` of each sample.'
class ComplexVariance(NamedTuple):
    'The variance of the real part, the variance of the imaginary part and their covariance.'
class LombScargleUncertainty(NamedTuple):
    'Lomb-Scargle power with the standard uncertainty and the noise bias of each power.'
class Polar(NamedTuple):
    'Amplitude and phase (radians), each with its standard uncertainty.'
class PowerUncertainty(NamedTuple):
    'A power spectrum with the standard uncertainty, the noise bias and the degrees of freedom.'
# SpectralEstError: not defined in this module
# SpectralEstOverflowError: not defined in this module
class StftUncertainty(NamedTuple):
    'Short-time Fourier values (frames of bins) and the `ComplexVariance` of each value.'
class ToneUncertainty(NamedTuple):
    'A tone frequency (cycles per sample) with its standard uncertainty.'
class WelchStream:
    'A Welch estimate for a long series that arrives in blocks.'
    def __init__(self, rate: float, window: Reals, overlap: int=0, detrend: str='constant', scaling: str='density') -> None:
        ...
    def push(self, block: Reals) -> None:
        'Add one block of samples.'
        ...
    def finish(self) -> list[float]:
        'Return the power spectrum of all the samples that were pushed.'
        ...
def analytic_signal(x: Reals, std_dev: StdDev | None=None) -> list[complex] | AnalyticUncertainty:
    'Return the analytic signal of the real samples `x` (unit U) as complex numbers.'
    ...
def coherence(x: Reals, y: Reals, rate: float, window: Reals, overlap: int=0, detrend: str='constant', scaling: str='density') -> list[float]:
    'Return the magnitude-squared coherence (0 to 1, no unit), `len(window) // 2 + 1` bins.'
    ...
def coherent_gain(window: Reals) -> float:
    'Return the mean of a window (no unit).'
    ...
def cosine_window(window: str, symmetry: str, length: int) -> list[float]:
    'Return a cosine-sum window with `length` points (unit: none, the values are weights).'
    ...
def cross_spectrum(x: Reals, y: Reals, rate: float, window: Reals, overlap: int=0, detrend: str='constant', scaling: str='density') -> list[complex]:
    'Return the cross power spectrum `mean(conj(X) * Y)`, `len(window) // 2 + 1` complex bins.'
    ...
def cross_spectrum_scratch_len(n: int) -> int:
    'Return the number of work numbers that the cross spectrum functions need for segments of length `n`.'
    ...
def dpss(half_bandwidth: float, count: int, length: int) -> tuple[list[list[float]], list[float]]:
    'Return `count` Slepian tapers of `length` points and their concentration ratios.'
    ...
def false_alarm_probability(power: float, samples: int, terms: int=1, fit_mean: bool=True) -> float:
    'Return the false alarm probability (0 to 1) of a normalized Lomb-Scargle `power`.'
    ...
def fast_scratch_len(count: int, terms: int=1, fit_mean: bool=True) -> int:
    'Return the number of work numbers that the fast Lomb-Scargle method needs for `count` frequencies.'
    ...
def istft(x: Sequence[Sequence[complex]], window: Reals, hop: int) -> list[float]:
    'Return the inverse of `stft`: the overlap-add of the frames `x` (list of frames of bins).'
    ...
def kaiser(beta: float, length: int) -> list[float]:
    'Return a Kaiser window with shape `beta` (no unit) and `length` points.'
    ...
def lomb_scargle(t: Reals, y: Reals, frequencies: Reals, terms: int=1, fit_mean: bool=True, std_dev: StdDev | None=None) -> list[float] | LombScargleUncertainty:
    'Return the normalized Lomb-Scargle power (no unit) at each frequency.'
    ...
def lomb_scargle_fast(t: Reals, y: Reals, frequencies: Reals, terms: int=1, fit_mean: bool=True, std_dev: StdDev | None=None) -> list[float]:
    'Return the fast approximate Lomb-Scargle power (no unit) for evenly spaced `frequencies` (hertz).'
    ...
def multitaper(x: Reals, rate: float, half_bandwidth: float, taper_count: int, weighting: str='equal', std_dev: StdDev | None=None) -> list[float] | PowerUncertainty:
    'Return the multitaper power spectrum, `len(x) // 2 + 1` bins.'
    ...
def multitaper_adaptive(x: Reals, rate: float, half_bandwidth: float, taper_count: int, std_dev: StdDev | None=None) -> list[float] | PowerUncertainty:
    'Return the multitaper power with adaptive weights (same units as `multitaper`).'
    ...
def multitaper_f_test(x: Reals, rate: float, half_bandwidth: float, taper_count: int) -> list[float]:
    'Return the F statistic (no unit) for a line at each bin; `taper_count` is at least 2.'
    ...
def naff(x: Complexes, count: int) -> list[float]:
    'Return the frequencies of `count` tones, strongest first, in cycles per sample.'
    ...
def noise_bandwidth(window: Reals) -> float:
    'Return the equivalent noise bandwidth of a window in bins.'
    ...
def periodogram(x: Reals, rate: float, window: Reals, scaling: str='density', detrend: str='constant') -> list[float]:
    'Return the power spectrum of one segment, `len(window) // 2 + 1` bins from 0 to the Nyquist rate.'
    ...
def polar(value: complex, variance: Sequence[float]) -> Polar:
    'Return amplitude and phase of a complex `value` with their standard uncertainties.'
    ...
def stft(x: Reals, window: Reals, hop: int, std_dev: StdDev | None=None) -> list[list[complex]] | StftUncertainty:
    'Return the short-time Fourier transform: a list of frames, each with `len(window) // 2 + 1` bins.'
    ...
def tone_frequency(x: Complexes, std_dev: StdDevComplex | None=None) -> float | ToneUncertainty:
    'Return the frequency of the strongest tone in cycles per sample.'
    ...
def transfer_h1(x: Reals, y: Reals, rate: float, window: Reals, overlap: int=0, detrend: str='constant', scaling: str='density') -> list[complex]:
    'Return the transfer function `H1 = Pxy / Pxx` from input `x` to output `y`, in unit of `y` per unit of `x`.'
    ...
def transfer_h2(x: Reals, y: Reals, rate: float, window: Reals, overlap: int=0, detrend: str='constant', scaling: str='density') -> list[complex]:
    'Return the transfer function `H2 = Pyy / Pyx`, in unit of `y` per unit of `x`.'
    ...
def welch(x: Reals, rate: float, window: Reals, overlap: int=0, detrend: str='constant', scaling: str='density', std_dev: StdDev | None=None) -> list[float] | PowerUncertainty:
    'Return the Welch power spectrum, `len(window) // 2 + 1` bins from 0 to the Nyquist rate.'
    ...
