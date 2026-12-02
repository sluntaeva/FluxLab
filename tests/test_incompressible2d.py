"""Verify compatible projection, mass conservation and viscous decay."""

import numpy as np
import pytest

from src.mesh.mesh2d import Mesh2D
from src.solver.incompressible2d import divergence, project_velocity, step_stokes2d


@pytest.mark.parametrize("nx,ny", [(1, 1), (1, 7), (8, 1), (13, 9)])
def test_projection(nx, ny):
    mesh = Mesh2D(2, 1, nx, ny)
    rng = np.random.default_rng(42)
    u, v = rng.normal(size=(2, ny, nx))
    saved = u.copy()
    result = project_velocity(mesh, u, v, .03, 1.2)
    np.testing.assert_allclose(divergence(mesh, result.u, result.v), 0, atol=1e-12)
    assert result.pressure.mean() == pytest.approx(0, abs=1e-12)
    assert result.u.mean() == pytest.approx(u.mean())
    assert result.v.mean() == pytest.approx(v.mean())
    assert np.sum(result.u**2+result.v**2) <= np.sum(u**2+v**2)+1e-12
    np.testing.assert_array_equal(u, saved)
    again = project_velocity(mesh, result.u, result.v, .03)
    np.testing.assert_allclose(again.u, result.u, atol=1e-12)


def test_known_pressure_gradient():
    mesh = Mesh2D(2, 1, 16, 12)
    p = np.cos(np.pi*mesh.X)*np.sin(2*np.pi*mesh.Y)
    dt, rho = .02, 1.3
    u = dt/rho*(p-np.roll(p, 1, axis=1))/mesh.dx
    v = dt/rho*(p-np.roll(p, 1, axis=0))/mesh.dy
    result = project_velocity(mesh, u, v, dt, rho)
    np.testing.assert_allclose(result.pressure, p, atol=1e-12)
    np.testing.assert_allclose(result.u, 0, atol=1e-12)
    np.testing.assert_allclose(result.v, 0, atol=1e-12)


def test_constant_flow():
    mesh = Mesh2D(1, 2, 8, 6)
    result = step_stokes2d(mesh, np.ones((6, 8))*3, np.ones((6, 8))*-2, .001, .1)
    np.testing.assert_allclose(result.u, 3)
    np.testing.assert_allclose(result.v, -2)


def test_vortex_decay_convergence():
    errors = []
    for n in (12, 24, 48):
        mesh = Mesh2D(1, 1, n, n)
        xu, yu = np.meshgrid(mesh.x_faces[:-1], mesh.y_centers)
        xv, yv = np.meshgrid(mesh.x_centers, mesh.y_faces[:-1])
        initial_u = np.sin(2*np.pi*xu)*np.cos(2*np.pi*yu)
        initial_v = -np.cos(2*np.pi*xv)*np.sin(2*np.pi*yv)
        u, v = initial_u.copy(), initial_v.copy()
        nu, end, steps = .01, .1, n*n//4
        dt = end/steps
        for _ in range(steps):
            result = step_stokes2d(mesh, u, v, dt, nu)
            u, v = result.u, result.v
        decay = np.exp(-8*np.pi**2*nu*end)
        errors.append(np.max(abs(u-initial_u*decay)))
        np.testing.assert_allclose(divergence(mesh, u, v), 0, atol=1e-11)
    assert 3.8 < errors[-2]/errors[-1] < 4.2


@pytest.mark.parametrize("dt,nu", [(0, .1), (-1, .1), (.1, -1),
                                   (np.inf, .1), (1, 1)])
def test_invalid_step(dt, nu):
    with pytest.raises(ValueError):
        step_stokes2d(Mesh2D(1, 1, 4, 4), np.zeros((4, 4)), np.zeros((4, 4)), dt, nu)


@pytest.mark.parametrize("value,error", [(np.zeros((2, 3)), ValueError),
    (np.full((2, 2), np.nan), ValueError), (np.ones((2, 2), dtype=complex), TypeError)])
def test_invalid_velocity(value, error):
    with pytest.raises(error):
        project_velocity(Mesh2D(1, 1, 2, 2), value, np.zeros((2, 2)), .1)


@pytest.mark.parametrize("rho,error", [(0, ValueError), (np.nan, ValueError),
                                      (True, TypeError)])
def test_invalid_density(rho, error):
    with pytest.raises(error):
        project_velocity(Mesh2D(1, 1, 2, 2), np.zeros((2, 2)), np.zeros((2, 2)), .1, rho)
