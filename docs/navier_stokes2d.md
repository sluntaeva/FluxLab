# Periodic 2D incompressible Navier-Stokes

The new step solves du/dt = -div(u tensor u) - grad(p)/rho + nu Laplacian(u),
div(u)=0, without body forces, on the periodic MAC grid. It extends the
Stokes solver, whose API remains available. No wall, inlet or outlet is modeled.

Momentum convection uses shared centered fluxes. The x-momentum control
volume is centered on an x-face; its x-normal flux is the square of the
arithmetic mean of adjacent u values. Its y-normal flux is uv at corners,
using averages of the two neighboring u values and two neighboring v values.
The y-momentum balance uses the same corner uv flux and squared averaged v.
Flux differences telescope, preserving mean momentum. On divergence-free
periodic fields the spatial advection operator conserves discrete kinetic
energy. Time integration and viscosity can change energy; this is not a
claim of exact fully discrete energy conservation.

Three projected forward-Euler stages are combined by SSPRK3:
y1=E(y0), y2=3/4*y0+1/4*E(y1), y_new=1/3*y0+2/3*E(y2).
Each E includes viscous diffusion, conservative advection and the compatible
pressure projection. Input velocity must already be divergence-free. Smooth
velocity evolution is third-order in time and second-order in space.
The pressure returned is weighted p0/6+p1/6+2*p2/3: an approximation to
step-average pressure, not instantaneous pressure at the new time.

At every stage reject dt*(max|u|/dx+max|v|/dy+
2nu*(1/dx^2+1/dy^2)) > 0.5. This practical conservative restriction does not
replace convergence checks or guarantee stability for arbitrary unresolved
nonlinear fields. The centered scheme has no limiter or turbulence model.

Taylor-Green verification on the unit square uses k=2pi,
u=U+sin(k(x-Ut))*cos(ky)*exp(-2nu*k^2*t),
v=-cos(k(x-Ut))*sin(ky)*exp(-2nu*k^2*t),
p=rho/4*(cos(2k(x-Ut))+cos(2ky))*exp(-4nu*k^2*t).
Pressure mean is zero. U=0 verifies decay and nonlinear pressure; nonzero
U additionally verifies projected convective transport, which a stationary
vortex alone cannot test. Both velocity and pressure converge at second
order with simultaneous refinement. Tests also check momentum balance,
spatial kinetic-energy identity, constant flow, divergence and invalid steps.

Run python -m examples.navier_stokes2d_demo, optionally --save flow.png.
Next work: wall boundary conditions and independent channel/cavity benchmarks.
