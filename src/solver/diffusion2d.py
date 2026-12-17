"""Sparse finite-volume solution of -div(D grad(phi)) = source."""

from numbers import Real

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from src.mesh.mesh2d import Mesh2D
from src.solver.heat1d import HeatFluxBC, TemperatureBC


def _field(value: ArrayLike, shape: tuple[int, ...], name: str) -> NDArray[np.float64]:
    raw = np.asarray(value)
    if raw.dtype.kind not in "fiu":
        raise TypeError(f"{name} must contain real numeric values")
    if raw.ndim != 0 and raw.shape != shape:
        raise ValueError(f"{name} must be scalar or have shape {shape}")
    result = np.broadcast_to(np.asarray(raw, dtype=float), shape)
    if not np.all(np.isfinite(result)):
        raise ValueError(f"{name} must be finite")
    return result


def solve_diffusion2d_bc(
    mesh: Mesh2D, diffusivity: float, left: ArrayLike, right: ArrayLike,
    bottom: ArrayLike, top: ArrayLike, source: ArrayLike = 0.0,
) -> NDArray[np.float64]:
    """Return phi with TemperatureBC or outward HeatFluxBC on each side.

    Left/right arrays have shape (ny,), bottom/top (nx,), and source
    (ny,nx). Each may instead be scalar. Source is per unit volume;
    positive source produces positive phi for zero boundary values.
    Constant positive diffusivity and unit out-of-plane depth are assumed.
    """
    if not isinstance(mesh, Mesh2D):
        raise TypeError("mesh must be a Mesh2D")
    if isinstance(diffusivity, bool) or not isinstance(diffusivity, Real):
        raise TypeError("diffusivity must be real")
    if not np.isfinite(diffusivity) or diffusivity <= 0:
        raise ValueError("diffusivity must be positive and finite")
    nx, ny = mesh.nx, mesh.ny
    boundaries = (left, right, bottom, top)
    if any(not isinstance(bc, (TemperatureBC, HeatFluxBC)) for bc in boundaries):
        raise TypeError("Every side must be TemperatureBC or HeatFluxBC")
    if not any(isinstance(bc, TemperatureBC) for bc in boundaries):
        raise ValueError("At least one prescribed temperature is required for a unique solution")
    sides = tuple(_field(bc.value, shape, name) for bc, shape, name in zip(
        boundaries, ((ny,), (ny,), (nx,), (nx,)),
        ("left", "right", "bottom", "top"), strict=True))
    rhs = (_field(source, (ny, nx), "source")*mesh.cell_volume).ravel().copy()
    gx = diffusivity*mesh.dy/mesh.dx
    gy = diffusivity*mesh.dx/mesh.dy
    if not np.all(np.isfinite([gx, gy])) or min(gx, gy) <= 0:
        raise ValueError("face conductance exceeds floating-point limits")
    rows, cols, data = [], [], []
    for j in range(ny):
        for i in range(nx):
            index = j*nx+i
            diagonal = 0.0
            for side, (inside, neighbor, g, boundary) in enumerate((
                (i > 0, index-1, gx, sides[0][j]),
                (i < nx-1, index+1, gx, sides[1][j]),
                (j > 0, index-nx, gy, sides[2][i]),
                (j < ny-1, index+nx, gy, sides[3][i]),
            )):
                if inside:
                    diagonal += g
                    rows.append(index)
                    cols.append(neighbor)
                    data.append(-g)
                elif isinstance(boundaries[side], TemperatureBC):
                    diagonal += 2*g
                    rhs[index] += 2*g*boundary
                else:
                    area = mesh.dy if side < 2 else mesh.dx
                    rhs[index] -= boundary*area
            rows.append(index)
            cols.append(index)
            data.append(diagonal)
    matrix = coo_matrix((data, (rows, cols)), shape=(nx*ny, nx*ny)).tocsr()
    return np.asarray(spsolve(matrix, rhs)).reshape(ny, nx)


def solve_diffusion2d(
    mesh: Mesh2D, diffusivity: float, left: ArrayLike, right: ArrayLike,
    bottom: ArrayLike, top: ArrayLike, source: ArrayLike = 0.0,
) -> NDArray[np.float64]:
    """Compatibility wrapper for prescribed scalar values on all sides."""
    return solve_diffusion2d_bc(mesh, diffusivity, TemperatureBC(left), TemperatureBC(right),
                                TemperatureBC(bottom), TemperatureBC(top), source)
