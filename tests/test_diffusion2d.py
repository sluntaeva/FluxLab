"""Analytic, geometric and conservation verification of Cartesian diffusion."""

import numpy as np
import pytest

from src.mesh.mesh2d import Mesh2D
from src.solver.diffusion2d import solve_diffusion2d


def test_geometry():
    mesh = Mesh2D(2, 3, 4, 3)
    assert (mesh.dx, mesh.dy) == (.5, 1)
    assert mesh.X.shape == (3, 4)
    np.testing.assert_allclose(mesh.x_faces, [0, .5, 1, 1.5, 2])
    np.testing.assert_allclose(mesh.y_centers, [.5, 1.5, 2.5])
    np.testing.assert_allclose(mesh.X[0], [.25, .75, 1.25, 1.75])
    assert mesh.cell_volume*mesh.nx*mesh.ny == pytest.approx(6)


@pytest.mark.parametrize("nx,ny", [(1, 1), (1, 5), (5, 1), (7, 4)])
def test_affine_solution(nx, ny):
    mesh = Mesh2D(2, 3, nx, ny)
    result = solve_diffusion2d(mesh, .7, 1+3*mesh.y_centers,
        5+3*mesh.y_centers, 1+2*mesh.x_centers, 10+2*mesh.x_centers)
    np.testing.assert_allclose(result, 1+2*mesh.X+3*mesh.Y, atol=1e-12)


def test_second_order_convergence():
    errors = []
    for n in (8, 16, 32):
        mesh = Mesh2D(2, 1, n, n)
        exact = np.sin(np.pi*mesh.X/2)*np.sin(np.pi*mesh.Y)
        result = solve_diffusion2d(mesh, .3, 0, 0, 0, 0, .3*1.25*np.pi**2*exact)
        errors.append(np.max(abs(result-exact)))
    assert 3.8 < errors[-2]/errors[-1] < 4.2


def test_local_and_global_balance():
    mesh = Mesh2D(2, 1, 7, 5)
    D, source = .3, 2.
    values = solve_diffusion2d(mesh, D, 1, 2, 3, 4, source)
    gx, gy = D*mesh.dy/mesh.dx, D*mesh.dx/mesh.dy
    out = np.zeros_like(values)
    horizontal = gx*(values[:, :-1]-values[:, 1:])
    vertical = gy*(values[:-1]-values[1:])
    out[:, :-1] += horizontal
    out[:, 1:] -= horizontal
    out[:-1] += vertical
    out[1:] -= vertical
    out[:, 0] += 2*gx*(values[:, 0]-1)
    out[:, -1] += 2*gx*(values[:, -1]-2)
    out[0] += 2*gy*(values[0]-3)
    out[-1] += 2*gy*(values[-1]-4)
    np.testing.assert_allclose(out, source*mesh.cell_volume, atol=1e-12)
    assert out.sum() == pytest.approx(source*2)


@pytest.mark.parametrize("arguments,error", [((0, 1, 2, 2), ValueError),
    ((1, -1, 2, 2), ValueError), ((1, 1, 0, 2), ValueError),
    ((1, 1, 2.5, 2), TypeError), ((np.inf, 1, 2, 2), ValueError)])
def test_invalid_mesh(arguments, error):
    with pytest.raises(error):
        Mesh2D(*arguments)


@pytest.mark.parametrize("D,left,source,error", [(0, 0, 0, ValueError),
    (True, 0, 0, TypeError), (1, [1, 2, 3], 0, ValueError),
    (1, np.nan, 0, ValueError), (1, 0, [[1]], ValueError),
    (1, "0", 0, TypeError)])
def test_invalid_solver(D, left, source, error):
    with pytest.raises(error):
        solve_diffusion2d(Mesh2D(1, 1, 2, 2), D, left, 0, 0, 0, source)
