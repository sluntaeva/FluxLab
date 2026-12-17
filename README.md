# FluxLab

Open-source computational fluid dynamics (CFD) software.

## Goals

- Finite Volume Method (FVM)
- Fluid flow simulation
- Heat transfer simulation
- Mesh generation
- Scientific visualization
- User-friendly graphical interface

## Development status

Early development.
Not validated for industrial engineering calculations.

## Roadmap

- [x] 1D mesh generator
- [x] 1D heat conduction solver
- [x] Convection-diffusion solver
- [ ] 2D incompressible flow solver
- [ ] Numerical verification
- [x] Initial graphical user interface

## License

GPL-3.0

## Uniform 1D mesh (v0.0.1)

`src/mesh/mesh1d.py` provides `Mesh1D(length, n_cells)` with uniform
cell width, face coordinates, and cell centers. See [the mathematical
notes](docs/mesh1d.md). The mesh module is independent of the physics solvers and GUI.

Run from the repository root in PowerShell using the existing environment:

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m examples.mesh1d_demo
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
```

The plot marks faces, centers, and control-volume widths. Close its window
to finish the interactive demonstration.

## Steady 1D conduction (v0.0.2)

Constant conductivity, no sources, fixed end temperatures. See
[mathematical notes](docs/heat1d.md). Run the calculation and plot:

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m examples.heat1d_demo
```

## Beam bending

Simply supported beam with point forces and a full-span uniform load.
See [beam mathematics and limitations](docs/beam1d.md).

```powershell
.\.venv\Scripts\python.exe -m examples.beam1d_demo
.\.venv\Scripts\python.exe -m examples.beam1d_demo --save beam_diagrams.png
```

Plots show loads, shear force, bending moment, rotation in degrees and
deflection in millimeters. The default example includes tube self weight.

## End restraints

Short launch: `.\.venv\Scripts\python.exe beam.py --left fixed --right free`.
Choose `pin`, `roller`, `fixed` or `free` independently at each end.
Pin and roller both constrain transverse displacement only in this bending
model; axial motion is not modeled. Fixed restrains displacement and rotation.
Free has no support force or moment. Unstable arrangements are rejected.
Defaults remain pin/roller. End reaction moments are reported, positive
clockwise (consistent with positive downward-displacement rotation).
Four integration constants are solved from end displacement, rotation,
moment or shear conditions. The previous simply supported restriction is
superseded; all other Euler-Bernoulli assumptions still apply.

## Heat boundary conditions (v0.0.3)

Temperature, outward heat flux density, and insulation are available through
`solve_heat1d_bc`. At least one prescribed temperature is required.

```powershell
.\.venv\Scripts\python.exe -m examples.heat1d_bc_demo
```

See [boundary sign conventions and equations](docs/heat1d.md).

## Steady scalar convection-diffusion (v0.0.4)

Conservative finite volumes with first-order upwind transport, positive
constant diffusivity and prescribed endpoint values. Includes analytical
comparison and mesh refinement; this is passive scalar transport.
See [equations and verification](docs/convection_diffusion1d.md).

```powershell
.\.venv\Scripts\python.exe -m examples.convection_diffusion1d_demo
.\.venv\Scripts\python.exe -m examples.convection_diffusion1d_demo --velocity -2
```

## Transient scalar transport (v0.0.5)

Backward-Euler time stepping reuses the conservative upwind transport operator.
See [equations, accuracy and tests](docs/transient1d.md).

```powershell
.\.venv\Scripts\python.exe -m examples.transient1d_demo
```

The plot shows a pulse moving and spreading at several times.

## Two-dimensional mesh and diffusion

Uniform rectangular Mesh2D and a sparse, conservative diffusion solver with
prescribed values on all four sides and an optional volumetric source.
See [equations and verification](docs/diffusion2d.md).

```powershell
.\.venv\Scripts\python.exe -m examples.diffusion2d_demo
```

The demonstration shows the scalar field and analytic error, printing errors
on 10x10, 20x20 and 40x40 meshes. This is groundwork for 2D flow.

## Velocity-pressure coupling: periodic 2D Stokes flow

A staggered MAC grid, discrete FFT pressure projection, and explicit viscous
step provide a verified foundation for incompressible flow. This stage omits
nonlinear advection and supports periodic boundaries only, not wall flows.
See [equations and validation](docs/incompressible2d.md).

```powershell
.\.venv\Scripts\python.exe -m examples.stokes2d_demo
```

The demo checks divergence removal and analytic viscous vortex decay.

## Periodic 2D Navier-Stokes

Conservative centered momentum advection and projected SSPRK3 extend the
Stokes solver to nonlinear incompressible flow. Periodic boundaries only.
Verified with stationary and travelling Taylor-Green vortices; see
[method, pressure timing and limitations](docs/navier_stokes2d.md).

```powershell
.\.venv\Scripts\python.exe -m examples.navier_stokes2d_demo
```

## Channel walls and Poiseuille benchmark

Stationary no-slip walls, periodic axial direction, pressure projection and
body-driven linear Stokes startup. The nonlinear periodic solver is unchanged.
See [wall discretization and benchmark](docs/channel2d.md).

```powershell
.\.venv\Scripts\python.exe -m examples.channel2d_demo
```

## Desktop interface

```powershell
.\.venv\Scripts\python.exe gui.py
```

Choose 1D heat conduction, 2D diffusion or channel flow, enter parameters,
calculate and export the plot as PNG. The interface is in English. Computation runs in the background.
Install dependencies using the existing environment if needed:
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
See [GUI usage and scope](docs/gui.md). Existing CLI examples remain available.

## Navier-Stokes in the desktop interface

Select **2D Navier-Stokes vortex** in the calculation menu. Set square side,
cells per side, kinematic viscosity, initial velocity amplitude and end time.
The existing conservative periodic solver integrates a Taylor-Green vortex.
The GUI displays speed, streamlines and zero-mean step-average pressure.
Status reports velocity error, pressure error against a midpoint reference,
and discrete divergence. Density is fixed to 1 kg/m^3 for this benchmark.
The time step is chosen conservatively; runs over 20000 steps are rejected.
Stop and PNG export work as for other modes. These periodic vortex results
do not represent flow around arbitrary geometry or a wall-bounded flow.

## Saving and opening projects

Use **Save project** to write the selected calculation and all current form
parameters to UTF-8 JSON, then **Open project** to restore them. Loading does
not run a calculation automatically; press Calculate. Computed fields and
plots are not stored. Invalid files leave the current form intact.
Project controls are disabled during calculations. Canceling a file dialog
has no effect. The format is FluxLabProject version 1, with exact parameter
keys, finite numeric values, GUI ranges and at most six decimal places.
Unknown versions and calculation types are rejected, as are duplicate JSON
keys and files larger than 1 MB. Saves atomically replace the target after
validation and writing, protecting an existing project against partial writes.

## Boundaries, progress, CSV and cavity flow

The thermal modes now accept Temperature, Outward heat flux or Insulated
on each side. At least one temperature boundary is required. Boundary
choices are saved in version 2 projects; legacy version 1 projects load with
temperature boundaries. The GUI has live step/time progress and a
**Convergence / diagnostics** tab. Direct solves show one final balance
residual; transient flows show velocity-change rate and continuity error.
**Export results CSV** saves cell coordinates and temperatures or velocities
and zero-mean step-average pressure. **Lid-driven cavity** adds nonlinear
flow with a moving lid and three no-slip walls.
See [workflow and units](docs/gui_workflows.md) and
[cavity method and Ghia benchmark](docs/cavity2d.md).
