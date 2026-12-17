"""Mixed boundaries, progress, CSV and legacy project integration."""

import json
from itertools import pairwise
from threading import Event

import numpy as np
import pytest

from src.gui.calculations import FORMS, calculate
from src.gui.export import export_csv
from src.gui.projects import load_project, save_project
from src.mesh.mesh2d import Mesh2D
from src.solver.diffusion2d import solve_diffusion2d_bc
from src.solver.heat1d import HeatFluxBC, TemperatureBC


def defaults(kind):
    return {p.key: p.default for p in FORMS[kind]}


@pytest.mark.parametrize("n,m", [(1, 1), (1, 5), (5, 1), (7, 5)])
def test_mixed_2d_exact_and_flux_balance(n, m):
    mesh = Mesh2D(2, 1, n, m)
    values = solve_diffusion2d_bc(mesh, 10, TemperatureBC(100), HeatFluxBC(50),
                                   HeatFluxBC(), HeatFluxBC())
    np.testing.assert_allclose(values, 100-5*mesh.X, atol=1e-10)


def test_all_neumann_rejected():
    with pytest.raises(ValueError, match="unique"):
        solve_diffusion2d_bc(Mesh2D(1, 1, 2, 2), 1, *([HeatFluxBC()]*4))


@pytest.mark.parametrize("kind", ["heat", "diffusion"])
def test_mixed_gui_balance_and_projects(kind, tmp_path):
    values = defaults(kind)
    values.update(right_bc=1, right=50)
    if kind == "diffusion":
        values.update(bottom_bc=2, top_bc=2)
    updates = []
    result = calculate(kind, values, Event(), updates.append)
    assert result["history"][-1]["residual"] < 1e-8
    assert updates[-1]["step"] == updates[-1]["total"]
    path = tmp_path/"bc.json"
    save_project(path, kind, values)
    assert load_project(path) == (kind, values)


@pytest.mark.parametrize("kind", list(FORMS))
def test_csv_matches_result_and_progress(kind, tmp_path):
    values = defaults(kind)
    if "time" in values:
        values["time"] = .01
    updates = []
    result = calculate(kind, values, Event(), updates.append)
    assert updates[-1]["step"] == updates[-1]["total"]
    assert all(a["step"] <= b["step"] for a, b in pairwise(updates))
    path = tmp_path/"results.csv"
    export_csv(path, result)
    data = np.genfromtxt(path, delimiter=",", names=True)
    if kind == "obstacle":
        np.testing.assert_allclose(data["gauge_pressure_Pa"], result["pressure"][~result["solid"]])
    elif kind == "pipe_series":
        np.testing.assert_allclose(data["total_loss_Pa"], result["field"][:, 3])
    elif kind == "pump_point":
        assert data["operating_flow_L_per_min"] == pytest.approx(result["field"][0])
    elif kind == "pump":
        assert data["shaft_power_W"] == pytest.approx(result["shaft_power"])
    elif kind == "pipe_losses":
        assert data["total_Pa"] == pytest.approx(sum(result["field"][:2]))
    elif kind == "pipe":
        np.testing.assert_allclose(data["radius_m"], result["x"])
        np.testing.assert_allclose(data["axial_speed_m_per_s"], result["field"])
    elif kind == "heat":
        np.testing.assert_allclose(data["temperature_C"], result["field"])
        np.testing.assert_allclose(data["x_m"], result["x"])
    elif kind == "diffusion":
        np.testing.assert_allclose(data["temperature_C"], result["field"].ravel())
    else:
        np.testing.assert_allclose(data["u_m_per_s"], result["u"].ravel(), atol=1e-14)
        np.testing.assert_allclose(data["v_m_per_s"], result["v"].ravel(), atol=1e-14)
        np.testing.assert_allclose(data["pressure_step_average_Pa"], result["pressure"].ravel(), atol=1e-14)


def test_legacy_temperature_project(tmp_path):
    parameters = {key: value for key, value in defaults("heat").items() if not key.endswith("_bc")}
    path = tmp_path/"v1.json"
    path.write_text(json.dumps({"format": "FluxLabProject", "version": 1,
        "calculation": "heat", "parameters": parameters}), encoding="utf-8")
    kind, values = load_project(path)
    assert kind == "heat"
    assert values["left_bc"] == values["right_bc"] == 0


def test_2d_two_axis_mixed_balance():
    mesh = Mesh2D(2, 1, 7, 5)
    # T=100+2x+3y; outward flux = -k grad(T).n, k=10.
    result = solve_diffusion2d_bc(mesh, 10, HeatFluxBC(20),
        TemperatureBC(104+3*mesh.y_centers), HeatFluxBC(30), HeatFluxBC(-30))
    np.testing.assert_allclose(result, 100+2*mesh.X+3*mesh.Y, atol=1e-10)



def test_driven_cavity_steady_stop_and_fixed_time():
    values = defaults("cavity")
    values.update(cells=8, tolerance=.01)
    early = calculate("cavity", values, Event())
    assert early["steady"]
    assert 20 < early["steps"] < early["history"][-1]["total"]
    assert early["time"] < values["time"]
    assert early["history"][-1]["residual"] <= values["tolerance"]
    values.update(time=.1, tolerance=0)
    fixed = calculate("cavity", values, Event())
    assert not fixed["steady"]
    assert fixed["time"] == pytest.approx(.1)


def test_legacy_cavity_project_has_fixed_time(tmp_path):
    values = defaults("cavity")
    del values["tolerance"]
    path = tmp_path / "cavity.json"
    path.write_text(json.dumps({"format": "FluxLabProject", "version": 2,
        "calculation": "cavity", "parameters": values}), encoding="utf-8")
    assert load_project(path)[1]["tolerance"] == 0



def test_pump_static_head_and_power():
    values = defaults("pump")
    values.update(flow=0, rise=5, backpressure=0)
    result = calculate("pump", values, Event())
    assert result["head"] == pytest.approx(5)
    assert result["shaft_power"] == 0
    values.update(flow=10, efficiency=50)
    result = calculate("pump", values, Event())
    assert result["hydraulic_power"] == pytest.approx(result["field"][-1]/6000)
    assert result["shaft_power"] == pytest.approx(2*result["hydraulic_power"])
    values.update(rise=-100)
    assert calculate("pump", values, Event())["head"] == 0



def test_pump_curve_intersection_and_no_extrapolation():
    values = defaults("pump_point")
    result = calculate("pump_point", values, Event())
    flow, head, _ = result["field"]
    assert 10 < flow < 20
    assert head == pytest.approx(8-.6*(flow-10))
    duty = defaults("pump")
    duty["flow"] = flow
    np.testing.assert_allclose(calculate("pump", duty, Event())["head"], head)
    values["rise"] = 30
    with pytest.raises(ValueError, match="No operating point"):
        calculate("pump_point", values, Event())



def test_series_equal_sections_and_diameter_change():
    result = calculate("pipe_series", defaults("pipe_series"), Event())
    single = calculate("pipe_losses", defaults("pipe_losses"), Event())
    np.testing.assert_allclose(result["field"][:, 3], single["field"][-1])
    params = defaults("pipe_series")
    params["diameter_2"] = params["diameter_1"]/2
    result = calculate("pipe_series", params, Event())
    assert result["field"][1, 4] == pytest.approx(4*result["field"][0, 4])
    assert result["field"][1, 3] > result["field"][0, 3]



def test_channel_poiseuille_and_obstacle():
    values = defaults("obstacle")
    blocked = calculate("obstacle", values, Event())
    values["diameter"] = 0
    empty = calculate("obstacle", values, Event())
    mesh = empty["mesh"]
    y = mesh.y_centers/mesh.length_y
    exact = 6*values["speed"]*y*(1-y)
    np.testing.assert_allclose(empty["u"][:, mesh.nx//2], exact, atol=.0002)
    exact_drop = 12*1.204*1.5e-5*values["speed"]*(mesh.length_x-mesh.dx)/mesh.length_y**2
    assert empty["pressure"][:, 0].mean() == pytest.approx(exact_drop, rel=.15)
    assert empty["mass_imbalance"] < .02
    assert blocked["mass_imbalance"] < .03
    assert blocked["max_mass_error"] < 1e-12
    assert empty["max_mass_error"] < 1e-12
    assert any(abs(sample["mass_storage"]) > 1e-8 for sample in blocked["history"])
    assert blocked["history"][-1]["time"] == pytest.approx(blocked["time"])
    assert blocked["solid"].any()
    assert np.all(blocked["field"][blocked["solid"]] == 0)
    assert blocked["field"].max() > empty["field"].max()
    assert abs(blocked["pressure"][:, -1]).max() < 1e-14
