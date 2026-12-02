"""Run with python -m examples.heat1d_demo."""

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh1d import Mesh1D
from src.solver.heat1d import solve_heat1d


def main() -> None:
    """Compare finite-volume temperatures with the analytical solution."""
    mesh = Mesh1D(1.0, 20)
    temperature = solve_heat1d(mesh, 10.0, 100.0, 0.0)
    x = np.linspace(0, mesh.length, 100)
    plt.plot(x, 100 * (1 - x / mesh.length), label="Analytical")
    plt.plot(mesh.centers, temperature, "o", label="Finite volume")
    plt.xlabel("x [m]")
    plt.ylabel("Temperature [deg C]")
    plt.title("Steady conduction: k = 10 W/(m K)")
    plt.legend()
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
