# Transient one-dimensional transport (v0.0.5)

The equation is dphi/dt + dJ/dx = 0, J=u phi-D dphi/dx.
Integrating over a cell and using backward Euler gives
(dx/dt)(phi_new-phi_old) + J_e_new-J_w_new = 0.
The steady transport matrix is reused, adding dx/dt to its diagonal
and (dx/dt)*phi_old to its right-hand side. Shared face fluxes cancel,
so the change of total scalar equals inflow minus outflow at the new time.
Boundary faces have prescribed values at the new time. No source is included.

`step_convection_diffusion1d(mesh, values, dt, D, u, left, right)` returns
one new state without changing the old array. The caller owns time and
history, avoiding global calculation state. SI units: x in m, t in s,
u in m/s, D in m^2/s. Coefficients remain constant in space.

Backward Euler with upwind is first-order in time and advection space.
It is unconditionally stable for this linear model, but large steps blur
the evolution: stability does not guarantee accuracy. Refine both dt and dx.
Tests isolate temporal error with a discrete diffusion eigenmode and compare
with the continuous decaying sine solution; they also verify total balance,
steady fixed points, positivity, long-time behavior and input preservation.

The pulse demo shows advection and spreading with fixed zero face values.
The total scalar can leave through boundaries; it is not a closed domain.
Run `python -m examples.transient1d_demo`, optionally `--save transient.png`.
