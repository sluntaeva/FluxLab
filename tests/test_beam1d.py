"""Check beam results against closed-form solutions and equilibrium."""

import numpy as np
import pytest

from src.solver.beam1d import solve_beam, tube_properties


@pytest.mark.parametrize("n", [11, 101])
def test_central_force(n):
    L, E, I, P = 2., 200e9, 3e-7, 1000.
    r = solve_beam(L, E, I, ((L/2, P),), n_points=n)
    assert r.reaction_left == pytest.approx(P/2)
    assert r.reaction_right == pytest.approx(P/2)
    assert max(r.moment) == pytest.approx(P*L/4)
    assert max(r.deflection) == pytest.approx(P*L**3/(48*E*I))
    assert r.rotation[0] == pytest.approx(P*L**2/(16*E*I))
    assert r.rotation[-1] == pytest.approx(-r.rotation[0])
    np.testing.assert_allclose(r.deflection[[0, -1]], 0, atol=1e-14)


def test_uniform_load():
    L, E, I, q = 3., 200e9, 2e-7, 80.
    r = solve_beam(L, E, I, distributed_load=q)
    assert max(r.moment) == pytest.approx(q*L**2/8)
    assert max(r.deflection) == pytest.approx(5*q*L**4/(384*E*I))
    assert r.rotation[0] == pytest.approx(q*L**3/(24*E*I))


def test_offcenter_and_superposition():
    a = solve_beam(3, 1e9, 1e-5, ((0.7, 50),))
    b = solve_beam(3, 1e9, 1e-5, ((0.7, 0),), distributed_load=10)
    c = solve_beam(3, 1e9, 1e-5, ((0.7, 50),), 10)
    assert c.reaction_right == pytest.approx(15 + 50*0.7/3)
    assert c.reaction_left+c.reaction_right == pytest.approx(80)
    # Compare on the shared original uniform sampling grid.
    np.testing.assert_allclose(c.deflection, a.deflection + b.deflection,
                               atol=1e-12)
    np.testing.assert_allclose(c.moment[[0, -1]], 0, atol=1e-12)


def test_tube():
    area, inertia = tube_properties(.04, .06, .003)
    assert area == pytest.approx(.000564)
    assert inertia == pytest.approx(2.73852e-7)


@pytest.mark.parametrize("kwargs", [{"length": 0}, {"young_modulus": -1},
    {"inertia": np.nan}, {"distributed_load": np.inf}, {"point_loads": ((3, 1),)},
    {"n_points": 1}])
def test_invalid_values(kwargs):
    parameters = {"length": 2, "young_modulus": 200e9, "inertia": 1e-7}
    parameters.update(kwargs)
    with pytest.raises(ValueError):
        solve_beam(**parameters)


def test_zero_and_end_loads():
    r = solve_beam(2, 1e9, 1e-5, ((0, 10), (2, 20)))
    np.testing.assert_allclose(r.deflection, 0, atol=1e-14)
    np.testing.assert_allclose(r.moment, 0, atol=1e-14)
    assert (r.reaction_left, r.reaction_right) == (10, 20)


@pytest.mark.parametrize("left,right", [("fixed", "free"), ("free", "fixed")])
def test_cantilever(left, right):
    position = 2 if right == "free" else 0
    r = solve_beam(2, 200e9, 3e-7, ((position, 1000),),
                   left_support=left, right_support=right)
    assert max(abs(r.deflection)) == pytest.approx(1000*2**3/(3*200e9*3e-7))
    assert max(abs(r.rotation)) == pytest.approx(1000*2**2/(2*200e9*3e-7))
    assert max(abs(r.moment)) == pytest.approx(2000)


def test_fixed_ends():
    r = solve_beam(2, 200e9, 3e-7, distributed_load=100,
                   left_support="fixed", right_support="fixed")
    assert max(r.deflection) == pytest.approx(100*2**4/(384*200e9*3e-7))
    np.testing.assert_allclose(r.rotation[[0, -1]], 0, atol=1e-14)
    assert r.moment[0] == pytest.approx(-100*2**2/12)


@pytest.mark.parametrize("supports", [("free", "free"), ("pin", "free"),
                                      ("free", "roller"), ("unknown", "fixed")])
def test_unstable_supports(supports):
    with pytest.raises(ValueError):
        solve_beam(2, 200e9, 3e-7, left_support=supports[0], right_support=supports[1])
