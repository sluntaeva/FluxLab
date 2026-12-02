"""Verify 2D diffusion against a sinusoidal manufactured solution."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh2d import Mesh2D
from src.solver.diffusion2d import solve_diffusion2d


def main() -> None:
    """Plot the solution and error; optionally save with --save path.png."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save")
    args = parser.parse_args()
    for n in (10, 20, 40):
        mesh = Mesh2D(1, 1, n, n)
        exact = np.sin(np.pi*mesh.X)*np.sin(np.pi*mesh.Y)
        values = solve_diffusion2d(mesh, 1, 0, 0, 0, 0, 2*np.pi**2*exact)
        print(f"{n}x{n}: maximum error={np.max(abs(values-exact)):.6e}")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, field, title in zip(axes, (values, values-exact),
                               ("Scalar phi", "Numerical - exact"), strict=True):
        image = ax.pcolormesh(mesh.x_faces, mesh.y_faces, field, shading="flat")
        fig.colorbar(image, ax=ax)
        ax.set(xlabel="x [m]", ylabel="y [m]", title=title, aspect="equal")
    fig.tight_layout()
    if args.save:
        fig.savefig(args.save, dpi=150)
    else:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
