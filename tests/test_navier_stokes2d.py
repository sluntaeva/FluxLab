"""Nonlinear transport: conservation and travelling Taylor-Green convergence."""

import numpy as np
import pytest

from src.mesh.mesh2d import Mesh2D
from src.solver.incompressible2d import (
    divergence,
    momentum_advection,
    project_velocity,
    step_navier_stokes2d,
)


def test_conservative_advection_and_energy():
    mesh = Mesh2D(2, 1, 13, 9)
    rng = np.random.default_rng(42)
    initial = rng.normal(size=(2, 9, 13))
    flow = project_velocity(mesh, *initial, .1)
    a, b = momentum_advection(mesh, flow.u, flow.v)
    assert a.sum() == pytest.approx(0, abs=1e-11)
    assert b.sum() == pytest.approx(0, abs=1e-11)
    assert np.sum(flow.u*a+flow.v*b) == pytest.approx(0, abs=1e-10)
    result = step_navier_stokes2d(mesh, flow.u, flow.v, .0001, .01)
    assert result.u.mean() == pytest.approx(flow.u.mean(), abs=1e-12)
    assert result.v.mean() == pytest.approx(flow.v.mean(), abs=1e-12)
    np.testing.assert_allclose(divergence(mesh, result.u, result.v), 0, atol=1e-11)


@pytest.mark.parametrize("boost", [0., .3])
def test_taylor_green_convergence(boost):
    errors, pressure_errors = [], []
    for n in (12, 24, 48):
        mesh = Mesh2D(1, 1, n, n)
        xu, yu = np.meshgrid(mesh.x_faces[:-1], mesh.y_centers)
        xv, yv = np.meshgrid(mesh.x_centers, mesh.y_faces[:-1])
        u = boost+np.sin(2*np.pi*xu)*np.cos(2*np.pi*yu)
        v = -np.cos(2*np.pi*xv)*np.sin(2*np.pi*yv)
        saved = u.copy()
        nu, end, steps = .01, .05, n*2
        dt = end/steps
        for _ in range(steps):
            state = step_navier_stokes2d(mesh, u, v, dt, nu)
            u, v = state.u, state.v
        decay = np.exp(-8*np.pi**2*nu*end)
        exact_u = boost+decay*np.sin(2*np.pi*(xu-boost*end))*np.cos(2*np.pi*yu)
        exact_v = -decay*np.cos(2*np.pi*(xv-boost*end))*np.sin(2*np.pi*yv)
        errors.append(max(np.max(abs(u-exact_u)), np.max(abs(v-exact_v))))
        time = end-dt/2
        exact_p = .25*np.exp(-16*np.pi**2*nu*time)*(np.cos(4*np.pi*(mesh.X-boost*time))
                                                       + np.cos(4*np.pi*mesh.Y))
        pressure_errors.append(np.max(abs(state.pressure-exact_p)))
        assert saved.mean() == pytest.approx(boost)
        np.testing.assert_allclose(divergence(mesh, u, v), 0, atol=1e-11)
    assert 3.5 < errors[-2]/errors[-1] < 4.5
    assert 3.5 < pressure_errors[-2]/pressure_errors[-1] < 4.5


def test_constant_and_preservation():
    mesh = Mesh2D(1, 1, 5, 6)
    u, v = np.ones((6, 5)), np.full((6, 5), -2.)
    result = step_navier_stokes2d(mesh, u, v, .001, 0)
    np.testing.assert_allclose(result.u, 1)
    np.testing.assert_allclose(result.v, -2)
    np.testing.assert_array_equal(u, np.ones((6, 5)))


def test_reject_large_step_and_non_solenoidal_input():
    mesh = Mesh2D(1, 1, 5, 6)
    u, v = np.ones((6, 5)), np.zeros((6, 5))
    with pytest.raises(ValueError, match="restriction"):
        step_navier_stokes2d(mesh, u, v, 1, .01)
    u[0, 0] = 2
    with pytest.raises(ValueError, match="divergence-free"):
        step_navier_stokes2d(mesh, u, v, .001, .01)
