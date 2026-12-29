Real: TypeAlias
Complex: TypeAlias
Standard: TypeAlias
ComplexStandard: TypeAlias
Values: TypeAlias
Transform: TypeAlias
RealTransform: TypeAlias
Deconvolved: TypeAlias
class XprecFftError(ValueError):
    'A C or Python input error with kind, name and reason.'
    def __init__(self, kind: str, name: str, reason: str) -> None:
        'Store the C error fields and a readable message.'
        ...
class XprecFftOverflowError(XprecFftError, OverflowError):
    'An integer or length that does not fit the C interface.'
def fft(x: Sequence[Complex], direction: int=-1, std_dev: ComplexStandard | None=None) -> Transform:
    'Transform samples; inverse (1) divides by n. Units are sample units.'
    ...
def rfft(x: Sequence[Real], std_dev: ComplexStandard | None=None) -> Transform:
    'Transform real samples to n//2+1 bins in sample units.'
    ...
def irfft(x: Sequence[Complex], n: int) -> Values:
    'Invert real spectrum x to n samples in sample units, with factor 1/n.'
    ...
def czt(x: Sequence[Complex], start: float, step: float, count: int, std_dev: ComplexStandard | None=None) -> Transform:
    'Transform x at start+k*step turns per sample for count bins.'
    ...
def convolve(a: Sequence[Real], b: Sequence[Real], std_dev: tuple[Standard, Standard] | None=None) -> RealTransform:
    'Convolve a and b; units are the product of their sample units.'
    ...
def deconvolve(y: Sequence[Real], h: Sequence[Real], std_dev: Standard | None=None) -> Deconvolved:
    'Circularly deconvolve y by exact h; return (samples, spectral ratio).'
    ...
def new(hi: float, lo: float) -> list[float]:
    'Form a real pair hi + lo in the input unit.'
    ...
def from_float(value: float) -> list[float]:
    'Convert a float in the input unit to a real pair.'
    ...
def hi(value: Real) -> float:
    'Read the high part in the input unit.'
    ...
def lo(value: Real) -> float:
    'Read the low part in the input unit.'
    ...
def is_finite(value: Real) -> bool:
    'Test if a real pair is finite; this is dimensionless.'
    ...
def add(a: Real, b: Real) -> list[float]:
    'Add real pairs in their arithmetic units.'
    ...
def sub(a: Real, b: Real) -> list[float]:
    'Sub real pairs in their arithmetic units.'
    ...
def mul(a: Real, b: Real) -> list[float]:
    'Mul real pairs in their arithmetic units.'
    ...
def div(a: Real, b: Real) -> list[float]:
    'Div real pairs in their arithmetic units.'
    ...
def neg(value: Real) -> list[float]:
    'Negate a real pair in its input unit.'
    ...
def sqrt(value: Real) -> list[float]:
    'Take the square root in square-root input units.'
    ...
def unit(k: int, n: int) -> list[float]:
    'Return cosine and sine of 2*pi*k/n; k/n is in turns.'
    ...
def fft_scratch_len(n: int) -> int:
    'Return the C workspace count in complex elements.'
    ...
def convolve_scratch_len(n: int, m: int) -> int:
    'Return the C workspace count in complex elements.'
    ...
def czt_scratch_len(n: int, count: int) -> int:
    'Return the C workspace count in complex elements.'
    ...
def deconvolve_scratch_len(n: int) -> int:
    'Return the C workspace count in complex elements.'
    ...
def amplitude_phase_uncertainty(value: Complex, variance: Sequence[float]) -> list[float]:
    'Return amplitude uncertainty in sample units and phase uncertainty in radians.'
    ...
