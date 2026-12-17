"""Closed no-slip MAC cavity with a moving top lid and nonlinear momentum."""

from dataclasses import dataclass
from numbers import Real

import numpy as np
from scipy.fft import dctn, idctn

from src.mesh.mesh2d import Mesh2D
from src.solver.incompressible2d import _scalar


@dataclass(frozen=True)
class CavityState:
    """MAC u(ny,nx+1), v(ny+1,nx), pressure(ny,nx), SI units."""

    u: np.ndarray
    v: np.ndarray
    pressure: np.ndarray


def _check(mesh: Mesh2D, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if not isinstance(mesh, Mesh2D) or min(mesh.nx, mesh.ny) < 2:
        raise ValueError("Cavity requires Mesh2D with at least two cells per axis")
    fields = []
    for value, shape in ((u, (mesh.ny, mesh.nx+1)), (v, (mesh.ny+1, mesh.nx))):
        raw = np.asarray(value)
        if raw.dtype.kind not in "fiu":
            raise TypeError("Velocities must be real numeric arrays")
        field = np.asarray(raw, dtype=float)
        if field.shape != shape or not np.all(np.isfinite(field)):
            raise ValueError(f"Velocity must be finite with shape {shape}")
        fields.append(field)
    if np.any(fields[0][:, [0, -1]] != 0) or np.any(fields[1][[0, -1]] != 0):
        raise ValueError("Wall-normal velocity must be zero")
    return fields[0], fields[1]


def cavity_divergence(mesh: Mesh2D, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Shared-face divergence at cell centers."""
    u, v = _check(mesh, u, v)
    return np.diff(u, axis=1)/mesh.dx+np.diff(v, axis=0)/mesh.dy


def project_cavity(
    mesh: Mesh2D, u: np.ndarray, v: np.ndarray, dt: float, density: float = 1.,
) -> CavityState:
    """Discrete Neumann pressure projection, with zero-mean pressure gauge."""
    u, v = _check(mesh, u, v)
    dt, rho = _scalar("dt", dt), _scalar("density", density)
    rhs = rho/dt*cavity_divergence(mesh, u, v)
    rhs -= rhs.mean()
    eigen = (-4*np.sin(np.pi*np.arange(mesh.nx)/(2*mesh.nx))**2/mesh.dx**2)[None, :]
    eigen = eigen+(-4*np.sin(np.pi*np.arange(mesh.ny)/(2*mesh.ny))**2/mesh.dy**2)[:, None]
    transformed = dctn(rhs, type=2, norm="ortho")
    eigen[0, 0] = 1
    transformed /= eigen
    transformed[0, 0] = 0
    pressure = idctn(transformed, type=2, norm="ortho")
    a, b = u.copy(), v.copy()
    a[:, 1:-1] -= dt/rho*np.diff(pressure, axis=1)/mesh.dx
    b[1:-1] -= dt/rho*np.diff(pressure, axis=0)/mesh.dy
    return CavityState(a, b, pressure)


def step_cavity2d(
    mesh: Mesh2D, u: np.ndarray, v: np.ndarray, dt: float, viscosity: float,
    lid_speed: float = 1., density: float = 1.,
) -> CavityState:
    """Projected SSPRK3 with conservative centered MAC advection and viscosity.

    All walls are impermeable. Tangential no-slip uses odd ghost values;
    at the top u_ghost=2*lid_speed-u_inside. Side-wall corner normal u stays
    zero; the ideal lid discontinuity at the two corners is not regularized.
    """
    u, v = _check(mesh, u, v)
    dt, nu = _scalar("dt", dt), _scalar("viscosity", viscosity)
    rho = _scalar("density", density)
    if isinstance(lid_speed, bool) or not isinstance(lid_speed, Real):
        raise TypeError("lid_speed must be real")
    if not np.isfinite(lid_speed):
        raise ValueError("lid_speed must be finite")
    if np.max(abs(cavity_divergence(mesh, u, v))) > 1e-9*max(1., np.max(abs(u))/mesh.dx+np.max(abs(v))/mesh.dy):
        raise ValueError("Initial velocity must be divergence-free")

    def euler(a, b):
        rate = max(np.max(abs(a)), abs(lid_speed))/mesh.dx+np.max(abs(b))/mesh.dy
        rate += 2*nu*(1/mesh.dx**2+1/mesh.dy**2)
        if dt*rate > .4:
            raise ValueError("dt exceeds the advective-viscous cavity restriction")
        uc = .5*(a[:, :-1]+a[:, 1:])
        vc = .5*(b[:-1]+b[1:])
        # uv at corners; zero normal velocity makes every boundary uv zero.
        uv = np.zeros((mesh.ny+1, mesh.nx+1))
        uv[1:-1, 1:-1] = .5*(a[:-1, 1:-1]+a[1:, 1:-1])*.5*(b[1:-1, :-1]+b[1:-1, 1:])
        au = np.diff(uc**2, axis=1)/mesh.dx+np.diff(uv, axis=0)[:, 1:-1]/mesh.dy
        av = np.diff(uv, axis=1)[1:-1]/mesh.dx+np.diff(vc**2, axis=0)/mesh.dy
        pad_u = np.vstack((-a[0:1], a, 2*lid_speed-a[-1:]))
        lap_u = (a[:, 2:]-2*a[:, 1:-1]+a[:, :-2])/mesh.dx**2
        lap_u += (pad_u[2:, 1:-1]-2*a[:, 1:-1]+pad_u[:-2, 1:-1])/mesh.dy**2
        pad_v = np.hstack((-b[:, 0:1], b, -b[:, -1:]))
        lap_v = (pad_v[1:-1, 2:]-2*b[1:-1]+pad_v[1:-1, :-2])/mesh.dx**2
        lap_v += (b[2:]-2*b[1:-1]+b[:-2])/mesh.dy**2
        star_u, star_v = a.copy(), b.copy()
        star_u[:, 1:-1] += dt*(nu*lap_u-au)
        star_v[1:-1] += dt*(nu*lap_v-av)
        return project_cavity(mesh, star_u, star_v, dt, rho)

    first = euler(u, v)
    second = euler(first.u, first.v)
    third = euler(.75*u+.25*second.u, .75*v+.25*second.v)
    return CavityState(u/3+2*third.u/3, v/3+2*third.v/3,
                       first.pressure/6+second.pressure/6+2*third.pressure/3)
