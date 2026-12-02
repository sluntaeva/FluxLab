"""Unsteady Stokes flow: periodic x, stationary no-slip walls in y.

This channel benchmark intentionally omits nonlinear advection. The periodic
Navier-Stokes solver remains separate until wall advection is verified.
"""

from dataclasses import dataclass
from numbers import Real

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.fft import dct, fft, idct, ifft

from src.mesh.mesh2d import Mesh2D
from src.solver.incompressible2d import _scalar


@dataclass(frozen=True)
class ChannelState:
    """u: (ny,nx), v: (ny+1,nx), cell pressure: (ny,nx), SI units.

    u lives on west faces; v on south faces including both wall faces.
    Pressure is the periodic perturbation; driving is a body acceleration.
    """

    u: NDArray[np.float64]
    v: NDArray[np.float64]
    pressure: NDArray[np.float64]


def _velocities(mesh: Mesh2D, u: ArrayLike, v: ArrayLike) -> tuple:
    if not isinstance(mesh, Mesh2D):
        raise TypeError("mesh must be Mesh2D")
    fields = []
    for value, shape in ((u, (mesh.ny, mesh.nx)), (v, (mesh.ny+1, mesh.nx))):
        raw = np.asarray(value)
        if raw.dtype.kind not in "fiu":
            raise TypeError("velocities must be real numeric arrays")
        field = np.asarray(raw, dtype=float)
        if field.shape != shape or not np.all(np.isfinite(field)):
            raise ValueError(f"velocity must be finite with shape {shape}")
        fields.append(field)
    if np.any(fields[1][[0, -1]] != 0):
        raise ValueError("normal velocity at both walls must be zero")
    return tuple(fields)


def channel_divergence(mesh: Mesh2D, u: ArrayLike, v: ArrayLike) -> NDArray[np.float64]:
    """Cell divergence with periodic x and impermeable wall faces."""
    u, v = _velocities(mesh, u, v)
    return (np.roll(u, -1, axis=1)-u)/mesh.dx+np.diff(v, axis=0)/mesh.dy


def project_channel(
    mesh: Mesh2D, u: ArrayLike, v: ArrayLike, dt: float, density: float = 1.,
) -> ChannelState:
    """Compatible pressure projection: periodic x and zero wall-normal gradient.

    FFT in x and orthonormal DCT-II in y diagonalize the discrete Laplacian.
    The pressure mean is fixed to zero. Inputs are preserved.
    """
    u, v = _velocities(mesh, u, v)
    dt, rho = _scalar("dt", dt), _scalar("density", density)
    rhs = rho/dt*channel_divergence(mesh, u, v)
    rhs -= rhs.mean()
    eigenvalues = (-4*np.sin(np.pi*np.arange(mesh.nx)/mesh.nx)**2/mesh.dx**2)[None, :]
    eigenvalues = eigenvalues+(-4*np.sin(np.pi*np.arange(mesh.ny)/(2*mesh.ny))**2/mesh.dy**2)[:, None]
    transformed = dct(fft(rhs, axis=1), type=2, axis=0, norm="ortho")
    eigenvalues[0, 0] = 1
    transformed /= eigenvalues
    transformed[0, 0] = 0
    pressure = ifft(idct(transformed, type=2, axis=0, norm="ortho"), axis=1).real
    gx = (pressure-np.roll(pressure, 1, axis=1))/mesh.dx
    corrected_v = v.copy()
    corrected_v[1:-1] -= dt/rho*np.diff(pressure, axis=0)/mesh.dy
    return ChannelState(u-dt/rho*gx, corrected_v, pressure)


def step_channel_stokes(
    mesh: Mesh2D, u: ArrayLike, v: ArrayLike, dt: float, viscosity: float,
    acceleration: float = 0., density: float = 1.,
) -> ChannelState:
    """Explicit viscous step with axial acceleration and pressure correction.

    Stationary no-slip wall values are imposed with odd tangential ghosts;
    normal velocity is exactly zero on the two wall faces. nu is kinematic.
    This solves linear Stokes flow, not wall-bounded nonlinear Navier-Stokes.
    """
    u, v = _velocities(mesh, u, v)
    dt, nu = _scalar("dt", dt), _scalar("viscosity", viscosity)
    if isinstance(acceleration, bool) or not isinstance(acceleration, Real):
        raise TypeError("acceleration must be real")
    if not np.isfinite(acceleration):
        raise ValueError("acceleration must be finite")
    if dt*nu*(1/mesh.dx**2+1/mesh.dy**2) > .25:
        raise ValueError("dt exceeds the conservative viscous step bound")
    padded = np.vstack((-u[0:1], u, -u[-1:]))
    lap_u = (np.roll(u, -1, axis=1)-2*u+np.roll(u, 1, axis=1))/mesh.dx**2
    lap_u += (padded[2:]-2*u+padded[:-2])/mesh.dy**2
    tentative_u = u+dt*(nu*lap_u+acceleration)
    tentative_v = v.copy()
    lap_v = (np.roll(v[1:-1], -1, axis=1)-2*v[1:-1]
             +np.roll(v[1:-1], 1, axis=1))/mesh.dx**2
    lap_v += (v[2:]-2*v[1:-1]+v[:-2])/mesh.dy**2
    tentative_v[1:-1] += dt*nu*lap_v
    return project_channel(mesh, tentative_u, tentative_v, dt, density)
