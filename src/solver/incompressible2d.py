"""Periodic staggered-grid pressure projection, Stokes and Navier-Stokes flow.

Periodic boundaries only; no walls or inlet/outlet conditions.
"""

from dataclasses import dataclass
from numbers import Real

import numpy as np
from numpy.typing import ArrayLike, NDArray

from src.mesh.mesh2d import Mesh2D


@dataclass(frozen=True)
class FlowState:
    """Periodic face velocities [m/s] and cell pressure [Pa], all (ny,nx).

    u[j,i] is on the west face of cell (j,i), v[j,i] on its south face.
    Opposite boundary faces are identified rather than duplicated.
    """

    u: NDArray[np.float64]
    v: NDArray[np.float64]
    pressure: NDArray[np.float64]


def _scalar(name: str, value: float, allow_zero: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be real")
    if not np.isfinite(value) or value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"{name} must be finite and " +
                         ("nonnegative" if allow_zero else "positive"))
    return float(value)


def _field(mesh: Mesh2D, value: ArrayLike) -> NDArray[np.float64]:
    if not isinstance(mesh, Mesh2D):
        raise TypeError("mesh must be a Mesh2D")
    raw = np.asarray(value)
    if raw.dtype.kind not in "fiu":
        raise TypeError("velocity must contain real numeric values")
    field = np.asarray(raw, dtype=float)
    if field.shape != (mesh.ny, mesh.nx) or not np.all(np.isfinite(field)):
        raise ValueError("velocity must be finite with shape (ny,nx)")
    return field


def divergence(mesh: Mesh2D, u: ArrayLike, v: ArrayLike) -> NDArray[np.float64]:
    """Return cell divergence from shared periodic face fluxes [1/s]."""
    u, v = _field(mesh, u), _field(mesh, v)
    return (np.roll(u, -1, axis=1)-u)/mesh.dx + (np.roll(v, -1, axis=0)-v)/mesh.dy


def project_velocity(
    mesh: Mesh2D, u: ArrayLike, v: ArrayLike, dt: float, density: float = 1.0,
) -> FlowState:
    """Project tentative velocities using a discrete periodic Poisson solve.

    Laplacian(p) = rho/dt * div(u_star), u_new = u_star-dt/rho*grad(p).
    Pressure is fixed to zero mean; it is the pressure for this projection.
    Inputs are not modified. FFT diagonalizes the finite-difference Laplacian,
    not its continuous approximation, so divergence and gradient are compatible.
    """
    u, v = _field(mesh, u), _field(mesh, v)
    dt, rho = _scalar("dt", dt), _scalar("density", density)
    rhs = rho/dt*divergence(mesh, u, v)
    # The periodic flux sum is zero analytically; remove roundoff mean.
    rhs -= rhs.mean()
    kx = np.arange(mesh.nx)
    ky = np.arange(mesh.ny)
    eigenvalues = (-4*np.sin(np.pi*kx/mesh.nx)**2/mesh.dx**2)[None, :] + (
        -4*np.sin(np.pi*ky/mesh.ny)**2/mesh.dy**2)[:, None]
    transformed = np.fft.fft2(rhs)
    eigenvalues[0, 0] = 1
    transformed /= eigenvalues
    transformed[0, 0] = 0
    pressure = np.fft.ifft2(transformed).real
    gx = (pressure-np.roll(pressure, 1, axis=1))/mesh.dx
    gy = (pressure-np.roll(pressure, 1, axis=0))/mesh.dy
    return FlowState(u-dt/rho*gx, v-dt/rho*gy, pressure)


def step_stokes2d(
    mesh: Mesh2D, u: ArrayLike, v: ArrayLike, dt: float,
    viscosity: float, density: float = 1.0,
) -> FlowState:
    """Advance unforced periodic Stokes flow with explicit viscous diffusion.

    viscosity is kinematic nu [m^2/s]. Reject steps above the diffusion
    stability bound: nu*dt*(1/dx^2+1/dy^2) <= 1/2. Then project for div=0.
    There is no nonlinear advection, body force or wall boundary condition.
    """
    u, v = _field(mesh, u), _field(mesh, v)
    dt = _scalar("dt", dt)
    nu = _scalar("viscosity", viscosity, allow_zero=True)
    if nu*dt*(1/mesh.dx**2+1/mesh.dy**2) > .5:
        raise ValueError("dt exceeds the explicit viscous stability bound")

    def diffuse(field: NDArray[np.float64]) -> NDArray[np.float64]:
        laplace = (np.roll(field, -1, axis=1)-2*field+np.roll(field, 1, axis=1))/mesh.dx**2
        laplace += (np.roll(field, -1, axis=0)-2*field+np.roll(field, 1, axis=0))/mesh.dy**2
        return field+nu*dt*laplace

    return project_velocity(mesh, diffuse(u), diffuse(v), dt, density)


def momentum_advection(
    mesh: Mesh2D, u: ArrayLike, v: ArrayLike,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Return conservative centered div(velocity tensor velocity) on MAC faces.

    Shared fluxes on each momentum control volume telescope periodically.
    Second-order centered interpolation is nondissipative; no upwind limiter
    is provided. Input velocities should be discretely divergence-free.
    """
    u, v = _field(mesh, u), _field(mesh, v)
    uc = .5*(u+np.roll(u, -1, axis=1))
    vc = .5*(v+np.roll(v, -1, axis=0))
    # Corner uv flux is shared by both momentum balances.
    uv = .5*(u+np.roll(u, 1, axis=0))*.5*(v+np.roll(v, 1, axis=1))
    ax = (uc**2-np.roll(uc**2, 1, axis=1))/mesh.dx
    ax += (np.roll(uv, -1, axis=0)-uv)/mesh.dy
    ay = (np.roll(uv, -1, axis=1)-uv)/mesh.dx
    ay += (vc**2-np.roll(vc**2, 1, axis=0))/mesh.dy
    return ax, ay


def step_navier_stokes2d(
    mesh: Mesh2D, u: ArrayLike, v: ArrayLike, dt: float,
    viscosity: float, density: float = 1.0,
) -> FlowState:
    """Advance unforced periodic Navier-Stokes using projected SSPRK3.

    Second-order centered spatial fluxes and third-order velocity time
    integration. Returns stage-weighted pressure (step-average approximation,
    not instantaneous end-time pressure). Conservative step restriction:
    dt*(max|u|/dx+max|v|/dy+2nu*(1/dx^2+1/dy^2)) <= 0.5,
    checked at every stage. This is a practical restriction, not a nonlinear
    stability guarantee. Resolve the flow and refine mesh and time step.
    """
    u, v = _field(mesh, u), _field(mesh, v)
    dt, nu = _scalar("dt", dt), _scalar("viscosity", viscosity, allow_zero=True)
    rho = _scalar("density", density)
    initial_div = np.max(np.abs(divergence(mesh, u, v)))
    velocity_scale = max(1., np.max(abs(u))/mesh.dx+np.max(abs(v))/mesh.dy)
    if initial_div > 1e-10*velocity_scale:
        raise ValueError("initial velocity must be divergence-free; project it first")

    def euler(a: NDArray[np.float64], b: NDArray[np.float64]) -> FlowState:
        rate = np.max(abs(a))/mesh.dx+np.max(abs(b))/mesh.dy
        rate += 2*nu*(1/mesh.dx**2+1/mesh.dy**2)
        if dt*rate > .5:
            raise ValueError("dt exceeds the advective-viscous stage restriction")
        ax, ay = momentum_advection(mesh, a, b)

        def laplace(field: NDArray[np.float64]) -> NDArray[np.float64]:
            value = (np.roll(field, -1, axis=1)-2*field+np.roll(field, 1, axis=1))/mesh.dx**2
            return value+(np.roll(field, -1, axis=0)-2*field+np.roll(field, 1, axis=0))/mesh.dy**2

        return project_velocity(mesh, a+dt*(nu*laplace(a)-ax),
                                b+dt*(nu*laplace(b)-ay), dt, rho)

    first = euler(u, v)
    second = euler(first.u, first.v)
    ua, va = .75*u+.25*second.u, .75*v+.25*second.v
    third = euler(ua, va)
    return FlowState(u/3+2*third.u/3, v/3+2*third.v/3,
                     first.pressure/6+second.pressure/6+2*third.pressure/3)
