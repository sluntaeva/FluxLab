"""Compare upwind transport with an exact convection-diffusion profile."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh1d import Mesh1D
from src.solver.convection_diffusion1d import (
    analytical_profile,
    solve_convection_diffusion1d,
)


def main() -> None:
    """Plot several mesh resolutions; accept --velocity and --save."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--velocity", type=float, default=2.0)
    parser.add_argument("--save")
    args = parser.parse_args()
    u = args.velocity
    x = np.linspace(0, 1, 501)
    plt.plot(x, analytical_profile(x, 1, .2, u, 0, 1), "k-", label="Exact")
    for n in (20, 80, 320):
        mesh = Mesh1D(1, n)
        values = solve_convection_diffusion1d(mesh, .2, u, 0, 1)
        exact = analytical_profile(mesh.centers, 1, .2, u, 0, 1)
        print(f"N={n}: mean absolute error={np.mean(np.abs(values-exact)):.6e}")
        plt.plot(mesh.centers, values, label=f"Upwind N={n}")
    plt.xlabel("x [m]")
    plt.ylabel("Scalar phi")
    plt.title(f"Steady convection-diffusion: u={u:g} m/s, D=0.2 m^2/s")
    plt.legend()
    plt.grid(alpha=.3)
    plt.tight_layout()
    if args.save:
        plt.savefig(args.save, dpi=150)
    else:
        plt.show()
    plt.close()


if __name__ == "__main__":
    main()
