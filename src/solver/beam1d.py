"""Linear Euler-Bernoulli bending of a simply supported prismatic beam."""

from dataclasses import dataclass
from math import factorial
from numbers import Integral, Real

import numpy as np
from numpy.typing import NDArray


def _finite(name: str, value: float, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be real")
    if not np.isfinite(value) or (positive and value <= 0):
        raise ValueError(f"{name} must be finite" + (" and positive" if positive else ""))
    return float(value)


def tube_properties(width: float, height: float, thickness: float) -> tuple[float, float]:
    """Return area [m^2] and bending inertia [m^4] for a sharp-corner tube."""
    b = _finite("width", width, True)
    h = _finite("height", height, True)
    t = _finite("thickness", thickness, True)
    if 2 * t >= min(b, h):
        raise ValueError("thickness must leave a hollow interior")
    return b * h - (b - 2*t) * (h - 2*t), (b*h**3 - (b-2*t)*(h-2*t)**3)/12


@dataclass(frozen=True)
class BeamResult:
    """Sampled diagrams in SI units; downward load and deflection are positive.

    Shear at a point force is the right-hand value. Moment is sagging positive.
    Rotation is the derivative of downward deflection, in radians.
    """

    x: NDArray[np.float64]
    shear: NDArray[np.float64]
    moment: NDArray[np.float64]
    rotation: NDArray[np.float64]
    deflection: NDArray[np.float64]
    reaction_left: float
    reaction_right: float
    moment_left: float = 0.0
    moment_right: float = 0.0


def solve_beam(
    length: float, young_modulus: float, inertia: float,
    point_loads: tuple[tuple[float, float], ...] = (),
    distributed_load: float = 0.0, n_points: int = 1001,
    left_support: str = "pin", right_support: str = "roller",
) -> BeamResult:
    """Solve a beam with end supports, (position [m], force [N]) loads and q [N/m].

    Signed downward loads are allowed. EI is constant. Exact Macaulay
    expressions are sampled, including all force locations. Shear values at
    endpoints represent sections just inside the span (excluding support jumps).
    """
    L = _finite("length", length, True)
    E = _finite("young_modulus", young_modulus, True)
    I = _finite("inertia", inertia, True)
    q = _finite("distributed_load", distributed_load)
    if isinstance(n_points, bool) or not isinstance(n_points, Integral):
        raise TypeError("n_points must be an integer")
    if n_points < 2:
        raise ValueError("n_points must be at least two")
    loads = []
    for position, force in point_loads:
        a = _finite("position", position)
        force = _finite("force", force)
        if not 0 <= a <= L:
            raise ValueError("point load must lie on the beam")
        loads.append((a, force))
    supports = (left_support, right_support)
    if any(s not in {"pin", "roller", "fixed", "free"} for s in supports):
        raise ValueError("supports must be pin, roller, fixed or free")
    # Solve four integration constants using dimensionless coordinate z=x/L.
    # F=-EI*w/L^2; its second derivative is M. Unknowns: d,c,m,r.
    rows, rhs = [], []
    for z, support in zip((0., 1.), supports, strict=True):
        conditions = {"fixed": (0, 1), "pin": (0, 2),
                      "roller": (0, 2), "free": (2, 3)}[support]
        for order in conditions:
            basis = ([1, z, z*z/2, z**3/6], [0, 1, z, z*z/2],
                     [0, 0, 1, z], [0, 0, 0, 1])[order]
            value = -q*L**2*z**(4-order)/factorial(4-order)
            for a, force in loads:
                offset = z-a/L
                if offset >= 0 and not (z == 0 and order == 3):
                    value -= force*L*offset**(3-order)/factorial(3-order)
            rows.append(basis)
            rhs.append(-value)
    try:
        d, c, m, r = np.linalg.solve(rows, rhs)
    except np.linalg.LinAlgError as error:
        raise ValueError("unstable support arrangement") from error
    left = r/L
    right = q*L + sum(force for _, force in loads)-left
    x = np.unique(np.r_[np.linspace(0, L, n_points), [a for a, _ in loads]])
    z = x/L
    shear = left-q*x
    moment = m+r*z-q*x**2/2
    slope = c+m*z+r*z*z/2-q*L**2*z**3/6
    displacement = d+c*z+m*z*z/2+r*z**3/6-q*L**2*z**4/24
    for a, force in loads:
        offset = np.maximum(z-a/L, 0)
        shear -= force * ((x >= a) & ((a < L) | (x < L)))
        moment -= force*L*offset
        slope -= force*L*offset**2/2
        displacement -= force*L*offset**3/6
    return BeamResult(x, shear, moment, -slope*L/(E*I),
                      -displacement*L**2/(E*I), left, right,
                      -m, float(moment[-1]))
