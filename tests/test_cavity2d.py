"""Closed-wall pressure projection, lid response and independent Ghia benchmark."""

import numpy as np
import pytest

from benchmarks.cavity_ghia import run
from src.mesh.mesh2d import Mesh2D
from src.solver.cavity2d import cavity_divergence, project_cavity, step_cavity2d


def test_projection_and_pressure_recovery():
    mesh = Mesh2D(2, 1, 9, 7)
    p = np.cos(np.pi*mesh.X/2)*np.cos(np.pi*mesh.Y)
    u, v = np.zeros((7, 10)), np.zeros((8, 9))
    dt, rho = .01, 1.2
    u[:, 1:-1] = dt/rho*np.diff(p, axis=1)/mesh.dx
    v[1:-1] = dt/rho*np.diff(p, axis=0)/mesh.dy
    result = project_cavity(mesh, u, v, dt, rho)
    np.testing.assert_allclose(result.pressure, p, atol=1e-12)
    np.testing.assert_allclose(cavity_divergence(mesh, result.u, result.v), 0, atol=1e-12)
    np.testing.assert_allclose(result.u, 0, atol=1e-12)
    np.testing.assert_allclose(result.v, 0, atol=1e-12)


def test_lid_and_no_slip_and_rest():
    mesh = Mesh2D(1, 1, 8, 8)
    u, v = np.zeros((8, 9)), np.zeros((9, 8))
    rest = step_cavity2d(mesh, u, v, .001, .01, 0)
    np.testing.assert_array_equal(rest.u, 0)
    result = step_cavity2d(mesh, u, v, .001, .01, 1)
    assert np.max(result.u[-1]) > 0
    np.testing.assert_array_equal(result.u[:, [0, -1]], 0)
    np.testing.assert_array_equal(result.v[[0, -1]], 0)
    np.testing.assert_allclose(cavity_divergence(mesh, result.u, result.v), 0, atol=1e-12)
    np.testing.assert_array_equal(u, 0)


def test_ghia_re100_profiles():
    # Coarse-grid regression tolerance; the standalone benchmark refines further.
    _, _, _, error_u, error_v, rate, div = run(24)
    assert error_u < .04
    assert error_v < .04
    assert rate < 1e-5
    assert div < 1e-10


@pytest.mark.parametrize("case", ["large_dt", "nan", "wall", "bad_shape"])
def test_invalid_cavity(case):
    mesh = Mesh2D(1, 1, 8, 8)
    u, v, dt = np.zeros((8, 9)), np.zeros((9, 8)), .001
    if case == "large_dt":
        dt = 1
    elif case == "nan":
        u[0, 0] = np.nan
    elif case == "wall":
        v[0, 0] = 1
    else:
        u = np.zeros((8, 8))
    with pytest.raises(ValueError):
        step_cavity2d(mesh, u, v, dt, .01)
