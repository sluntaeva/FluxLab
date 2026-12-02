# Velocity-pressure coupling: periodic Stokes flow

This first coupling stage solves unforced unsteady Stokes equations:
du/dt = -grad(p)/rho + nu Laplacian(u), div(u)=0.
It deliberately omits nonlinear momentum advection. It is not yet a full
Navier-Stokes solver and does not model walls, inlets or outlets.

The MAC arrangement stores pressure at cell centers, x-velocity at west
faces, y-velocity at south faces. Each array has shape (ny,nx); periodic
opposite faces are identified. Divergence uses east-minus-west and
north-minus-south face velocities. The pressure gradient uses adjacent
cell pressures at these same faces. Their composition is the discrete
five-point Laplacian, avoiding a collocated pressure checkerboard mode.

First compute u_star=u_old+dt*nu*Laplacian(u_old). Solve
Laplacian(p)=rho/dt*div(u_star), then correct
u_new=u_star-dt/rho*grad(p). The corrected discrete divergence is zero to
solver roundoff. In these equations u denotes the velocity vector.
The periodic Poisson problem has an arbitrary constant; pressure mean is
fixed to zero. The RHS mean is zero by telescoping face fluxes (roundoff
mean is removed). FFT divides by discrete eigenvalues
-4 sin^2(pi*kx/nx)/dx^2 -4 sin^2(pi*ky/ny)/dy^2.
The zero frequency is set to zero. No continuous-wave-number substitute
is used, which is essential for compatible pressure correction.

The viscous step is explicit and first-order in time; it requires
nu*dt*(1/dx^2+1/dy^2)<=1/2. Spatial differences are second-order.
Kinematic viscosity nu is in m^2/s, density in kg/m^3, pressure in Pa.
The step accepts face velocities and returns a new FlowState; input arrays
are preserved. Pressure is the pressure of this non-incremental projection.

Verification: arbitrary velocity projection, known pressure gradient
removal, idempotence, mean velocity preservation, nonincreasing projection
energy, constant flow and sinusoidal vortex decay. For a square domain
of side L, u=sin(kx)cos(ky), v=-cos(kx)sin(ky), k=2pi/L, decays as
exp(-2 nu k^2 t) in Stokes flow. Refining dt proportionally to dx^2 gives
second-order combined convergence. This Stokes vortex has no nonlinear
Taylor-Green pressure; the demo pressure panel instead shows a separate
projection of an intentionally added gradient.

Run python -m examples.stokes2d_demo, optionally --save stokes.png.
Next: conservative nonlinear advection and independent flow benchmarks,
then wall boundary conditions. Periodic-only results must not be presented
as a validated general-purpose engineering flow calculation.
