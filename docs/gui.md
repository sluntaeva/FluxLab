# FluxLab desktop interface

Run `.\.venv\Scripts\python.exe gui.py` from the repository root.
The English interface uses PySide6 and embedded Matplotlib. The existing
main.py and command-line examples remain available. Numerical solvers stay
independent of Qt; adapters in calculations.py run in a single background
worker. Qt controls and plotting are updated only on the GUI thread.

## Calculations

- 1D heat conduction: steady temperature with independently selected end conditions.
- 2D diffusion: steady thermal diffusion on a rectangle, with conditions on four sides.
- Channel flow: startup of linear Stokes flow with stationary walls and periodic x.
- 2D Navier-Stokes vortex: nonlinear Taylor-Green flow on a periodic square.
- Lid-driven cavity: nonlinear flow with three fixed walls and a moving top lid.

Select a calculation, edit labeled parameters and press Calculate. Stop
requests are checked between physical time steps. A direct stationary solve
finishes before it can acknowledge cancellation. Close requests cancellation.
Input sizes are bounded for interactive work and transient runs are limited
to 20000 steps. Errors appear in the status area without closing the window.
Density is fixed at 1 kg/m^3 for the flow benchmark modes.

## Projects and results

Save project writes the selected type and current form values to UTF-8 JSON.
Open project validates a complete document before replacing the form. It does
not run a calculation or restore computed fields. Version 2 includes boundary
choices; older version 1 projects default missing choices to Temperature.
Version 3 adds the optional cavity stopping tolerance.
The schema validates exact keys, finite numeric values, allowed ranges and
six-decimal form precision. Files over 1 MB, duplicate keys and unsupported
versions are rejected. Saving atomically replaces a validated document.

Save plot as PNG exports the current plot; Export results CSV exports the
cell-center fields. Parameter changes invalidate these exports until a new
successful calculation. The toolbar provides plot navigation and zoom.
Progress shows physical step and time. The diagnostics tab distinguishes
velocity-change rate, continuity error and stationary cell flux imbalance.
See [workflow, signs and CSV units](gui_workflows.md).

These are benchmark-oriented calculations: no arbitrary CAD geometry,
unstructured meshing, turbulence model or general inlet/outlet workflow
is provided. See [the cavity benchmark](cavity2d.md) for validation limits.

## Pipe flow

Select **Pipe flow** and enter length, inner diameter, dynamic viscosity,
density and volumetric flow rate. The Hagen-Poiseuille solution reports
straight-section pressure loss, mean and centerline speeds, and Reynolds
number. The graph and CSV contain the radial axial-speed profile. This
mode assumes fully developed Newtonian flow and accepts Re below 2300.
Entrance losses, fittings and turbulence are outside its scope.


**Pipe pressure losses** adds absolute roughness and the sum of fitting
loss coefficients K for a constant-diameter pipe. The straight loss is
f (L/D) rho U²/2 and the fitting loss is K rho U²/2. The Darcy friction
factor is 64/Re below 2300 and uses Colebrook from Re=4000. The transition
range is rejected. CSV contains the three pressure loss values in Pa.


**Pump sizing** estimates the duty at a prescribed flow for a pipe of
constant diameter. Net pressure demand is pipe loss plus fitting loss plus
rho*g*(z_out-z_in) plus (p_out-p_in). Required head is positive pressure
demand divided by rho*g. Hydraulic power is pressure demand times flow;
shaft power divides that value by pump efficiency. For nonpositive demand
the required head and power are zero. Use a pump curve to select a model
and find its actual operating point. CSV exports the pressure budget and power.

The pump plot shows both the pressure budget and cumulative straight-pipe
friction. The fitting loss appears as one schematic outlet jump because
only total K is specified. The curve excludes static head and represents
cumulative losses, not local pressure.


The pipe and pump forms provide nominal water and dry-air presets at 20 °C.
The presets fill editable density and dynamic viscosity fields. For other
Newtonian fluids, enter properties at the operating conditions. Project files
store the numerical values. Air uses a constant-density approximation for
low-speed flow with small relative pressure changes. The entered flow is
actual volumetric flow at those conditions. This does not model compression.


**Pipes in series** evaluates two segments at the same volumetric flow. Each
has its own length, diameter, roughness and fitting coefficient. Enter any
reducer or expansion loss in the applicable segment's K, referenced to that
segment's mean speed. The bar chart and CSV report irreversible losses. The
status also estimates the end-to-end static pressure drop at equal elevation,
including the change in mean velocity head with unit kinetic correction.


**Flow around a cylinder** models a rectangular 2D air channel with a
parabolic velocity inlet and zero gauge pressure outlet. Set diameter to zero
for an empty channel. Preview mesh shows the square lattice and stair-step
obstacle. The result shows speed, streamlines, pressure and mass flux mismatch.
Animation shows speed over time. CSV includes fluid cells only. Use low
Reynolds numbers and check grid sensitivity and inlet/outlet mass flux mismatch.
The D2Q9 model uses constant reference air properties with weak compressibility.
Requested run time rounds up to the next lattice step. The short default test
case targets a steady wake; it does not verify periodic vortex shedding.


For cylinder flow, **Convergence / diagnostics** plots the difference between
net mass entering and leaving through lattice links, the measured mass storage
rate, and their residual. Rates are interval averages per meter of depth. The
endpoint estimate in the summary instead integrates density times velocity at
edge cell centers. It may differ substantially from the conservative boundary
exchange. A closed discrete mass balance alone does not establish accuracy.

Run `python -m benchmarks.cylinder_dfg --rows 41 82` for the published
Schäfer–Turek Re=20 configuration. It compares centerline recirculation length
and pressure difference. The lattice model uses a fixed-pressure outlet and
a staircase cylinder, which approximate the benchmark boundary conditions.


## Experimental 3D STEP airflow

Install `python -m pip install -r requirements-step.txt`, open **3D STEP airflow**,
and choose a STEP file containing one closed solid. Import converts STEP units
to meters. The Cartesian grid surrounds the part and the flow follows CAD +X.
The 3D view shows occupied cell centers. Calculate runs a time-limited, low-Re
D3Q19 simulation. XY slices show speed, in-plane streamlines and gauge pressure.
The lateral boundaries are periodic. The inlet imposes uniform velocity and
the zero-gauge-pressure outlet copies velocity from its neighboring plane.
The solver uses stair-step solid walls and displays endpoint mass flux mismatch.
Several grid spacings may be needed to resolve small features. The time limit
and flux indicator do not establish convergence or engineering accuracy.


The 3D status reports two flow diagnostics. The endpoint estimate uses
cell-center density and velocity. Boundary in/out rates count outgoing
populations and the signed changes from end-plane reconstruction. The
storage rate is the change in total fluid mass per time step. The balance
residual is boundary inflow minus boundary outflow minus storage in kg/s.
A small residual verifies discrete mass accounting, while a nonzero storage
rate indicates the domain mass is still changing.

To repeat the sphere study, run `python -m benchmarks.sphere_step sphere_40mm.step`.
It holds inlet speed and domain dimensions fixed for the reference sphere
and compares snapshots at approximately 14.8 and 29.6 seconds.
