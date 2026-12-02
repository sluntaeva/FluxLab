"""GUI-independent adapters for existing verified numerical solvers."""

from dataclasses import dataclass
from threading import Event

import numpy as np

from src.mesh.mesh1d import Mesh1D
from src.mesh.mesh2d import Mesh2D
from src.solver.channel2d import channel_divergence, step_channel_stokes
from src.solver.diffusion2d import solve_diffusion2d
from src.solver.heat1d import solve_heat1d


@dataclass(frozen=True)
class Parameter:
    """Form metadata: stable key, visible label, default and allowed range."""

    key: str
    label: str
    default: float
    minimum: float
    maximum: float
    integer: bool = False


COMMON = (
    Parameter("length", "Length [m]", 1, .001, 100),
    Parameter("cells", "Cells in x", 40, 2, 200, True),
)
FORMS = {
    "heat": COMMON + (
        Parameter("k", "Conductivity [W/(m K)]", 10, .0001, 10000),
        Parameter("left", "Left temperature [°C]", 100, -273.15, 10000),
        Parameter("right", "Right temperature [°C]", 0, -273.15, 10000),
    ),
    "diffusion": COMMON + (
        Parameter("height", "Height [m]", 1, .001, 100),
        Parameter("rows", "Cells in y", 40, 2, 200, True),
        Parameter("k", "Diffusion coefficient", 1, .0001, 10000),
        Parameter("left", "Left value", 100, -10000, 10000),
        Parameter("right", "Right value", 0, -10000, 10000),
        Parameter("bottom", "Bottom value", 0, -10000, 10000),
        Parameter("top", "Top value", 0, -10000, 10000),
    ),
    "channel": (
        Parameter("length", "Length [m]", 2, .01, 100),
        Parameter("cells", "Cells in x", 16, 2, 64, True),
        Parameter("height", "Height [m]", 1, .01, 10),
        Parameter("rows", "Cells in y", 24, 2, 64, True),
        Parameter("nu", "Viscosity nu [m²/s]", .1, .0001, 10),
        Parameter("force", "Axial acceleration [m/s²]", 1, -100, 100),
        Parameter("time", "Time [s]", 12, .001, 1000),
    ),
}

NOTES = {
    "heat": "Steady heat conduction with prescribed end temperatures.",
    "diffusion": "Steady diffusion with prescribed values on all four sides and zero source.",
    "channel": "Linear Stokes flow: stationary top and bottom walls, periodic in x. "
               "The Poiseuille profile is a steady reference; the computed flow may still be transient.",
}


class CalculationCancelled(Exception):
    """Raised when the user requests cancellation."""


def calculate(kind: str, values: dict, cancel: Event) -> dict:
    """Run a bounded calculation without importing any Qt objects."""
    if kind not in FORMS:
        raise ValueError("Unknown calculation")
    for spec in FORMS[kind]:
        value = values[spec.key]
        if isinstance(value, bool) or not np.isfinite(value):
            raise ValueError(f"Invalid parameter: {spec.label}")
        if not spec.minimum <= value <= spec.maximum:
            raise ValueError(f"Parameter out of range: {spec.label}")
        if spec.integer and int(value) != value:
            raise ValueError(f"Integer required: {spec.label}")
    if cancel.is_set():
        raise CalculationCancelled
    length, nx = values["length"], int(values["cells"])
    if kind == "heat":
        mesh = Mesh1D(length, nx)
        field = solve_heat1d(mesh, values["k"], values["left"], values["right"])
        exact = values["left"]+(values["right"]-values["left"])*mesh.centers/length
        return {"kind": kind, "x": mesh.centers, "field": field, "exact": exact,
                "summary": f"Maximum error: {np.max(abs(field-exact)):.3e} °C"}
    mesh = Mesh2D(length, values["height"], nx, int(values["rows"]))
    if kind == "diffusion":
        field = solve_diffusion2d(mesh, values["k"], values["left"], values["right"],
                                  values["bottom"], values["top"])
        summary = f"Minimum: {field.min():.6g}; maximum: {field.max():.6g}"
        return {"kind": kind, "mesh": mesh, "field": field, "summary": summary}
    nu, end = values["nu"], values["time"]
    limit = .2/(nu*(1/mesh.dx**2+1/mesh.dy**2))
    steps = max(1, int(np.ceil(end/limit)))
    if steps > 20000:
        raise ValueError("More than 20000 steps required. Reduce time or cell count.")
    dt = end/steps
    u, v = np.zeros((mesh.ny, mesh.nx)), np.zeros((mesh.ny+1, mesh.nx))
    for _ in range(steps):
        if cancel.is_set():
            raise CalculationCancelled
        state = step_channel_stokes(mesh, u, v, dt, nu, values["force"])
        u, v = state.u, state.v
    exact = values["force"]*mesh.y_centers*(mesh.length_y-mesh.y_centers)/(2*nu)
    div = np.max(abs(channel_divergence(mesh, u, v)))
    return {"kind": kind, "mesh": mesh, "field": u, "exact": exact,
            "summary": f"t = {end:g} s; steps: {steps}; "
                       f"max |u| = {np.max(abs(u)):.6g} m/s; div = {div:.2e} s⁻¹"}
