# Copyright 2026 Kevin J. Rice
from collections.abc import MutableSequence, Sequence
from typing import TypeAlias

from . import _errors, _native
from ._functions import Model as Model

InvalidInputError = _errors.InvalidInputError
Kind = _errors.Kind
LindbladError = _errors.LindbladError
NoValueError = _errors.NoValueError
NullPointerError = _errors.NullPointerError
PanicError = _errors.PanicError
UnknownError = _errors.UnknownError
LibraryNotFoundError = _native.LibraryNotFoundError

C: TypeAlias = Sequence[complex]
B: TypeAlias = MutableSequence[complex]
R: TypeAlias = MutableSequence[float]
BACKEND: str
__version__: str
__all__ = [
    "BACKEND",
    "InvalidInputError",
    "Kind",
    "LibraryNotFoundError",
    "LindbladError",
    "Model",
    "NoValueError",
    "NullPointerError",
    "PanicError",
    "UnknownError",
    "apply_jump",
    "apply_jump_f32",
    "bloch_state",
    "bloch_state_f32",
    "bloch_vector",
    "bloch_vector_f32",
    "coherent_ket",
    "coherent_ket_f32",
    "complex_expm",
    "complex_expm_f32",
    "correlation_series",
    "correlation_series_f32",
    "create",
    "create_f32",
    "destroy",
    "destroy_f32",
    "driven_qubit_steady_state",
    "driven_qubit_steady_state_f32",
    "effective_hamiltonian",
    "effective_hamiltonian_f32",
    "evolve_adaptive",
    "evolve_adaptive_f32",
    "evolve_exact",
    "evolve_exact_f32",
    "evolve_rk4",
    "evolve_rk4_driven",
    "evolve_rk4_driven_f32",
    "evolve_rk4_f32",
    "expectation",
    "expectation_f32",
    "hermitian_eigensystem",
    "hermitian_eigensystem_f32",
    "hermitian_eigenvalues",
    "hermitian_eigenvalues_f32",
    "hermiticity_defect",
    "hermiticity_defect_f32",
    "jump_probabilities",
    "jump_probabilities_f32",
    "jump_trajectory",
    "jump_trajectory_f32",
    "lindblad_rhs",
    "lindblad_rhs_f32",
    "liouvillian",
    "liouvillian_f32",
    "no_jump_evolve",
    "no_jump_evolve_f32",
    "normalize_ket",
    "normalize_ket_f32",
    "number_operator",
    "number_operator_f32",
    "propagator",
    "propagator_f32",
    "purity_of",
    "purity_of_f32",
    "qubit_relaxation",
    "qubit_relaxation_f32",
    "qubit_thermal_relaxation",
    "qubit_thermal_relaxation_f32",
    "spin_lower",
    "spin_lower_f32",
    "spin_raise",
    "spin_raise_f32",
    "spin_x",
    "spin_x_f32",
    "spin_y",
    "spin_y_f32",
    "spin_z",
    "spin_z_f32",
    "state_fidelity",
    "state_fidelity_f32",
    "steady_state",
    "steady_state_f32",
    "thermal_state",
    "thermal_state_f32",
    "trace_distance",
    "trace_distance_f32",
    "trace_of",
    "trace_of_f32",
    "two_time_correlation",
    "two_time_correlation_f32",
    "von_neumann_entropy",
    "von_neumann_entropy_f32",
]

def complex_expm(n: int, a: C, t: float, out: B, work: B) -> None: ...
def complex_expm_f32(n: int, a: C, t: float, out: B, work: B) -> None: ...
def lindblad_rhs(model: Model, rho: C, out: B, work: B) -> None: ...
def lindblad_rhs_f32(model: Model, rho: C, out: B, work: B) -> None: ...
def liouvillian(model: Model, out: B, work: B) -> None: ...
def liouvillian_f32(model: Model, out: B, work: B) -> None: ...
def effective_hamiltonian(model: Model, out: B) -> None: ...
def effective_hamiltonian_f32(model: Model, out: B) -> None: ...
def evolve_adaptive(model: Model, rho0: C, t: float, tol: float, out: B, work: B) -> int: ...
def evolve_adaptive_f32(model: Model, rho0: C, t: float, tol: float, out: B, work: B) -> int: ...
def normalize_ket(d: int, psi: C, out: B) -> float: ...
def normalize_ket_f32(d: int, psi: C, out: B) -> float: ...
def jump_probabilities(model: Model, psi: C, out: R) -> float: ...
def jump_probabilities_f32(model: Model, psi: C, out: R) -> float: ...
def apply_jump(model: Model, which: int, psi: C, out: B) -> None: ...
def apply_jump_f32(model: Model, which: int, psi: C, out: B) -> None: ...
def expectation(d: int, op: C, rho: C) -> complex: ...
def expectation_f32(d: int, op: C, rho: C) -> complex: ...
def trace_of(d: int, a: C) -> complex: ...
def trace_of_f32(d: int, a: C) -> complex: ...
def hermiticity_defect(d: int, a: C) -> float: ...
def hermiticity_defect_f32(d: int, a: C) -> float: ...
def purity_of(d: int, rho: C) -> float: ...
def purity_of_f32(d: int, rho: C) -> float: ...
def hermitian_eigenvalues(d: int, a: C, out: R, work: B) -> None: ...
def hermitian_eigenvalues_f32(d: int, a: C, out: R, work: B) -> None: ...
def von_neumann_entropy(d: int, rho: C, work: B) -> float: ...
def von_neumann_entropy_f32(d: int, rho: C, work: B) -> float: ...
def trace_distance(d: int, rho: C, sigma: C, work: B) -> float: ...
def trace_distance_f32(d: int, rho: C, sigma: C, work: B) -> float: ...
def hermitian_eigensystem(d: int, a: C, values: R, vectors: B, work: B) -> None: ...
def hermitian_eigensystem_f32(d: int, a: C, values: R, vectors: B, work: B) -> None: ...
def state_fidelity(d: int, rho: C, sigma: C, work: B) -> float: ...
def state_fidelity_f32(d: int, rho: C, sigma: C, work: B) -> float: ...
def destroy(d: int, out: B) -> None: ...
def destroy_f32(d: int, out: B) -> None: ...
def create(d: int, out: B) -> None: ...
def create_f32(d: int, out: B) -> None: ...
def number_operator(d: int, out: B) -> None: ...
def number_operator_f32(d: int, out: B) -> None: ...
def thermal_state(d: int, nbar: float, out: B) -> None: ...
def thermal_state_f32(d: int, nbar: float, out: B) -> None: ...
def coherent_ket(d: int, alpha: complex, out: B) -> None: ...
def coherent_ket_f32(d: int, alpha: complex, out: B) -> None: ...
def spin_z(d: int, out: B) -> None: ...
def spin_z_f32(d: int, out: B) -> None: ...
def spin_raise(d: int, out: B) -> None: ...
def spin_raise_f32(d: int, out: B) -> None: ...
def spin_lower(d: int, out: B) -> None: ...
def spin_lower_f32(d: int, out: B) -> None: ...
def spin_x(d: int, out: B) -> None: ...
def spin_x_f32(d: int, out: B) -> None: ...
def spin_y(d: int, out: B) -> None: ...
def spin_y_f32(d: int, out: B) -> None: ...
def propagator(model: Model, t: float, out: B, work: B) -> None: ...
def propagator_f32(model: Model, t: float, out: B, work: B) -> None: ...
def evolve_exact(model: Model, rho0: C, t: float, out: B, work: B) -> None: ...
def evolve_exact_f32(model: Model, rho0: C, t: float, out: B, work: B) -> None: ...
def two_time_correlation(model: Model, a: C, b: C, rho: C, tau: float, work: B) -> complex: ...
def two_time_correlation_f32(model: Model, a: C, b: C, rho: C, tau: float, work: B) -> complex: ...
def correlation_series(model: Model, a: C, b: C, rho: C, dtau: float, out: B, work: B) -> None: ...
def correlation_series_f32(
    model: Model,
    a: C,
    b: C,
    rho: C,
    dtau: float,
    out: B,
    work: B,
) -> None: ...
def evolve_rk4(model: Model, rho0: C, t: float, steps: int, out: B, work: B) -> None: ...
def evolve_rk4_f32(model: Model, rho0: C, t: float, steps: int, out: B, work: B) -> None: ...
def evolve_rk4_driven(
    model: Model,
    h1: C,
    omega: float,
    rho0: C,
    t: float,
    steps: int,
    out: B,
    work: B,
) -> None: ...
def evolve_rk4_driven_f32(
    model: Model,
    h1: C,
    omega: float,
    rho0: C,
    t: float,
    steps: int,
    out: B,
    work: B,
) -> None: ...
def steady_state(model: Model, out: B, work: B) -> None: ...
def steady_state_f32(model: Model, out: B, work: B) -> None: ...
def no_jump_evolve(model: Model, psi: C, t: float, out: B, work: B) -> float: ...
def no_jump_evolve_f32(model: Model, psi: C, t: float, out: B, work: B) -> float: ...
def jump_trajectory(
    model: Model,
    psi0: C,
    t: float,
    uniforms: Sequence[float],
    out: B,
    work: B,
) -> int: ...
def jump_trajectory_f32(
    model: Model,
    psi0: C,
    t: float,
    uniforms: Sequence[float],
    out: B,
    work: B,
) -> int: ...
def qubit_relaxation(
    gamma1: float,
    gamma_phi: float,
    omega: float,
    rho0: C,
    t: float,
    out: B,
) -> None: ...
def qubit_relaxation_f32(
    gamma1: float,
    gamma_phi: float,
    omega: float,
    rho0: C,
    t: float,
    out: B,
) -> None: ...
def driven_qubit_steady_state(
    omega_rabi: float,
    detuning: float,
    gamma1: float,
    gamma_phi: float,
    out: B,
) -> None: ...
def driven_qubit_steady_state_f32(
    omega_rabi: float,
    detuning: float,
    gamma1: float,
    gamma_phi: float,
    out: B,
) -> None: ...
def qubit_thermal_relaxation(
    gamma1: float,
    nbar: float,
    gamma_phi: float,
    omega: float,
    rho0: C,
    t: float,
    out: B,
) -> None: ...
def qubit_thermal_relaxation_f32(
    gamma1: float,
    nbar: float,
    gamma_phi: float,
    omega: float,
    rho0: C,
    t: float,
    out: B,
) -> None: ...
def bloch_vector(rho: C, out: R) -> None: ...
def bloch_vector_f32(rho: C, out: R) -> None: ...
def bloch_state(x: float, y: float, z: float, out: B) -> None: ...
def bloch_state_f32(x: float, y: float, z: float, out: B) -> None: ...
