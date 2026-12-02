"""Uniform Cartesian cell-centered mesh on a rectangular domain."""

import numpy as np

from src.mesh.mesh1d import Mesh1D


class Mesh2D:
    """Tensor product of 1D meshes; arrays use shape (ny, nx).

    Coordinates start at (0,0). Face areas assume unit out-of-plane depth.
    Reuses Mesh1D validation for lengths and integer counts.
    """

    def __init__(self, length_x: float, length_y: float, nx: int, ny: int) -> None:
        x = Mesh1D(length_x, nx)
        y = Mesh1D(length_y, ny)
        self.length_x, self.length_y = x.length, y.length
        self.nx, self.ny = x.n_cells, y.n_cells
        self.dx, self.dy = x.dx, y.dx
        self.x_faces, self.y_faces = x.faces, y.faces
        self.x_centers, self.y_centers = x.centers, y.centers
        self.X, self.Y = np.meshgrid(x.centers, y.centers)
        self.cell_volume = self.dx*self.dy
        if not np.isfinite(self.cell_volume) or self.cell_volume <= 0:
            raise ValueError("cell volume exceeds floating-point limits")
