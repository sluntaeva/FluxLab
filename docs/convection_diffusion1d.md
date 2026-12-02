# Steady one-dimensional scalar transport

The equation is dJ/dx=0, J=u phi - D dphi/dx, with constant velocity u,
positive diffusivity D and prescribed face values phiL and phiR.
D has units m^2/s and u m/s. This models a passive scalar at constant
density, not a velocity/pressure or Navier-Stokes solution.

Integrating over each control volume gives Je-Jw=0. Interior faces use
J=(D/dx+max(u,0))*phi_left + (-D/dx+min(u,0))*phi_right.
This is first-order upwind advection with centered diffusion. At boundary
faces diffusion uses dx/2; advection uses the boundary value at inflow and
the adjacent cell at outflow. Both contributions use a single shared flux,
so adjacent balances cancel exactly. A tridiagonal system is solved in O(N)
storage. No dense matrix or global calculation state is used.

The analytical solution is
phi(x)=phiL+(phiR-phiL)*(exp(Pe*x/L)-1)/(exp(Pe)-1), Pe=uL/D.
For u=0 this becomes a linear profile. The implementation rewrites the
positive-Pe expression with negative exponents to avoid exponential overflow.
Upwind is bounded but numerically diffusive; it converges at first order
for smooth advective profiles. Strong boundary layers require a fine mesh:
cell Peclet number |u|dx/D measures transport relative to diffusion.
Zero diffusivity, variable coefficients, sources and transient flow are
outside the scope of this module.

Tests verify the diffusion limit, analytic convergence in both directions,
constant solutions, reflection symmetry, boundedness at high Peclet number,
and equality of every numerical face flux including boundary faces.

Run `python -m examples.convection_diffusion1d_demo`, optionally with
`--velocity -2` or `--save transport.png`. Existing demos remain available.
