"""Verify pressure loss, integrated flow and model limits."""

import numpy as np
import pytest

from src.solver.pipe_flow import solve_pipe_flow, solve_pipe_losses


def test_pipe_flow():
    flow_rate = 1/60000
    pipe = solve_pipe_flow(10, .02, .001, 1000, flow_rate)
    assert pipe.pressure_drop == pytest.approx(42.4413181578)
    assert pipe.reynolds == pytest.approx(1061.032954)
    radius = np.linspace(0, pipe.radius, 1001)
    speed = pipe.velocity(radius)
    assert speed[0] == pytest.approx(2*pipe.mean_speed)
    assert speed[-1] == 0
    assert np.trapezoid(2*np.pi*radius*speed, radius) == pytest.approx(flow_rate, rel=2e-6)


def test_pipe_flow_regime_limit():
    with pytest.raises(ValueError, match="2300"):
        solve_pipe_flow(10, .02, .001, 1000, 10/60000)
    assert solve_pipe_flow(10, .02, .001, 1000, 0).pressure_drop == 0



def test_pipe_losses_laminar_matches_poiseuille():
    inputs = (10, .02, .001, 1000, 1/60000)
    loss = solve_pipe_losses(*inputs, .000045, 2)
    assert loss.distributed == pytest.approx(solve_pipe_flow(*inputs).pressure_drop)
    assert loss.local == pytest.approx(1000*loss.mean_speed**2)


def test_pipe_losses_turbulent_and_transitional():
    inputs = (10, .02, .001, 1000, 10/60000)
    smooth = solve_pipe_losses(*inputs, 0, 2)
    rough = solve_pipe_losses(*inputs, .000045, 2)
    assert smooth.friction_factor == pytest.approx(.030411, abs=.0001)
    assert rough.distributed > smooth.distributed
    assert rough.local == smooth.local
    with pytest.raises(ValueError, match="transitional"):
        solve_pipe_losses(10, .02, .001, 1000, 3/60000, 0, 0)
