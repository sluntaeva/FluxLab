"""Steady 1D conduction with constant conductivity and no heat sources."""

from dataclasses import dataclass
from numbers import Real

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import solve_banded

from src.mesh.mesh1d import Mesh1D


@dataclass(frozen=True)
class TemperatureBC:
    """Prescribed face temperature in a consistent temperature scale."""

    value: float


@dataclass(frozen=True)
class HeatFluxBC:
    """Outward heat flux density [W/m^2]; zero means insulation.

    Positive values remove heat from the domain at either end.
    """

    value: float = 0.0


BoundaryCondition = TemperatureBC | HeatFluxBC


def solve_heat1d_bc(
    mesh: Mesh1D, conductivity: float,
    left: BoundaryCondition, right: BoundaryCondition,
) -> NDArray[np.float64]:
    """Solve constant-k, source-free steady conduction with face conditions.

    At least one face temperature is required for a unique solution.
    Two flux conditions are rejected: they are inconsistent when their sum
    is nonzero and underdetermined otherwise. No reference is silently chosen.
    """
    if not isinstance(mesh, Mesh1D):
        raise TypeError("mesh must be a Mesh1D")
    for boundary in (left, right):
        if not isinstance(boundary, (TemperatureBC, HeatFluxBC)):
            raise TypeError("boundary must be TemperatureBC or HeatFluxBC")
    for name, value in (("conductivity", conductivity),
                        ("left boundary", left.value), ("right boundary", right.value)):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError(f"{name} must be a real number")
        if not np.isfinite(value):
            raise ValueError(f"{name} must be finite")
    if conductivity <= 0:
        raise ValueError("conductivity must be positive")
    if isinstance(left, HeatFluxBC) and isinstance(right, HeatFluxBC):
        if left.value + right.value != 0:
            raise ValueError("outward fluxes must sum to zero without heat sources")
        raise ValueError("two flux conditions require a reference temperature")  # noqa: TRY004 -- valid types, nonunique physical problem
    n = mesh.n_cells
    bands = np.zeros((3, n))
    bands[0, 1:] = -1
    bands[2, :-1] = -1
    bands[1, :] = 2
    # Remove the missing neighbor at each boundary, including both for N=1.
    bands[1, 0] -= 1
    bands[1, -1] -= 1
    rhs = np.zeros(n)
    for index, boundary in ((0, left), (-1, right)):
        if isinstance(boundary, TemperatureBC):
            bands[1, index] += 2
            rhs[index] += 2 * boundary.value
        else:
            rhs[index] -= boundary.value * mesh.dx / conductivity
    return solve_banded((1, 1), bands, rhs)


def solve_heat1d(
    mesh: Mesh1D, conductivity: float, temperature_left: float,
    temperature_right: float,
) -> NDArray[np.float64]:
    """Compatibility wrapper for prescribed temperatures at both faces."""
    return solve_heat1d_bc(mesh, conductivity, TemperatureBC(temperature_left),
                           TemperatureBC(temperature_right))
