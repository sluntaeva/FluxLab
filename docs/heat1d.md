# Steady 1D heat conduction

Assumptions: constant positive conductivity k, constant area, no internal
sources, and prescribed end temperatures TL and TR. The equation is
-d/dx(k dT/dx) = 0. Its exact solution is T(x) = TL + (TR-TL)x/L.

Integrating over a cell gives equal incoming and outgoing heat fluxes.
With conductance G = k/dx (per unit area), an interior balance is
2G Ti - G T(i-1) - G T(i+1) = 0. Boundary faces are dx/2 from
the nearest center, so their conductance is 2G. The first balance is
3G T0 - G T1 = 2G TL; the last is analogous. For one cell,
4G T0 = 2G(TL+TR). The implementation divides by G and solves the
tridiagonal system with SciPy, using O(N) storage.

The temperature profile is independent of constant k; the heat flux
q = -k (TR-TL)/L depends on k. Temperatures returned by solve_heat1d
are located at mesh centers. Lengths are in meters and k in W/(m K).
Tests check analytic temperatures and constant face flux including boundary
half-cells. General boundary-condition abstractions and sources are deferred.

## Boundary conditions (v0.0.3)

`solve_heat1d_bc(mesh, k, left, right)` accepts `TemperatureBC(value)` or
`HeatFluxBC(value)`. Flux is heat flow per unit area in W/m^2, positive
OUTWARD at either end. Thus q_out_left = k dT/dx and
q_out_right = -k dT/dx. `HeatFluxBC(0)` is insulation.
A prescribed temperature adds 2 to the normalized cell diagonal and
2*T_boundary to the right-hand side (half-cell distance). A prescribed
outward flux adds -q_out*dx/k to the right-hand side. With no sources,
left and right outward fluxes sum to zero. At least one temperature
condition is needed: two flux conditions either violate energy balance
or leave an arbitrary additive temperature constant, so both are rejected.
For TL fixed and right outward flux qR, T(x)=TL-qR*x/k.
For TR fixed and left outward flux qL, T(x)=TR-qL*(L-x)/k.
The original `solve_heat1d` API remains supported.

Run `python -m examples.heat1d_bc_demo` for insulated and cooling examples.
