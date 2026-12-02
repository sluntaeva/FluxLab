# Uniform one-dimensional mesh

For a domain [0, L] with L > 0 and a positive integer N, divide the
interval into N control volumes of width dx = L / N.
The N + 1 faces have coordinates x_f[i] = i dx (i = 0, ..., N).
The N cell centers have coordinates x_c[i] = (i + 1/2) dx
(i = 0, ..., N - 1). The first and last faces are 0 and L.
For N = 1, the only center is L / 2.

## Finite-volume interpretation

Integrating a conservation law over each control volume turns a spatial
flux divergence into the difference between outgoing and incoming face
fluxes. Adjacent cells share a face, so their internal flux contributions
cancel when balances are summed. In 1D with unit cross-sectional area,
the volume is dx; with constant area A it is A dx. Cell-centered unknowns
may represent volume averages. This module supplies geometry only; it
does not compute fluxes, boundary conditions, or a physical solution.

## API and numerical limits

`Mesh1D(length, n_cells)` exposes `length`, `n_cells`, `dx`, `faces`, and
`centers`. Length must be a positive finite real number; n_cells must
have integer type and be positive (2.0 is rejected). Booleans are rejected.
Wrong types raise TypeError and invalid values raise ValueError.
A cell width that underflows to zero is rejected. Coordinates use NumPy
float64; formulas hold to floating-point rounding precision. Available
memory limits the number of cells. Treat geometry attributes as read-only.

Tests verify analytic coordinates, widths, total domain length, center
placement, single-cell behavior, and invalid inputs.
