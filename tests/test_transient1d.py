"""Verify time accuracy, conservation, limits and input validation."""

import numpy as np
import pytest

from src.mesh.mesh1d import Mesh1D
from src.solver.convection_diffusion1d import (
    solve_convection_diffusion1d,
    step_convection_diffusion1d,
)


@pytest.mark.parametrize("u", [-2., 0., 2.])
@pytest.mark.parametrize("n", [1, 20])
def test_balance_and_input_preservation(u, n):
    mesh = Mesh1D(1, n)
    old = np.linspace(.2, .8, n)
    saved = old.copy()
    dt, D, left, right = .03, .1, 1., 0.
    new = step_convection_diffusion1d(mesh, old, dt, D, u, left, right)
    jl = u*(left if u >= 0 else new[0])-2*D*(new[0]-left)/mesh.dx
    jr = u*(new[-1] if u >= 0 else right)-2*D*(right-new[-1])/mesh.dx
    assert mesh.dx*np.sum(new-old)/dt == pytest.approx(jl-jr, abs=1e-11)
    np.testing.assert_array_equal(old, saved)
    assert new.min() >= 0
    assert new.max() <= 1


def test_first_order_time_convergence():
    mesh = Mesh1D(1, 80)
    initial = np.sin(np.pi*mesh.centers)
    D, end = .1, .2
    eigenvalue = 4*D/mesh.dx**2*np.sin(np.pi/(2*mesh.n_cells))**2
    exact = initial*np.exp(-eigenvalue*end)
    errors = []
    for steps in (10, 20, 40):
        values = initial.copy()
        for _ in range(steps):
            values = step_convection_diffusion1d(mesh, values, end/steps, D, 0, 0, 0)
        errors.append(np.max(abs(values-exact)))
    assert 1.9 < errors[-2]/errors[-1] < 2.1


def test_continuous_diffusion_solution():
    mesh = Mesh1D(1, 100)
    initial = np.sin(np.pi*mesh.centers)
    values = initial.copy()
    for _ in range(100):
        values = step_convection_diffusion1d(mesh, values, .001, .1, 0, 0, 0)
    np.testing.assert_allclose(values, initial*np.exp(-.1*np.pi**2*.1), atol=6e-5)


@pytest.mark.parametrize("u", [-2., 2.])
def test_steady_solution_is_fixed_point(u):
    mesh = Mesh1D(1, 20)
    steady = solve_convection_diffusion1d(mesh, .2, u, 0, 1)
    result = step_convection_diffusion1d(mesh, steady, .7, .2, u, 0, 1)
    np.testing.assert_allclose(result, steady, atol=1e-12)


def test_long_time_limit():
    mesh = Mesh1D(1, 20)
    values = np.zeros(20)
    for _ in range(100):
        values = step_convection_diffusion1d(mesh, values, .2, .2, 1, 0, 1)
    np.testing.assert_allclose(values, solve_convection_diffusion1d(mesh, .2, 1, 0, 1),
                               atol=1e-10)


@pytest.mark.parametrize("dt,error", [(0, ValueError), (-1, ValueError),
    (np.inf, ValueError), (True, TypeError)])
def test_invalid_dt(dt, error):
    with pytest.raises(error):
        step_convection_diffusion1d(Mesh1D(1, 2), np.zeros(2), dt, .1, 1, 0, 1)


@pytest.mark.parametrize("values,error", [([0], ValueError), ([0, np.nan], ValueError),
    ([[0, 1]], ValueError), ([True, False], TypeError), ([1j, 0], TypeError)])
def test_invalid_state(values, error):
    with pytest.raises(error):
        step_convection_diffusion1d(Mesh1D(1, 2), values, .1, .1, 1, 0, 1)
