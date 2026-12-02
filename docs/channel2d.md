# No-slip channel verification

A separate channel solver adds stationary walls at y=0,H and periodic x.
This stage solves unsteady linear Stokes equations with axial acceleration g,
not nonlinear wall-bounded Navier-Stokes. Fully developed plane Poiseuille
flow has zero nonlinear advection, making it a useful first wall benchmark.

u is (ny,nx) on west faces; v is (ny+1,nx) on south faces including both
walls. Pressure is (ny,nx). Wall v is exactly zero. Tangential no-slip u=0
is imposed by odd ghost values, so the interpolated wall velocity vanishes.
Pressure uses zero normal gradient at walls, preserving impermeability.
FFT in x and DCT-II in y invert the compatible discrete pressure Laplacian;
the zero pressure mode is fixed to zero. Driving is a body acceleration,
not a nonperiodic pressure field: equivalent mean dp/dx=-rho*g. Reported
pressure is only the periodic perturbation, not that mean pressure drop.

Viscosity is kinematic [m^2/s], acceleration [m/s^2]. The explicit viscous
step uses dt*nu*(1/dx^2+1/dy^2)<=0.25, a conservative stability restriction.
The exact steady axial velocity is u(y)=g*y*(H-y)/(2nu).
The half-cell odd-ghost treatment yields the discrete steady profile
u_h(y_j)=u(y_j)+g*dy^2/(8nu), hence second-order error. Tests verify this
error and independently integrate startup from rest to its steady limit.
Projection tests verify pressure recovery, wall impermeability and div=0.

Run python -m examples.channel2d_demo; use --save channel.png to export.
The diagram displays no-slip walls and computed/exact velocity profiles.
The general periodic Navier-Stokes solver remains available separately.
Next: a minimal GUI for these verified examples; extending nonlinear flow
to walls will need its own advection and boundary benchmarks.
