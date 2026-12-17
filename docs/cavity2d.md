# Closed lid-driven cavity: nonlinear Navier-Stokes

The MAC mesh stores u on all vertical faces, shape (ny,nx+1), v on all
horizontal faces (ny+1,nx), pressure at cells (ny,nx). Every wall is
impermeable; the top tangential velocity is the prescribed lid speed and
other tangential wall velocities vanish. Tangential conditions are imposed
by reflected ghost values, including u_ghost=2*U_lid-u_inside at the top.
The side-wall normal velocity remains zero at the ideal corner singularity.

Conservative centered momentum fluxes use squared interpolated velocities
at cell centers and a single uv flux at corners. All boundary uv fluxes
vanish by impermeability. Viscosity is a centered Laplacian. Projected SSPRK3
uses the same structure as the periodic nonlinear solver. Stage restriction:
dt*(max(max|u|,|U_lid|)/dx+max|v|/dy+2nu*(1/dx^2+1/dy^2)) <= 0.4.
This is a practical step check, not a proof of nonlinear stability.

The pressure Poisson problem has homogeneous Neumann conditions on all walls.
DCT-II in both axes diagonalizes the compatible discrete Laplacian. Its zero
mode is removed; the pressure gauge is zero mean. Corrected interior face
velocities have near-roundoff divergence and retain exact zero normal wall
velocities. Pressure is SSPRK3 stage-weighted, approximately step averaged.
Projection splitting and the lid corners can reduce formal boundary accuracy.
No claim of high-Re or arbitrary-geometry validation is made.

## Independent benchmark

U. Ghia, K. N. Ghia, C. T. Shin (1982), High-Re solutions for incompressible
flow using the Navier-Stokes equations and a multigrid method, Journal of
Computational Physics 48, 387-411. DOI:
https://doi.org/10.1016/0021-9991(82)90058-4.
Tables I and II on pp. 398-399 provide Re=100 centerline u and v samples.
The numerical values in benchmarks/cavity_ghia.py were transcribed from
these original tables. Coordinates and velocities are normalized by L and U.

Run `python -m benchmarks.cavity_ghia --grids 16 32 --save cavity_check.png`.
Startup from rest is integrated to t=25 with L=U=rho=1 and nu=0.01.
Report maximum absolute centerline errors at all published sample positions,
velocity-change rate and continuity error. The regression test uses 24x24
with a coarse-grid tolerance of 0.04 U and stationarity rate below 1e-5.
This is numerical benchmark verification, not experimental validation.

The GUI provides **Lid-driven cavity** with square size, mesh, viscosity,
lid speed and end time. Set a positive steady tolerance to stop after 20 consecutive steps with
max(|delta u|, |delta v|)/dt at or below that tolerance. Zero disables early
stopping. The final time is reported even when shorter than the maximum.
Project version 3 stores the tolerance; older cavity projects default to zero.

## Observed refinement results

For the benchmark above at t=25:

| Cells per side | Max u difference from Ghia | Max v difference from Ghia |
| --- | --- | --- |
| 16 | 0.0188256 | 0.0139034 |
| 32 | 0.0020413 | 0.0084207 |
| 64 | 0.0038164 | 0.0085591 |

Velocities are normalized by the unit lid speed. The maximum difference
between our sampled centerline profiles on adjacent meshes decreases from
0.0202580 (16 to 32) to 0.0054106 (32 to 64), a factor of 3.74.
The final velocity-change rate is about 2.1e-7 and divergence is below
1.8e-14. Differences against the fixed historical table are not monotone:
mesh self-convergence and agreement with that reference are separate checks.
The remaining reference discrepancy, particularly up to 0.00856 U in v,
is retained and documented; it is not tuned away or claimed to vanish.
