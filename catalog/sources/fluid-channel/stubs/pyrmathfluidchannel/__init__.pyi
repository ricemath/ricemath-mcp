from collections.abc import MutableSequence, Sequence
from dataclasses import dataclass
from enum import IntEnum
from typing import Literal

from ._native import LibraryNotFoundError as LibraryNotFoundError

__all__ = [
    "Barrel",
    "Culvert",
    "FluidChannelError",
    "InvalidInputError",
    "LibraryNotFoundError",
    "NoConvergenceError",
    "NoValueError",
    "NullPointerError",
    "OutOfRangeError",
    "PanicError",
    "Reach",
    "Section",
    "SectionKind",
    "UnknownError",
    "alternate_depth",
    "alternate_depth_f32",
    "broad_crested_weir_discharge",
    "broad_crested_weir_discharge_f32",
    "centroid_depth",
    "centroid_depth_f32",
    "chezy_coefficient",
    "chezy_coefficient_f32",
    "chezy_discharge",
    "chezy_discharge_f32",
    "chezy_normal_depth",
    "chezy_normal_depth_f32",
    "critical_depth",
    "critical_depth_f32",
    "critical_slope",
    "critical_slope_f32",
    "culvert_full_flow_discharge",
    "culvert_full_flow_discharge_f32",
    "culvert_full_flow_loss",
    "culvert_full_flow_loss_f32",
    "culvert_outlet_control_discharge",
    "culvert_outlet_control_discharge_f32",
    "culvert_outlet_control_headwater",
    "culvert_outlet_control_headwater_f32",
    "direct_step_length",
    "direct_step_length_f32",
    "energy_discharge",
    "energy_discharge_f32",
    "flow_area",
    "flow_area_f32",
    "friction_slope",
    "friction_slope_f32",
    "froude_number",
    "froude_number_f32",
    "gvf_slope",
    "gvf_slope_f32",
    "hydraulic_radius",
    "hydraulic_radius_f32",
    "jump_head_loss",
    "jump_head_loss_f32",
    "manning_discharge",
    "manning_discharge_f32",
    "manning_roughness",
    "manning_roughness_f32",
    "max_discharge_at_energy",
    "max_discharge_at_energy_f32",
    "mean_boundary_shear_stress",
    "mean_boundary_shear_stress_f32",
    "minimum_specific_energy",
    "minimum_specific_energy_f32",
    "normal_depth",
    "normal_depth_f32",
    "profile_class",
    "profile_class_f32",
    "rectangular_weir_discharge",
    "rectangular_weir_discharge_f32",
    "rectangular_weir_head",
    "rectangular_weir_head_f32",
    "sequent_depth",
    "sequent_depth_f32",
    "specific_energy",
    "specific_energy_f32",
    "specific_force",
    "specific_force_f32",
    "standard_step_depth",
    "standard_step_depth_f32",
    "standard_step_profile",
    "standard_step_profile_f32",
    "top_width",
    "top_width_f32",
    "trapezoidal_weir_discharge",
    "trapezoidal_weir_discharge_f32",
    "trapezoidal_weir_head",
    "trapezoidal_weir_head_f32",
    "v_notch_weir_discharge",
    "v_notch_weir_discharge_f32",
    "v_notch_weir_head",
    "v_notch_weir_head_f32",
    "wetted_perimeter",
    "wetted_perimeter_f32",
]
__version__: str
# The layer in use: the compiled pyo3 module, else the ctypes fallback.
BACKEND: Literal["pyo3", "ctypes"]

@dataclass(frozen=True)
class Section:
    width: float = 0.0
    bottom_width: float = 0.0
    side_slope: float = 0.0
    diameter: float = 0.0
    kind: int = 0

@dataclass(frozen=True)
class Reach:
    discharge: float = 0.0
    n: float = 0.0
    slope: float = 0.0
    k: float = 0.0
    g: float = 0.0

@dataclass(frozen=True)
class Culvert:
    diameter: float = 0.0
    span: float = 0.0
    rise: float = 0.0
    length: float = 0.0
    n: float = 0.0
    entrance_loss: float = 0.0
    barrel: int = 0

class SectionKind(IntEnum):
    RECTANGULAR = 0
    TRAPEZOIDAL = 1
    TRIANGULAR = 2
    CIRCULAR = 3

class Barrel(IntEnum):
    CIRCULAR = 0
    BOX = 1

def normal_depth(section: Section, discharge: float, n: float, slope: float, k: float) -> float: ...
def chezy_normal_depth(section: Section, discharge: float, c: float, slope: float) -> float: ...
def culvert_full_flow_loss(culvert: Culvert, discharge: float, k: float, g: float) -> float: ...
def culvert_outlet_control_headwater(
    culvert: Culvert, discharge: float, k: float, g: float, outlet_depth: float, slope: float
) -> float: ...
def flow_area(section: Section, depth: float) -> float: ...
def froude_number(section: Section, depth: float, discharge: float, g: float) -> float: ...
def critical_depth(section: Section, discharge: float, g: float) -> float: ...
def culvert_full_flow_discharge(culvert: Culvert, loss: float, k: float, g: float) -> float: ...
def culvert_outlet_control_discharge(
    culvert: Culvert, headwater: float, k: float, g: float, outlet_depth: float, slope: float
) -> float: ...
def energy_discharge(section: Section, depth: float, energy: float, g: float) -> float: ...
def max_discharge_at_energy(section: Section, energy: float, g: float) -> float: ...

class FluidChannelError(Exception):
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

class InvalidInputError(FluidChannelError, ValueError): ...
class OutOfRangeError(FluidChannelError, ValueError): ...
class NoValueError(FluidChannelError, ArithmeticError): ...
class NoConvergenceError(FluidChannelError, ArithmeticError): ...
class NullPointerError(FluidChannelError, ValueError): ...
class PanicError(FluidChannelError, ArithmeticError): ...
class UnknownError(FluidChannelError): ...

normal_depth_f32 = normal_depth
chezy_normal_depth_f32 = chezy_normal_depth
culvert_full_flow_loss_f32 = culvert_full_flow_loss
culvert_outlet_control_headwater_f32 = culvert_outlet_control_headwater
wetted_perimeter = flow_area
top_width = flow_area
hydraulic_radius = flow_area
centroid_depth = flow_area
flow_area_f32 = flow_area
wetted_perimeter_f32 = flow_area
top_width_f32 = flow_area
hydraulic_radius_f32 = flow_area
centroid_depth_f32 = flow_area
specific_energy = froude_number
alternate_depth = froude_number
specific_force = froude_number
sequent_depth = froude_number
jump_head_loss = froude_number
froude_number_f32 = froude_number
specific_energy_f32 = froude_number
alternate_depth_f32 = froude_number
specific_force_f32 = froude_number
sequent_depth_f32 = froude_number
jump_head_loss_f32 = froude_number
minimum_specific_energy = critical_depth
critical_depth_f32 = critical_depth
minimum_specific_energy_f32 = critical_depth
culvert_full_flow_discharge_f32 = culvert_full_flow_discharge
culvert_outlet_control_discharge_f32 = culvert_outlet_control_discharge
energy_discharge_f32 = energy_discharge
max_discharge_at_energy_f32 = max_discharge_at_energy

def friction_slope(
    section: Section, depth: float, discharge: float, n: float, k: float
) -> float: ...

friction_slope_f32 = friction_slope

def gvf_slope(
    section: Section, depth: float, discharge: float, n: float, slope: float, k: float, g: float
) -> float: ...

gvf_slope_f32 = gvf_slope

def direct_step_length(
    section: Section,
    discharge: float,
    n: float,
    slope: float,
    k: float,
    g: float,
    depths: tuple[float, float],
    steps: int,
) -> float: ...

direct_step_length_f32 = direct_step_length

def profile_class(
    section: Section, depth: float, discharge: float, n: float, slope: float, k: float, g: float
) -> float: ...

profile_class_f32 = profile_class

def standard_step_depth(
    section: Section,
    discharge: float,
    n: float,
    slope: float,
    k: float,
    g: float,
    depth: float,
    dx: float,
) -> float: ...

standard_step_depth_f32 = standard_step_depth

def standard_step_profile(
    section: Section,
    reach: Reach,
    depth: float,
    stations: Sequence[float],
    depths: MutableSequence[float],
) -> None: ...

standard_step_profile_f32 = standard_step_profile

def manning_discharge(
    section: Section, depth: float, n: float, slope: float, k: float
) -> float: ...

manning_discharge_f32 = manning_discharge

def chezy_discharge(section: Section, depth: float, c: float, slope: float) -> float: ...

chezy_discharge_f32 = chezy_discharge

def critical_slope(section: Section, discharge: float, n: float, k: float, g: float) -> float: ...

critical_slope_f32 = critical_slope

def manning_roughness(
    section: Section, depth: float, discharge: float, slope: float, k: float
) -> float: ...

manning_roughness_f32 = manning_roughness

def chezy_coefficient(section: Section, depth: float, discharge: float, slope: float) -> float: ...

chezy_coefficient_f32 = chezy_coefficient

def mean_boundary_shear_stress(
    section: Section, depth: float, slope: float, density: float, g: float
) -> float: ...

mean_boundary_shear_stress_f32 = mean_boundary_shear_stress

def rectangular_weir_discharge(width: float, head: float, cd: float, g: float) -> float: ...

rectangular_weir_discharge_f32 = rectangular_weir_discharge

def v_notch_weir_discharge(angle: float, head: float, cd: float, g: float) -> float: ...

v_notch_weir_discharge_f32 = v_notch_weir_discharge

def broad_crested_weir_discharge(width: float, head: float, cd: float, g: float) -> float: ...

broad_crested_weir_discharge_f32 = broad_crested_weir_discharge

def rectangular_weir_head(width: float, discharge: float, cd: float, g: float) -> float: ...

rectangular_weir_head_f32 = rectangular_weir_head

def trapezoidal_weir_discharge(
    width: float, side_slope: float, head: float, cd: float, g: float
) -> float: ...

trapezoidal_weir_discharge_f32 = trapezoidal_weir_discharge

def trapezoidal_weir_head(
    width: float, side_slope: float, discharge: float, cd: float, g: float
) -> float: ...

trapezoidal_weir_head_f32 = trapezoidal_weir_head

def v_notch_weir_head(angle: float, discharge: float, cd: float, g: float) -> float: ...

v_notch_weir_head_f32 = v_notch_weir_head
