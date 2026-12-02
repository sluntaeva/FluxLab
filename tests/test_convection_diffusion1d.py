"""Verify transport limits, convergence, boundedness and discrete flux balance."""

import numpy as np
import pytest

from src.mesh.mesh1d import Mesh1D
from src.solver.convection_diffusion1d import (
    analytical_profile,
    solve_convection_diffusion1d,
)


@pytest.mark.parametrize("n", [1, 2, 20])
def test_diffusion_limit(n):
    mesh = Mesh1D(2, n)
    result = solve_convection_diffusion1d(mesh, .3, 0, 10, 30)
    np.testing.assert_allclose(result, 10+10*mesh.centers, atol=1e-11)


@pytest.mark.parametrize("u", [-2., 2.])
def test_first_order_convergence(u):
    errors = []
    for n in (40, 80, 160, 320):
        mesh = Mesh1D(1, n)
        result = solve_convection_diffusion1d(mesh, .2, u, 0, 1)
        exact = analytical_profile(mesh.centers, 1, .2, u, 0, 1)
        errors.append(np.mean(abs(result-exact)))
    assert np.all(np.diff(errors) < 0)
    assert 1.7 < errors[-2]/errors[-1] < 2.3


@pytest.mark.parametrize("n", [1, 2, 50])
@pytest.mark.parametrize("u", [-100., -2., 0., 2., 100.])
def test_conservation_and_bounds(n, u):
    mesh = Mesh1D(1, n)
    D, left, right = .2, -3., 7.
    result = solve_convection_diffusion1d(mesh, D, u, left, right)
    assert result.min() >= left-1e-10
    assert result.max() <= right+1e-10
    flux_left = u*(left if u >= 0 else result[0])-2*D*(result[0]-left)/mesh.dx
    flux_right = u*(result[-1] if u >= 0 else right)-2*D*(right-result[-1])/mesh.dx
    flux_inside = u*(result[:-1] if u >= 0 else result[1:])-D*np.diff(result)/mesh.dx
    np.testing.assert_allclose(np.r_[flux_left, flux_inside, flux_right], flux_left,
                               atol=1e-9)


def test_reflection_and_constant_solution():
    mesh = Mesh1D(1, 50)
    a = solve_convection_diffusion1d(mesh, .1, 3, 0, 1)
    b = solve_convection_diffusion1d(mesh, .1, -3, 1, 0)
    np.testing.assert_allclose(a, b[::-1], atol=1e-12)
    np.testing.assert_allclose(solve_convection_diffusion1d(mesh, .1, 3, 5, 5), 5)


@pytest.mark.parametrize("pe", [-1000, -1e-8, 0, 1e-8, 1000])
def test_exact_endpoints(pe):
    values = analytical_profile(np.array([0., .5, 1.]), 1, 1, pe, 2, 8)
    np.testing.assert_allclose(values[[0, -1]], [2, 8])
    assert np.all(np.isfinite(values))


@pytest.mark.parametrize("args,error", [((0, 1, 0, 1), ValueError),
    ((-1, 1, 0, 1), ValueError), ((1, np.inf, 0, 1), ValueError),
    ((1, 1, np.nan, 1), ValueError), ((True, 1, 0, 1), TypeError),
    ((1, "1", 0, 1), TypeError)])
def test_invalid_inputs(args, error):
    with pytest.raises(error):
        solve_convection_diffusion1d(Mesh1D(1, 5), *args)
