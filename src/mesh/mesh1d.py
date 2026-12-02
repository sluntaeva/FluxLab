"""Uniform one-dimensional finite-volume meshes."""

from numbers import Integral, Real

import numpy as np
from numpy.typing import NDArray


class Mesh1D:
    """Partition [0, length] into n_cells equal control volumes.

    Parameters must be a positive finite real length and a positive integer
    cell count. Booleans are rejected. Coordinates are measured from zero.
    """

    def __init__(self, length: float, n_cells: int) -> None:
        if isinstance(length, bool) or not isinstance(length, Real):
            raise TypeError("length must be a real number")
        if not np.isfinite(length) or length <= 0:
            raise ValueError("length must be positive and finite")
        if isinstance(n_cells, bool) or not isinstance(n_cells, Integral):
            raise TypeError("n_cells must be an integer")
        if n_cells <= 0:
            raise ValueError("n_cells must be positive")
        self.length = float(length)
        self.n_cells = int(n_cells)
        self.dx = self.length / self.n_cells
        if self.dx == 0:
            raise ValueError("cell size underflows floating-point precision")
        self.faces: NDArray[np.float64] = np.linspace(
            0.0, self.length, self.n_cells + 1
        )
        self.centers: NDArray[np.float64] = (
            self.faces[:-1] + 0.5 * np.diff(self.faces)
        )
