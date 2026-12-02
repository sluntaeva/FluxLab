"""Analytical and conservation checks for steady conduction."""

import numpy as np
import pytest

from src.mesh.mesh1d import Mesh1D
from src.solver.heat1d import (
    HeatFluxBC,
    TemperatureBC,
    solve_heat1d,
    solve_heat1d_bc,
)


@pytest.mark.parametrize("n", [1, 2, 5, 50])
@pytest.mark.parametrize("ends", [(100, 0), (0, 100), (25, 25), (-30, 70)])
def test_linear_solution_and_conservation(n, ends):
    mesh = Mesh1D(2.5, n)
    left, right = ends
    temperature = solve_heat1d(mesh, 7.0, left, right)
    exact = left + (right - left) * mesh.centers / mesh.length
    np.testing.assert_allclose(temperature, exact, atol=1e-10)
    coordinates = np.r_[0, mesh.centers, mesh.length]
    values = np.r_[left, temperature, right]
    flux = -7 * np.diff(values) / np.diff(coordinates)
    np.testing.assert_allclose(flux, -7 * (right - left) / mesh.length,
                               atol=1e-10)


@pytest.mark.parametrize("k", [0, -1, np.nan, np.inf])
def test_invalid_conductivity(k):
    with pytest.raises(ValueError):
        solve_heat1d(Mesh1D(1, 2), k, 0, 1)


@pytest.mark.parametrize("args", [(True, 0, 1), (1, "0", 1), (1, 0, None)])
def test_invalid_types(args):
    with pytest.raises(TypeError):
        solve_heat1d(Mesh1D(1, 2), *args)


@pytest.mark.parametrize("ends", [(np.nan, 0), (0, np.inf)])
def test_nonfinite_boundaries(ends):
    with pytest.raises(ValueError):
        solve_heat1d(Mesh1D(1, 2), 1, *ends)


@pytest.mark.parametrize("n", [1, 2, 20])
@pytest.mark.parametrize("flux", [-40., 0., 40.])
@pytest.mark.parametrize("flux_on_left", [False, True])
def test_mixed_boundaries(n, flux, flux_on_left):
    mesh = Mesh1D(2, n)
    temperature = TemperatureBC(100)
    flux_bc = HeatFluxBC(flux)
    left, right = (flux_bc, temperature) if flux_on_left else (temperature, flux_bc)
    result = solve_heat1d_bc(mesh, 10, left, right)
    distance = 2-mesh.centers if flux_on_left else mesh.centers
    np.testing.assert_allclose(result, 100-flux*distance/10, atol=1e-10)
    if n > 1:
        flux_x = -10*np.diff(result)/mesh.dx
        np.testing.assert_allclose(flux_x, -flux if flux_on_left else flux, atol=1e-10)


@pytest.mark.parametrize("fluxes", [(0, 0), (10, -10), (10, 0)])
def test_two_flux_conditions(fluxes):
    with pytest.raises(ValueError):
        solve_heat1d_bc(Mesh1D(1, 3), 10, HeatFluxBC(fluxes[0]), HeatFluxBC(fluxes[1]))


@pytest.mark.parametrize("bc,error", [(HeatFluxBC(float("nan")), ValueError),
    (HeatFluxBC(True), TypeError), (HeatFluxBC("1"), TypeError), (None, TypeError)])
def test_invalid_boundary(bc, error):
    with pytest.raises(error):
        solve_heat1d_bc(Mesh1D(1, 3), 10, TemperatureBC(0), bc)
