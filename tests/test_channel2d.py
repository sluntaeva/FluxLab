"""Wall projection and plane Poiseuille benchmark verification."""

import numpy as np
import pytest

from src.mesh.mesh2d import Mesh2D
from src.solver.channel2d import (
    channel_divergence,
    project_channel,
    step_channel_stokes,
)


@pytest.mark.parametrize("nx,ny", [(1, 1), (1, 5), (7, 1), (9, 7)])
def test_channel_projection(nx, ny):
    mesh = Mesh2D(2, 1, nx, ny)
    rng = np.random.default_rng(42)
    u, v = rng.normal(size=(ny, nx)), rng.normal(size=(ny+1, nx))
    v[[0, -1]] = 0
    old = u.copy()
    result = project_channel(mesh, u, v, .01)
    np.testing.assert_allclose(channel_divergence(mesh, result.u, result.v), 0, atol=1e-12)
    np.testing.assert_array_equal(result.v[[0, -1]], 0)
    np.testing.assert_array_equal(u, old)
    assert result.pressure.mean() == pytest.approx(0, abs=1e-12)
    assert np.sum(result.u**2)+np.sum(result.v**2) <= np.sum(u**2)+np.sum(v**2)+1e-12


def test_known_pressure():
    mesh = Mesh2D(2, 1, 12, 9)
    p = np.cos(np.pi*mesh.X)*np.cos(np.pi*mesh.Y)
    dt = .01
    u = dt*(p-np.roll(p, 1, axis=1))/mesh.dx
    v = np.zeros((10, 12))
    v[1:-1] = dt*np.diff(p, axis=0)/mesh.dy
    result = project_channel(mesh, u, v, dt)
    np.testing.assert_allclose(result.pressure, p, atol=1e-12)
    np.testing.assert_allclose(result.u, 0, atol=1e-12)
    np.testing.assert_allclose(result.v, 0, atol=1e-12)


def test_poiseuille_spatial_convergence():
    errors = []
    for n in (6, 12, 24):
        mesh = Mesh2D(2, 1, 1, n)
        nu, g = .1, 1.
        exact = g*mesh.y_centers*(1-mesh.y_centers)/(2*nu)
        # The centered wall treatment has a known O(dy^2) offset.
        discrete = exact+g*mesh.dy**2/(8*nu)
        u, v = discrete[:, None], np.zeros((n+1, 1))
        result = step_channel_stokes(mesh, u, v, .001, nu, g)
        np.testing.assert_allclose(result.u[:, 0], discrete, atol=1e-12)
        errors.append(np.max(abs(result.u[:, 0]-exact)))
    assert errors[-2]/errors[-1] == pytest.approx(4)


def test_startup_reaches_poiseuille():
    mesh = Mesh2D(2, 1, 2, 12)
    u, v = np.zeros((12, 2)), np.zeros((13, 2))
    for _ in range(2000):
        state = step_channel_stokes(mesh, u, v, .01, .1, 1)
        u, v = state.u, state.v
    exact = mesh.y_centers*(1-mesh.y_centers)/.2+mesh.dy**2/.8
    np.testing.assert_allclose(u[:, 0], exact, atol=1e-7)
    assert np.all(u > 0)
    np.testing.assert_array_equal(v, 0)


@pytest.mark.parametrize("kind", ["wall", "shape", "nan", "dt"])
def test_invalid_channel(kind):
    mesh = Mesh2D(1, 1, 2, 2)
    u, v = np.zeros((2, 2)), np.zeros((3, 2))
    dt = .001
    if kind == "wall":
        v[0, 0] = 1
    elif kind == "shape":
        u = np.zeros((3, 2))
    elif kind == "nan":
        u[0, 0] = np.nan
    else:
        dt = 100
    with pytest.raises(ValueError):
        step_channel_stokes(mesh, u, v, dt, .1)
