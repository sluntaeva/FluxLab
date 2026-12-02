"""Compare temperature/flux and insulated boundary conditions."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh1d import Mesh1D
from src.solver.heat1d import HeatFluxBC, TemperatureBC, solve_heat1d_bc


def main() -> None:
    """Plot exact and computed profiles, or save with --save path.png."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save")
    args = parser.parse_args()
    mesh = Mesh1D(1, 20)
    x = np.linspace(0, 1, 100)
    for flux in (0, 500):
        values = solve_heat1d_bc(mesh, 10, TemperatureBC(100), HeatFluxBC(flux))
        plt.plot(x, 100-flux*x/10, label=f"Exact: outward right flux {flux} W/m^2")
        plt.plot(mesh.centers, values, "o")
        print(f"Right outward flux={flux} W/m^2: center temperatures "
              f"{values[0]:.3f} to {values[-1]:.3f} deg C")
    plt.xlabel("x [m]")
    plt.ylabel("Temperature [deg C]")
    plt.legend()
    plt.tight_layout()
    if args.save:
        plt.savefig(args.save, dpi=150)
    else:
        plt.show()
    plt.close()


if __name__ == "__main__":
    main()
