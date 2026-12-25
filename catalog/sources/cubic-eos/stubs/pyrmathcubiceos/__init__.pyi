from pyrmathcubiceos._errors import CubicEosError as CubicEosError
from pyrmathcubiceos._errors import InvalidInputError as InvalidInputError
from pyrmathcubiceos._errors import NoConvergenceError as NoConvergenceError
from pyrmathcubiceos._errors import NoValueError as NoValueError
from pyrmathcubiceos._errors import NullPointerError as NullPointerError
from pyrmathcubiceos._errors import PanicError as PanicError
from pyrmathcubiceos._errors import UnknownError as UnknownError
from pyrmathcubiceos._functions import Component as Component
from pyrmathcubiceos._functions import Family as Family
from pyrmathcubiceos._functions import Flash as Flash
from pyrmathcubiceos._functions import MixParams as MixParams
from pyrmathcubiceos._functions import Mixture as Mixture
from pyrmathcubiceos._functions import Phase as Phase
from pyrmathcubiceos._functions import Roots as Roots
from pyrmathcubiceos._native import LibraryNotFoundError as LibraryNotFoundError

BACKEND: str
__version__: str
__all__ = [
    "Component",
    "CubicEosError",
    "Family",
    "Flash",
    "InvalidInputError",
    "LibraryNotFoundError",
    "MixParams",
    "Mixture",
    "NoConvergenceError",
    "NoValueError",
    "NullPointerError",
    "PanicError",
    "Phase",
    "Roots",
    "UnknownError",
    "alpha",
    "alpha_f32",
    "bubble_pressure",
    "bubble_pressure_f32",
    "dew_pressure",
    "dew_pressure_f32",
    "ln_phi",
    "ln_phi_f32",
    "ln_phi_shift",
    "ln_phi_shift_f32",
    "m_factor",
    "m_factor_f32",
    "mixture_d2a_dt2",
    "mixture_d2a_dt2_f32",
    "mixture_params",
    "mixture_params_f32",
    "omega_a",
    "omega_a_f32",
    "omega_b",
    "omega_b_f32",
    "phase_compositions",
    "phase_compositions_f32",
    "pressure",
    "pressure_f32",
    "pt_flash",
    "pt_flash_f32",
    "pure_a",
    "pure_a_f32",
    "pure_b",
    "pure_b_f32",
    "pure_da_dt",
    "pure_da_dt_f32",
    "rachford_rice",
    "rachford_rice_f32",
    "residual_enthalpy",
    "residual_enthalpy_f32",
    "residual_entropy",
    "residual_entropy_f32",
    "residual_gibbs",
    "residual_gibbs_f32",
    "saturation_pressure",
    "saturation_pressure_f32",
    "saturation_temperature",
    "saturation_temperature_f32",
    "saturation_z",
    "saturation_z_f32",
    "stability_test",
    "stability_test_f32",
    "tangent_plane_distance",
    "tangent_plane_distance_f32",
    "translated_volume",
    "translated_volume_f32",
    "wilson_bubble_pressure",
    "wilson_bubble_pressure_f32",
    "wilson_bubble_temperature",
    "wilson_bubble_temperature_f32",
    "wilson_dew_pressure",
    "wilson_dew_pressure_f32",
    "wilson_dew_temperature",
    "wilson_dew_temperature_f32",
    "wilson_flash",
    "wilson_flash_f32",
    "wilson_k",
    "wilson_k_f32",
    "wilson_ln_k",
    "wilson_ln_k_f32",
    "wilson_pressure",
    "wilson_pressure_f32",
    "wilson_vapor_fraction",
    "wilson_vapor_fraction_f32",
    "z_phase",
    "z_phase_f32",
    "z_roots",
    "z_roots_f32",
]

def omega_a(family: int) -> float: ...
def omega_a_f32(family: int) -> float: ...
def omega_b(family: int) -> float: ...
def omega_b_f32(family: int) -> float: ...
def m_factor(family: int, omega: float) -> float: ...
def m_factor_f32(family: int, omega: float) -> float: ...
def alpha(family: int, omega: float, tr: float) -> float: ...
def alpha_f32(family: int, omega: float, tr: float) -> float: ...
def pure_a(family: int, comp: Component, t: float) -> float: ...
def pure_a_f32(family: int, comp: Component, t: float) -> float: ...
def pure_da_dt(family: int, comp: Component, t: float) -> float: ...
def pure_da_dt_f32(family: int, comp: Component, t: float) -> float: ...
def pure_b(family: int, comp: Component) -> float: ...
def pure_b_f32(family: int, comp: Component) -> float: ...
def mixture_params(mix: Mixture, x: list[float], t: float, work: list[float]) -> MixParams: ...
def mixture_params_f32(mix: Mixture, x: list[float], t: float, work: list[float]) -> MixParams: ...
def mixture_d2a_dt2(mix: Mixture, x: list[float], t: float, work: list[float]) -> float: ...
def mixture_d2a_dt2_f32(mix: Mixture, x: list[float], t: float, work: list[float]) -> float: ...
def rachford_rice(z: list[float], k: list[float]) -> float: ...
def rachford_rice_f32(z: list[float], k: list[float]) -> float: ...
def phase_compositions(
    z: list[float], k: list[float], v: float, x: list[float], y: list[float]
) -> None: ...
def phase_compositions_f32(
    z: list[float], k: list[float], v: float, x: list[float], y: list[float]
) -> None: ...
def residual_enthalpy(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float]
) -> float: ...
def residual_enthalpy_f32(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float]
) -> float: ...
def residual_entropy(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float]
) -> float: ...
def residual_entropy_f32(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float]
) -> float: ...
def residual_gibbs(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float]
) -> float: ...
def residual_gibbs_f32(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float]
) -> float: ...
def z_roots(family: int, a: float, b: float) -> Roots: ...
def z_roots_f32(family: int, a: float, b: float) -> Roots: ...
def z_phase(family: int, a: float, b: float, phase: int) -> float: ...
def z_phase_f32(family: int, a: float, b: float, phase: int) -> float: ...
def pressure(mix: Mixture, x: list[float], t: float, v: float, work: list[float]) -> float: ...
def pressure_f32(mix: Mixture, x: list[float], t: float, v: float, work: list[float]) -> float: ...
def translated_volume(x: list[float], c: list[float], v: float) -> float: ...
def translated_volume_f32(x: list[float], c: list[float], v: float) -> float: ...
def ln_phi_shift(c: float, t: float, p: float) -> float: ...
def ln_phi_shift_f32(c: float, t: float, p: float) -> float: ...
def wilson_k(comp: Component, t: float, p: float) -> float: ...
def wilson_k_f32(comp: Component, t: float, p: float) -> float: ...
def wilson_ln_k(comp: Component, t: float, p: float) -> float: ...
def wilson_ln_k_f32(comp: Component, t: float, p: float) -> float: ...
def wilson_pressure(comp: Component, t: float) -> float: ...
def wilson_pressure_f32(comp: Component, t: float) -> float: ...
def wilson_bubble_pressure(comps: tuple[Component, ...], x: list[float], t: float) -> float: ...
def wilson_bubble_pressure_f32(comps: tuple[Component, ...], x: list[float], t: float) -> float: ...
def wilson_dew_pressure(comps: tuple[Component, ...], y: list[float], t: float) -> float: ...
def wilson_dew_pressure_f32(comps: tuple[Component, ...], y: list[float], t: float) -> float: ...
def wilson_bubble_temperature(comps: tuple[Component, ...], x: list[float], p: float) -> float: ...
def wilson_bubble_temperature_f32(
    comps: tuple[Component, ...], x: list[float], p: float
) -> float: ...
def wilson_dew_temperature(comps: tuple[Component, ...], y: list[float], p: float) -> float: ...
def wilson_dew_temperature_f32(comps: tuple[Component, ...], y: list[float], p: float) -> float: ...
def wilson_vapor_fraction(
    comps: tuple[Component, ...], z: list[float], t: float, p: float, k: list[float]
) -> float: ...
def wilson_vapor_fraction_f32(
    comps: tuple[Component, ...], z: list[float], t: float, p: float, k: list[float]
) -> float: ...
def wilson_flash(
    comps: tuple[Component, ...],
    z: list[float],
    t: float,
    p: float,
    k: list[float],
    x: list[float],
    y: list[float],
) -> float: ...
def wilson_flash_f32(
    comps: tuple[Component, ...],
    z: list[float],
    t: float,
    p: float,
    k: list[float],
    x: list[float],
    y: list[float],
) -> float: ...
def ln_phi(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float], out: list[float]
) -> None: ...
def ln_phi_f32(
    mix: Mixture, x: list[float], t: float, p: float, z: float, work: list[float], out: list[float]
) -> None: ...
def tangent_plane_distance(
    mix: Mixture, z: list[float], w: list[float], t: float, p: float, work: list[float]
) -> float: ...
def tangent_plane_distance_f32(
    mix: Mixture, z: list[float], w: list[float], t: float, p: float, work: list[float]
) -> float: ...
def stability_test(
    mix: Mixture, z: list[float], t: float, p: float, work: list[float], out: list[float]
) -> float: ...
def stability_test_f32(
    mix: Mixture, z: list[float], t: float, p: float, work: list[float], out: list[float]
) -> float: ...
def saturation_pressure(family: int, comp: Component, t: float) -> float: ...
def saturation_pressure_f32(family: int, comp: Component, t: float) -> float: ...
def saturation_z(family: int, comp: Component, t: float) -> tuple[float, float]: ...
def saturation_z_f32(family: int, comp: Component, t: float) -> tuple[float, float]: ...
def saturation_temperature(family: int, comp: Component, p: float) -> float: ...
def saturation_temperature_f32(family: int, comp: Component, p: float) -> float: ...
def bubble_pressure(
    mix: Mixture, x: list[float], t: float, work: list[float], y: list[float]
) -> float: ...
def bubble_pressure_f32(
    mix: Mixture, x: list[float], t: float, work: list[float], y: list[float]
) -> float: ...
def dew_pressure(
    mix: Mixture, y: list[float], t: float, work: list[float], x: list[float]
) -> float: ...
def dew_pressure_f32(
    mix: Mixture, y: list[float], t: float, work: list[float], x: list[float]
) -> float: ...
def pt_flash(
    mix: Mixture,
    z: list[float],
    t: float,
    p: float,
    work: list[float],
    x: list[float],
    y: list[float],
) -> Flash: ...
def pt_flash_f32(
    mix: Mixture,
    z: list[float],
    t: float,
    p: float,
    work: list[float],
    x: list[float],
    y: list[float],
) -> Flash: ...
