"""Run a steady one-dimensional heat conduction calculation."""

import numpy as np

from src.mesh.mesh1d import Mesh1D
from src.solver.heat1d import solve_heat1d


def main() -> None:
    """Print temperatures and analytical error for a one-meter rod."""
    mesh = Mesh1D(1.0, 5)
    temperature = solve_heat1d(mesh, 10.0, 100.0, 0.0)
    exact = 100.0 * (1 - mesh.centers / mesh.length)
    print("Steady conduction: L=1 m, k=10 W/(m K), ends=100 and 0 deg C")
    for x, value in zip(mesh.centers, temperature, strict=True):
        print(f"x={x:.3f} m: T={value:.6f} deg C")
    print(f"Maximum analytical error: {np.max(np.abs(temperature - exact)):.3e}")


if __name__ == "__main__":
    main()
