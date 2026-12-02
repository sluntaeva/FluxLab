# Cartesian mesh and stationary diffusion in 2D

Mesh2D(Lx, Ly, nx, ny) is the tensor product of two uniform 1D meshes.
Arrays use (ny,nx), flat index j*nx+i. Centers are ((i+1/2)dx,(j+1/2)dy),
cell volume is dx*dy for unit out-of-plane depth. Face areas are dy for
x-normal faces and dx for y-normal faces.

The equation is -div(D grad(phi))=s with constant positive D. Integrating
over each cell gives the sum of outward diffusive face flows = s*dx*dy.
Interior conductances are gx=D*dy/dx and gy=D*dx/dy. Each shared face
contributes g*(phi_P-phi_N), which cancels in the neighboring cell.
At a prescribed-value boundary the center-to-face distance is halved,
so the contribution is 2g*(phi_P-phi_boundary). The positive diagonal,
negative neighbor coefficients form a sparse five-point system.
SciPy CSR assembly and a sparse direct solver avoid a dense global matrix.

solve_diffusion2d returns (ny,nx) cell values. Boundary values may be scalars
or arrays at side face centers: (ny,) left/right and (nx,) bottom/top.
Source may be scalar or (ny,nx); it is source density, not cell-integrated.
This initial 2D solver supports Dirichlet boundaries only. Units depend on
the scalar: for temperature use D=k [W/(m K)] and source [W/m^3].
Corner boundary values need not be explicitly assigned; no cell lies at a corner.

Verification includes affine fields on rectangular and single-row/column
meshes, local and global flux balance, and second-order convergence for
phi=sin(pi*x/Lx)sin(pi*y/Ly), s=D*pi^2*(1/Lx^2+1/Ly^2)*phi.
The demo uses analytic source values sampled at cell centers (midpoint rule).
This is scalar diffusion, not a velocity-pressure or Navier-Stokes solver.

Run python -m examples.diffusion2d_demo, optionally --save diffusion2d.png.
