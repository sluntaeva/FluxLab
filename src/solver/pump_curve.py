"""Find intersections between a tabulated pump curve and pipe demand."""

import numpy as np
from scipy.optimize import brentq

from src.solver.pipe_flow import solve_pipe_losses


def solve_operating_point(pipe, flows, heads, rise, pressure_difference):
    """Use SI inputs and piecewise linear interpolation without extrapolation.

    Pipe contains the constant pipe-loss inputs keyed by their argument names.
    Return the operating flow, head and sampled curves; NaN marks transition.
    """
    flows, heads = np.asarray(flows, dtype=float), np.asarray(heads, dtype=float)
    if (flows.ndim != 1 or len(flows) < 2 or heads.shape != flows.shape
            or not np.all(np.isfinite(flows)) or not np.all(np.isfinite(heads))
            or flows[0] < 0 or np.any(np.diff(flows) <= 0)
            or np.any(heads < 0) or np.any(np.diff(heads) >= 0)):
        raise ValueError("Enter increasing flows and strictly decreasing nonnegative heads")
    weight = pipe["density"] * 9.80665
    static_head = rise + pressure_difference / weight
    if not np.isfinite(static_head):
        raise ValueError("Static head must be finite")
    flow_per_re = np.pi * pipe["diameter"] * pipe["viscosity"] / (4 * pipe["density"])
    laminar_end = 2300 * flow_per_re
    turbulent_start = 4000 * flow_per_re

    def system(flow):
        loss = solve_pipe_losses(**pipe, flow_rate=flow)
        return static_head + (loss.distributed + loss.local) / weight

    def difference(flow):
        return np.interp(flow, flows, heads) - system(flow)

    roots = []
    xs, ys = [], []
    # Leave a gap where the pipe-loss model is undefined. The tiny offset
    # also keeps floating-point rounding from moving a boundary into the gap.
    intervals = ((flows[0], min(flows[-1], laminar_end*(1-1e-12))),
                 (max(flows[0], turbulent_start*(1+1e-12)), flows[-1]))
    for lower, upper in intervals:
        if lower > upper:
            continue
        x = np.linspace(lower, upper, 101)
        xs.extend([*x, np.nan])
        ys.extend([*(system(q) for q in x), np.nan])
        a, b = difference(lower), difference(upper)
        if a == 0:
            roots.append(lower)
        elif b == 0:
            roots.append(upper)
        elif a > 0 > b:
            roots.append(brentq(difference, lower, upper, xtol=1e-16))
    if not roots:
        raise ValueError("No operating point in the supplied curve within the supported flow regimes")
    if len(roots) > 1:
        raise ValueError("Multiple intersections in the supported flow regimes")
    q = roots[0]
    return q, system(q), np.asarray(xs), np.asarray(ys)
