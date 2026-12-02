"""Transient scalar transport: python -m examples.transient1d_demo."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh1d import Mesh1D
from src.solver.convection_diffusion1d import step_convection_diffusion1d


def main() -> None:
    """Plot the motion and spreading of an initially localized scalar pulse."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save")
    args = parser.parse_args()
    mesh = Mesh1D(1, 200)
    values = np.exp(-((mesh.centers-.25)/.07)**2)
    dt = .002
    plt.plot(mesh.centers, values, label="t=0 s")
    for step in range(1, 301):
        values = step_convection_diffusion1d(mesh, values, dt, .01, .5, 0, 0)
        if step in (50, 150, 300):
            plt.plot(mesh.centers, values, label=f"t={step*dt:g} s")
            print(f"t={step*dt:g} s: integral={np.sum(values)*mesh.dx:.6f}, "
                  f"maximum={values.max():.6f}")
    plt.xlabel("x [m]")
    plt.ylabel("Scalar phi")
    plt.title("Transient transport: u=0.5 m/s, D=0.01 m^2/s")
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
