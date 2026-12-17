"""GUI-independent adapters for existing verified numerical solvers."""

from dataclasses import dataclass
from threading import Event

import numpy as np

from src.mesh.mesh1d import Mesh1D
from src.mesh.mesh2d import Mesh2D
from src.solver.cavity2d import cavity_divergence, step_cavity2d
from src.solver.channel2d import channel_divergence, step_channel_stokes
from src.solver.diffusion2d import solve_diffusion2d_bc
from src.solver.heat1d import HeatFluxBC, TemperatureBC, solve_heat1d_bc
from src.solver.incompressible2d import divergence, step_navier_stokes2d
from src.solver.obstacle2d import ObstacleFlow
from src.solver.pipe_flow import solve_pipe_flow, solve_pipe_losses
from src.solver.pump_curve import solve_operating_point


@dataclass(frozen=True)
class Parameter:
    """Form metadata: stable key, visible label, default and allowed range."""

    key: str
    label: str
    default: float
    minimum: float
    maximum: float
    integer: bool = False
    choices: tuple[str, ...] = ()


COMMON = (
    Parameter("length", "Length [m]", 1, .001, 100),
    Parameter("cells", "Cells in x", 40, 2, 200, True),
)
FORMS = {
    "pipe": (
        Parameter("length", "Length [m]", 10, .001, 100000),
        Parameter("diameter", "Inner diameter [mm]", 20, .01, 10000),
        Parameter("viscosity", "Dynamic viscosity [mPa·s]", 1, .001, 1000000),
        Parameter("density", "Density [kg/m³]", 1000, .001, 30000),
        Parameter("flow", "Flow rate [L/min]", 1, 0, 100000),
    ),
    "vortex": (
        Parameter("length", "Square side [m]", 1, .01, 100),
        Parameter("cells", "Cells per side", 32, 8, 96, True),
        Parameter("nu", "Viscosity nu [m²/s]", .01, .0001, 10),
        Parameter("speed", "Initial amplitude [m/s]", 1, .001, 100),
        Parameter("time", "Time [s]", .2, .0001, 100),
    ),
    "heat": COMMON + (
        Parameter("k", "Conductivity [W/(m K)]", 10, .0001, 10000),
        Parameter("left", "Left temperature [°C]", 100, -1e8, 1e8),
        Parameter("right", "Right temperature [°C]", 0, -1e8, 1e8),
    ),
    "diffusion": COMMON + (
        Parameter("height", "Height [m]", 1, .001, 100),
        Parameter("rows", "Cells in y", 40, 2, 200, True),
        Parameter("k", "Conductivity [W/(m K)]", 1, .0001, 10000),
        Parameter("left", "Left value", 100, -1e8, 1e8),
        Parameter("right", "Right value", 0, -1e8, 1e8),
        Parameter("bottom", "Bottom value", 0, -1e8, 1e8),
        Parameter("top", "Top value", 0, -1e8, 1e8),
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

# Boundary modes are numeric stable project values: 0=temperature, 1=flux, 2=insulated.
for _kind, _sides in (("heat", ("left", "right")),
                      ("diffusion", ("left", "right", "bottom", "top"))):
    FORMS[_kind] += tuple(Parameter(f"{side}_bc", f"{side.title()} boundary", 0, 0, 2,
        True, ("Temperature", "Outward heat flux", "Insulated")) for side in _sides)
FORMS["cavity"] = (
    Parameter("length", "Square side [m]", 1, .01, 10),
    Parameter("cells", "Cells per side", 32, 8, 64, True),
    Parameter("nu", "Viscosity nu [m²/s]", .01, .0001, 10),
    Parameter("speed", "Lid speed [m/s]", 1, -.0, 10),
    Parameter("time", "Maximum time [s]", 20, .0001, 100),
    Parameter("tolerance", "Steady tolerance [m/s²]", 0, 0, 1),
)

FORMS["pipe_losses"] = FORMS["pipe"][:-1] + (
    Parameter("flow", "Flow rate [L/min]", 10, 0, 100000),
    Parameter("roughness", "Absolute roughness [mm]", .045, 0, 100),
    Parameter("local_k", "Total fitting loss K [-]", 2, 0, 10000),
)

FORMS["pump"] = FORMS["pipe_losses"] + (
    Parameter("rise", "Outlet elevation minus inlet [m]", 5, -10000, 10000),
    Parameter("backpressure", "Outlet minus inlet pressure [kPa]", 0, -10000, 10000),
    Parameter("efficiency", "Pump efficiency [%]", 70, 1, 100),
)

FORMS["pump_point"] = tuple(spec for spec in FORMS["pump"] if spec.key != "flow") + (
    Parameter("head_0", "Head at zero flow [m]", 12, 0, 100000),
    Parameter("flow_1", "Curve point 2 flow [L/min]", 10, .000001, 100000),
    Parameter("head_1", "Curve point 2 head [m]", 8, 0, 100000),
    Parameter("flow_2", "Curve point 3 flow [L/min]", 20, .000001, 100000),
    Parameter("head_2", "Curve point 3 head [m]", 2, 0, 100000),
)

FORMS["pipe_series"] = tuple(spec for spec in FORMS["pipe_losses"] if spec.key in
                             {"viscosity", "density", "flow"}) + tuple(
    Parameter(f"{spec.key}_{section}", f"{section}: {spec.label}", spec.default,
              spec.minimum, spec.maximum)
    for section in (1, 2) for spec in FORMS["pipe_losses"]
    if spec.key in {"length", "diameter", "roughness", "local_k"}
)

FORMS["obstacle"] = (
    Parameter("length", "Channel length [m]", .4, .01, 10),
    Parameter("height", "Channel height [m]", .1, .01, 10),
    Parameter("rows", "Cells across height", 24, 16, 64, True),
    Parameter("diameter", "Cylinder diameter [m] (0: empty)", .035, 0, 10),
    Parameter("position", "Cylinder x/L", .3, .15, .85),
    Parameter("speed", "Mean inlet speed [m/s]", .006, .0001, 1),
    Parameter("time", "Minimum run time [s]", 100, .001, 1000),
)

NOTES = {
    "obstacle": "Low-Re air flow at constant reference properties. Parabolic inlet and zero gauge pressure outlet. "
                "Square cells round the channel length to the nearest grid face.",
    "pipe_series": "Two pipes in series at the same flow rate. Include any diameter change in fitting K.",
    "pump_point": "Enter three points from a falling pump curve. The pipe curve omits transitional flow.",
    "pump": "Pump sizing at the specified flow rate, for a constant-diameter line. "
            "Use endpoint pressures at sections with equal mean speed.",
    "pipe_losses": "Steady pressure losses using Darcy-Weisbach. Enter the sum of fitting K values.",
    "pipe": "Fully developed laminar flow in a straight circular pipe (Re < 2300). "
            "Pressure loss covers the straight section only.",
    "vortex": "Nonlinear Navier-Stokes on a periodic square. Taylor-Green vortex; "
              "density = 1 kg/m³. Pressure shown is step-average, with zero mean.",
    "heat": "Steady heat conduction. Positive flux leaves the domain on either side. "
            "At least one temperature boundary is required.",
    "diffusion": "Steady heat diffusion with zero source. Positive heat flux is outward. "
                 "At least one temperature boundary is required.",
    "cavity": "Nonlinear Navier-Stokes: three stationary walls and a moving top lid. "
              "Set tolerance to zero to run to maximum time. Pressure is step-average with zero mean.",
    "channel": "Linear Stokes flow: stationary top and bottom walls, periodic in x. "
               "The Poiseuille profile is a steady reference; the computed flow may still be transient.",
}


class CalculationCancelled(Exception):
    """Raised when the user requests cancellation."""


def boundary(values: dict, side: str):
    """Convert a form side to a temperature or outward heat-flux condition."""
    mode, value = values.get(f"{side}_bc", 0), values[side]
    if mode == 0:
        if value < -273.15:
            raise ValueError(f"Temperature below absolute zero: {side}")
        return TemperatureBC(value)
    if mode == 1:
        return HeatFluxBC(value)
    if mode == 2:
        return HeatFluxBC(0.)
    raise ValueError(f"Unknown boundary mode: {side}")


def _thermal_balance(mesh, field, k, bcs):
    """Reconstruct local outward flux balance using the solver face convention."""
    if isinstance(mesh, Mesh1D):
        flux = np.empty(mesh.n_cells+1)
        flux[1:-1] = -k*np.diff(field)/mesh.dx
        left, right = bcs
        flux[0] = (2*k*(left.value-field[0])/mesh.dx if isinstance(left, TemperatureBC) else -left.value)
        flux[-1] = (2*k*(field[-1]-right.value)/mesh.dx if isinstance(right, TemperatureBC) else right.value)
        return float(np.max(abs(np.diff(flux))))
    gx, gy = k*mesh.dy/mesh.dx, k*mesh.dx/mesh.dy
    out = np.zeros_like(field)
    horizontal, vertical = gx*(field[:, :-1]-field[:, 1:]), gy*(field[:-1]-field[1:])
    out[:, :-1] += horizontal
    out[:, 1:] -= horizontal
    out[:-1] += vertical
    out[1:] -= vertical
    for view, cell, bc, g, area in zip(
        (out[:, 0], out[:, -1], out[0], out[-1]),
        (field[:, 0], field[:, -1], field[0], field[-1]), bcs,
        (gx, gx, gy, gy), (mesh.dy, mesh.dy, mesh.dx, mesh.dx), strict=True):
        view += 2*g*(cell-bc.value) if isinstance(bc, TemperatureBC) else bc.value*area
    return float(np.max(abs(out)))


def calculate(kind: str, values: dict, cancel: Event, progress=None) -> dict:
    """Run existing solvers and optionally publish bounded diagnostic updates."""
    if kind not in FORMS:
        raise ValueError("Unknown calculation")
    # Missing BC keys mean legacy all-temperature project settings.
    values = dict(values)
    for spec in FORMS[kind]:
        if spec.key.endswith("_bc"):
            values.setdefault(spec.key, 0)
        value = values[spec.key]
        if isinstance(value, bool) or not np.isfinite(value):
            raise ValueError(f"Invalid parameter: {spec.label}")
        if not spec.minimum <= value <= spec.maximum:
            raise ValueError(f"Parameter out of range: {spec.label}")
        if spec.integer and int(value) != value:
            raise ValueError(f"Integer required: {spec.label}")
    if cancel.is_set():
        raise CalculationCancelled
    if progress:
        progress({"step": 0, "total": 0, "time": 0., "label": "Preparing calculation"})
    if kind == "obstacle":
        return _calculate_obstacle(values, cancel, progress)
    if kind == "pipe_series":
        rows = []
        for section in (1, 2):
            diameter = values[f"diameter_{section}"]/1000
            try:
                loss = solve_pipe_losses(
                    values[f"length_{section}"], diameter, values["viscosity"]/1000,
                    values["density"], values["flow"]/60000,
                    values[f"roughness_{section}"]/1000, values[f"local_k_{section}"],
                )
            except ValueError as error:
                raise ValueError(f"Section {section}: {error}") from error
            rows.append([section, loss.distributed, loss.local, loss.distributed+loss.local,
                         loss.mean_speed, loss.reynolds])
        field = np.array(rows)
        if progress:
            progress({"step": 1, "total": 1, "time": 0., "label": "Series losses calculated"})
        # Bernoulli kinetic term, using unit kinetic-energy correction factors.
        velocity_term = .5*values["density"]*(field[-1, 4]**2-field[0, 4]**2)
        losses = field[:, 3].sum()
        return {"kind": kind, "field": field,
                "summary": f"Total loss: {losses:.5g} Pa\n"
                           f"Section 1: {field[0, 3]:.5g} Pa; Re: {field[0, 5]:.5g}\n"
                           f"Section 2: {field[1, 3]:.5g} Pa; Re: {field[1, 5]:.5g}\n"
                           f"Estimated level-line pressure drop: {losses+velocity_term:.5g} Pa"}
    if kind == "pump_point":
        pipe = {"length": values["length"], "diameter": values["diameter"]/1000,
                "viscosity": values["viscosity"]/1000, "density": values["density"],
                "roughness": values["roughness"]/1000, "loss_coefficient": values["local_k"]}
        flows = np.array([0., values["flow_1"], values["flow_2"]])
        heads = np.array([values["head_0"], values["head_1"], values["head_2"]])
        q, head, system_q, system_head = solve_operating_point(
            pipe, flows/60000, heads, values["rise"], values["backpressure"]*1000,
        )
        shaft = pipe["density"]*9.80665*q*head/(values["efficiency"]/100)
        if progress:
            progress({"step": 1, "total": 1, "time": 0., "label": "Operating point calculated"})
        return {"kind": kind, "field": np.array([q*60000, head, shaft]),
                "pump_curve": (flows, heads), "system_curve": (system_q*60000, system_head),
                "summary": f"Operating flow: {q*60000:.4g} L/min\nHead: {head:.4g} m\n"
                           f"Estimated shaft power: {shaft:.4g} W"}
    if kind in ("pipe_losses", "pump"):
        loss = solve_pipe_losses(values["length"], values["diameter"]/1000,
                                 values["viscosity"]/1000, values["density"],
                                 values["flow"]/60000, values["roughness"]/1000,
                                 values["local_k"])
        if progress:
            progress({"step": 1, "total": 1, "time": 0., "label": "Pressure losses calculated"})
        total = loss.distributed + loss.local
        if kind == "pump":
            specific_weight = values["density"] * 9.80665
            static = specific_weight * values["rise"] + 1000 * values["backpressure"]
            net = total + static
            required = max(0., net)
            head = required / specific_weight
            hydraulic = required * values["flow"] / 60000
            shaft = hydraulic / (values["efficiency"] / 100)
            return {"kind": kind,
                    "field": np.array([loss.distributed, loss.local, static, net]),
                    "length": values["length"], "head": head,
                    "hydraulic_power": hydraulic, "shaft_power": shaft,
                    "summary": f"Required pump head: {head:.4g} m ({required/1000:.4g} kPa)\n"
                               f"Hydraulic power: {hydraulic:.4g} W\nShaft power: {shaft:.4g} W\n"
                               f"Net pressure demand: {net/1000:.4g} kPa; Re: {loss.reynolds:.5g}"}
        return {"kind": kind, "field": np.array([loss.distributed, loss.local, total]),
                "summary": f"{loss.regime}; Re = {loss.reynolds:.6g}\n"
                           f"Mean speed: {loss.mean_speed:.6g} m/s; Darcy f = {loss.friction_factor:.5g}\n"
                           f"Straight pipe: {loss.distributed:.6g} Pa\nFittings: {loss.local:.6g} Pa\n"
                           f"Total: {total:.6g} Pa"}
    if kind == "pipe":
        pipe = solve_pipe_flow(values["length"], values["diameter"]/1000,
                               values["viscosity"]/1000, values["density"],
                               values["flow"]/60000)
        radius = np.linspace(0, pipe.radius, 101)
        if progress:
            progress({"step": 1, "total": 1, "time": 0., "label": "Analytical solution complete"})
        return {"kind": kind, "x": radius, "field": pipe.velocity(radius),
                "summary": f"Pressure drop: {pipe.pressure_drop:.6g} Pa\n"
                           f"Mean speed: {pipe.mean_speed:.6g} m/s\n"
                           f"Maximum speed: {pipe.max_speed:.6g} m/s\nRe: {pipe.reynolds:.6g}"}
    length, nx = values["length"], int(values["cells"])
    if kind in ("heat", "diffusion"):
        sides = ("left", "right") if kind == "heat" else ("left", "right", "bottom", "top")
        bcs = tuple(boundary(values, side) for side in sides)
        k = values["k"]
        if kind == "heat":
            mesh = Mesh1D(length, nx)
            field = solve_heat1d_bc(mesh, k, *bcs)
            if isinstance(bcs[0], TemperatureBC) and isinstance(bcs[1], TemperatureBC):
                slope = (bcs[1].value-bcs[0].value)/length
                exact = bcs[0].value+slope*mesh.centers
            elif isinstance(bcs[0], TemperatureBC):
                exact = bcs[0].value-bcs[1].value*mesh.centers/k
            else:
                exact = bcs[1].value-bcs[0].value*(length-mesh.centers)/k
            result = {"kind": kind, "x": mesh.centers, "field": field, "exact": exact,
                      "summary": f"Maximum error: {np.max(abs(field-exact)):.3e} °C"}
        else:
            mesh = Mesh2D(length, values["height"], nx, int(values["rows"]))
            field = solve_diffusion2d_bc(mesh, k, *bcs)
            result = {"kind": kind, "mesh": mesh, "field": field,
                      "summary": f"Temperature range: {field.min():.6g} to {field.max():.6g} °C"}
        residual = _thermal_balance(mesh, field, k, bcs)
        sample = {"step": 1, "total": 1, "time": 0., "residual": residual,
                  "label": "Max cell flux imbalance " + ("[W/m²]" if kind == "heat" else "[W]")}
        if progress:
            progress(sample)
        result["history"] = [sample]
        result["summary"] += f"; flux imbalance = {residual:.3e}"
        return result
    return _calculate_flow(kind, values, cancel, progress)


def _cell_velocity(kind, u, v):
    """Interpolate each flow layout to the cell centers used for display."""
    if kind == "vortex":
        return .5*(u+np.roll(u, -1, axis=1)), .5*(v+np.roll(v, -1, axis=0))
    uc = .5*(u[:, :-1]+u[:, 1:]) if kind == "cavity" else u
    return uc, .5*(v[:-1]+v[1:])


def _calculate_flow(kind, values, cancel, progress):
    length, nx = values["length"], int(values["cells"])
    square = kind in ("vortex", "cavity")
    mesh = Mesh2D(length, length if square else values["height"], nx,
                  nx if square else int(values["rows"]))
    nu, end = values["nu"], values["time"]
    amplitude = values.get("speed", 0.)
    if kind == "channel":
        rate = nu*(1/mesh.dx**2+1/mesh.dy**2)
    else:
        rate = 2*abs(amplitude)/mesh.dx+4*nu/mesh.dx**2
    steps = max(1, int(np.ceil(end*rate/.2)))
    if steps > 20000:
        raise ValueError("More than 20000 steps required. Reduce time or cell count.")
    dt = end/steps
    if kind == "vortex":
        k = 2*np.pi/length
        xu, yu = np.meshgrid(mesh.x_faces[:-1], mesh.y_centers)
        xv, yv = np.meshgrid(mesh.x_centers, mesh.y_faces[:-1])
        u0 = amplitude*np.sin(k*xu)*np.cos(k*yu)
        v0 = -amplitude*np.cos(k*xv)*np.sin(k*yv)
        u, v = u0.copy(), v0.copy()
    else:
        u = np.zeros((mesh.ny, mesh.nx+int(kind == "cavity")))
        v = np.zeros((mesh.ny+1, mesh.nx))
    history = []
    frames = [(0., np.hypot(*_cell_velocity(kind, u, v)))]
    frame_stride = max(1, (steps+89)//90)
    tolerance = values.get("tolerance", 0.) if kind == "cavity" else 0.
    consecutive = 0
    steady = False
    for step in range(1, steps+1):
        if cancel.is_set():
            raise CalculationCancelled
        if kind == "vortex":
            state = step_navier_stokes2d(mesh, u, v, dt, nu)
        elif kind == "cavity":
            state = step_cavity2d(mesh, u, v, dt, nu, amplitude)
        else:
            state = step_channel_stokes(mesh, u, v, dt, nu, values["force"])
        change = max(np.max(abs(state.u-u)), np.max(abs(state.v-v)))/dt
        u, v = state.u, state.v
        consecutive = consecutive + 1 if tolerance > 0 and change <= tolerance else 0
        steady = consecutive >= 20
        if step == steps or steady or step % frame_stride == 0:
            frames.append((step*dt, np.hypot(*_cell_velocity(kind, u, v))))
        if steady or step == 1 or step == steps or step % max(1, steps//200) == 0:
            div_fn = divergence if kind == "vortex" else cavity_divergence if kind == "cavity" else channel_divergence
            div = float(np.max(abs(div_fn(mesh, u, v))))
            sample = {"step": step, "total": steps, "time": step*dt,
                      "residual": float(change), "divergence": div,
                      "label": "Max velocity change / dt [m/s²]"}
            history.append(sample)
            if progress:
                progress(sample)
        if steady:
            break
    end = step*dt
    uc, vc = _cell_velocity(kind, u, v)
    result = {"kind": kind, "mesh": mesh, "field": uc if kind == "channel" else np.hypot(uc, vc),
              "u": uc, "v": vc, "pressure": state.pressure, "time": end, "steps": step,
              "divergence": div, "history": history, "frames": frames,
              "summary": f"t = {end:g} s; steps: {step}; div = {div:.2e} s⁻¹; "
                         f"velocity change/dt = {change:.3e} m/s²"}
    if kind == "channel":
        result["exact"] = values["force"]*mesh.y_centers*(mesh.length_y-mesh.y_centers)/(2*nu)
    elif kind == "vortex":
        decay = np.exp(-2*nu*k*k*end)
        error = max(np.max(abs(u-u0*decay)), np.max(abs(v-v0*decay)))
        exact_p = amplitude**2/4*(np.cos(2*k*mesh.X)+np.cos(2*k*mesh.Y))
        exact_p *= np.exp(-4*nu*k*k*(end-dt/2))
        result["velocity_error"] = error
        result["pressure_error"] = np.max(abs(state.pressure-exact_p))
        result["summary"] += f"; velocity error = {error:.3e} m/s"
    elif kind == "cavity":
        result["steady"] = steady
        reason = "Steady tolerance reached" if steady else "Maximum time reached"
        result["summary"] += f"; Re = {abs(amplitude)*length/nu:g}; {reason}"
    return result



def obstacle_geometry(values: dict) -> tuple[Mesh2D, np.ndarray]:
    """Build the exact square-cell grid and obstacle mask used by the solver."""
    height, ny = values["height"], int(values["rows"])
    dx = height/ny
    nx = round(values["length"]/dx)
    if not 8 <= nx <= 512:
        raise ValueError("Channel length must span between 8 and 512 cells")
    mesh = Mesh2D(nx*dx, height, nx, ny)
    center = values["position"]*mesh.length_x
    radius = values["diameter"]/2
    if radius and (radius < 2*dx or radius+2*dx >= min(center, mesh.length_x-center, height/2)):
        raise ValueError("Resolve the cylinder with at least four cells and leave two cells of clearance")
    solid = (mesh.X-center)**2+(mesh.Y-height/2)**2 < radius**2
    return mesh, solid


def _calculate_obstacle(values, cancel, progress):
    mesh, solid = obstacle_geometry(values)
    height, dx = mesh.length_y, mesh.dx
    speed = values["speed"]
    nu, reference_density = 1.5e-5, 1.204
    dt_limit = .04*dx/speed
    end = values["time"]
    steps = max(1, int(np.ceil(end/dt_limit)))
    if steps > 12000:
        raise ValueError("More than 12000 steps required. Reduce time or grid size.")
    # Keep the lattice scaling independent of the requested run length.
    dt = dt_limit
    lattice = ObstacleFlow(solid, speed*dt/dx, nu*dt/dx**2)
    velocity_scale = dx/dt
    rho, u, v = lattice.fields()
    frames = [(0., np.hypot(u, v)*velocity_scale)]
    stride = max(1, (steps+79)//80)
    balance = []
    interval = np.zeros(3)
    sample_step = 0
    mass_factor = reference_density*dx**2
    for step in range(1, steps+1):
        if cancel.is_set():
            raise CalculationCancelled
        interval += lattice.step()
        if step == steps or step % stride == 0:
            rho, u, v = lattice.fields()
            frames.append((step*dt, np.hypot(u, v)*velocity_scale))
            inlet, outlet, storage = interval*mass_factor/((step-sample_step)*dt)
            sample = {"step": step, "total": steps, "time": step*dt, "label": "Air flow",
                      "mass_in": inlet, "mass_out": outlet, "mass_storage": storage,
                      "mass_error": inlet-outlet-storage}
            balance.append(sample)
            interval.fill(0)
            sample_step = step
            if progress:
                progress(sample)
    pressure = reference_density*(rho-1)*velocity_scale**2/3
    fluid = ~solid
    flux_in = float(np.sum(rho[:, 0]*u[:, 0])*dx*velocity_scale)
    flux_out = float(np.sum(rho[:, -1]*u[:, -1])*dx*velocity_scale)
    imbalance = abs(flux_in-flux_out)/max(abs(flux_in), 1e-15)
    return {"kind": "obstacle", "mesh": mesh, "solid": solid, "field": frames[-1][1],
            "u": u*velocity_scale, "v": v*velocity_scale, "pressure": pressure,
            "frames": frames, "time": steps*dt, "steps": steps, "mass_imbalance": imbalance,
            "history": balance,
            "max_mass_error": max(abs(sample["mass_error"]) for sample in balance),
            "summary": f"Time: {steps*dt:.3g} s; Re (channel height): {speed*height/nu:.3g}\n"
                       f"Endpoint flux mismatch: {imbalance:.2%}\n"
                       f"Max discrete balance error: {max(abs(s['mass_error']) for s in balance):.2e} kg/(m s)\n"
                       f"Max speed: {frames[-1][1][fluid].max():.4g} m/s"}
