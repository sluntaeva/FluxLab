# Boundary conditions, diagnostics and numerical export

## Thermal boundary conditions

Both **1D heat conduction** and **2D diffusion** support Temperature [deg C],
Outward heat flux [W/m^2], and Insulated on each applicable side. The two
side controls in 1D and four in 2D are independent. Positive heat flux removes
heat from the domain on either side; insulation sets it to zero. At least
one prescribed temperature is required for a unique source-free solution.
The value field is disabled for insulation. Negative temperature inputs below
absolute zero are rejected; signed heat fluxes are allowed. The 2D mode is
now explicitly thermal diffusion with conductivity k and zero heat source.

At a prescribed-temperature face, g=k*A/(dx/2); the balance contribution is
g*(T_cell-T_boundary). At a flux face the contribution is q_out*A. Interior
shared face contributions cancel. Tests check mixed exact linear solutions
including single-row/column cells. Existing all-temperature APIs still work.

Projects are now written as FluxLabProject version 2. Version 1 projects
are accepted; missing boundary-mode parameters default to Temperature.
Version 2 requires all keys, including modes. Each mode is a stable numeric
choice: 0 temperature, 1 flux, 2 insulation. Old computed fields are not loaded.

## Progress and residual meaning

The worker emits bounded thread-safe updates; Qt updates stay on its event
thread. The progress bar and step/time label show progress through physical
steps, not a convergence guarantee. **Convergence / diagnostics** plots the
actual data. Transient flow curves show max|velocity_new-velocity_old|/dt
[m/s^2], a stationarity indicator, and max|div velocity| [1/s] on a second
axis. A decaying physical transient is not a failed steady iteration.
A direct stationary solve has no iteration history: only its final maximum
cell flux imbalance is plotted (1D W/m^2; 2D W for unit out-of-plane depth).
Near-zero values are floored at 1e-30 only on logarithmic axes, not in data.
The GUI does not stop automatically based on a residual tolerance.

## CSV

**Export results CSV** writes coordinates and numerical fields for the
last successful calculation. Changing parameters invalidates export to
prevent accidental association with old settings. CSV uses comma separators,
a dot decimal separator and UTF-8. Each row represents a cell center.

- Heat 1D: x_m, temperature_C.
- Thermal diffusion 2D: x_m, y_m, temperature_C.
- Channel, vortex, cavity: x_m, y_m, u_m_per_s, v_m_per_s,
  pressure_step_average_Pa.

Face velocities are interpolated to cell centers. Pressure is zero-mean
projection pressure, approximately step averaged; channel driving is a body
force and its equivalent mean pressure drop is not part of this periodic
pressure field. Rows are ordered by y then x (C order). CSV stores results;
JSON projects store parameters. Output replacement uses a temporary file.

## Flow with walls

**Lid-driven cavity** solves nonlinear Navier-Stokes with a moving top lid
and three fixed no-slip walls. Density is 1 kg/m^3. See cavity2d.md for the
numerical method and the independent Re=100 benchmark. **Channel flow**
remains the separate linear Stokes benchmark, explicitly labeled as such.
