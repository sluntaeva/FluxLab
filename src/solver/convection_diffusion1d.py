"""Conservative steady scalar transport with first-order upwind advection."""

from numbers import Real

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import solve_banded

from src.mesh.mesh1d import Mesh1D


def _assemble_transport(
    mesh: Mesh1D, diffusivity: float, velocity: float,
    value_left: float, value_right: float,
) -> tuple[NDArray[np.float64], NDArray[np.float64], float]:
    """Solve d(u*phi - D*dphi/dx)/dx=0 for constant u and positive D.

    Face values are prescribed at both ends. D has units m^2/s, u m/s.
    Interior advection uses the upstream cell; at inflow it uses the
    prescribed boundary value, and at outflow the adjacent cell. Diffusion
    uses half-cell distances at boundaries. There are no volumetric sources.
    """
    if not isinstance(mesh, Mesh1D):
        raise TypeError("mesh must be a Mesh1D")
    for name, value in (("diffusivity", diffusivity), ("velocity", velocity),
                        ("value_left", value_left), ("value_right", value_right)):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError(f"{name} must be a real number")
        if not np.isfinite(value):
            raise ValueError(f"{name} must be finite")
    if diffusivity <= 0:
        raise ValueError("diffusivity must be positive")
    # Scale the flux by max(D/dx, |u|) for well-scaled coefficients.
    diffusion = diffusivity / mesh.dx
    if not np.isfinite(diffusion):
        raise ValueError("D/dx exceeds floating-point range")
    scale = max(diffusion, abs(velocity))
    d, u = diffusion/scale, velocity/scale
    n = mesh.n_cells
    bands = np.zeros((3, n))
    rhs = np.zeros(n)
    a, b = d+max(u, 0), -d+min(u, 0)
    bands[1, :-1] += a
    bands[0, 1:] += b
    bands[2, :-1] -= a
    bands[1, 1:] -= b
    # Left face: J = (2d+u+) phi_left + (u- - 2d) phi_0.
    bands[1, 0] += 2*d-min(u, 0)
    rhs[0] += (2*d+max(u, 0))*value_left
    # Right face: J = (2d+u+) phi_last + (u- - 2d) phi_right.
    bands[1, -1] += 2*d+max(u, 0)
    rhs[-1] += (2*d-min(u, 0))*value_right
    return bands, rhs, scale


def solve_convection_diffusion1d(
    mesh: Mesh1D, diffusivity: float, velocity: float,
    value_left: float, value_right: float,
) -> NDArray[np.float64]:
    """Solve steady constant-coefficient transport with fixed face values."""
    bands, rhs, _ = _assemble_transport(mesh, diffusivity, velocity, value_left, value_right)
    return solve_banded((1, 1), bands, rhs)


def step_convection_diffusion1d(
    mesh: Mesh1D, values: NDArray[np.float64], dt: float,
    diffusivity: float, velocity: float, value_left: float, value_right: float,
) -> NDArray[np.float64]:
    """Advance cell values by one backward-Euler step of duration dt [s].

    Solve dphi/dt + d(u*phi-D*dphi/dx)/dx=0. Boundary face values
    are prescribed at the new time. Input values are not modified.
    Upwind in space and backward Euler in time are both first-order.
    """
    if isinstance(dt, bool) or not isinstance(dt, Real):
        raise TypeError("dt must be a real number")
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError("dt must be positive and finite")
    bands, rhs, scale = _assemble_transport(
        mesh, diffusivity, velocity, value_left, value_right,
    )
    raw = np.asarray(values)
    if raw.dtype.kind not in "fiu":
        raise TypeError("values must contain real numeric values")
    previous = np.asarray(raw, dtype=float)
    if previous.shape != (mesh.n_cells,) or not np.all(np.isfinite(previous)):
        raise ValueError("values must be finite with shape (mesh.n_cells,)")
    storage = mesh.dx / dt / scale
    if not np.isfinite(storage) or storage <= 0:
        raise ValueError("time step exceeds floating-point scaling limits")
    bands[1] += storage
    rhs += storage * previous
    return solve_banded((1, 1), bands, rhs)


def analytical_profile(
    x: NDArray[np.float64], length: float, diffusivity: float,
    velocity: float, value_left: float, value_right: float,
) -> NDArray[np.float64]:
    """Evaluate the exact profile on [0,L] for valid physical parameters.

    Rewrites positive Peclet exponents to avoid overflow. Assumes inputs
    already satisfy the same physical constraints as the solver.
    """
    z = np.asarray(x, dtype=float)/length
    pe = velocity*length/diffusivity
    if pe == 0:
        fraction = z
    elif pe > 0:
        fraction = np.exp(pe*(z-1))*(-np.expm1(-pe*z))/(-np.expm1(-pe))
    else:
        fraction = np.expm1(pe*z)/np.expm1(pe)
    return value_left+(value_right-value_left)*fraction
