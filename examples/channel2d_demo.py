"""No-slip channel startup and comparison with steady Poiseuille flow."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh2d import Mesh2D
from src.solver.channel2d import channel_divergence, step_channel_stokes


def main() -> None:
    """Run a driven periodic channel; optionally save plots with --save."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save")
    args = parser.parse_args()
    mesh = Mesh2D(2, 1, 16, 24)
    u, v = np.zeros((24, 16)), np.zeros((25, 16))
    nu, acceleration = .1, 1.
    dt = .2/(nu*(1/mesh.dx**2+1/mesh.dy**2))
    steps = int(np.ceil(12/dt))
    dt = 12/steps
    for _ in range(steps):
        state = step_channel_stokes(mesh, u, v, dt, nu, acceleration)
        u, v = state.u, state.v
    exact = acceleration*mesh.y_centers*(mesh.length_y-mesh.y_centers)/(2*nu)
    print(f"t=12 s: maximum profile error={np.max(abs(u.mean(axis=1)-exact)):.6e} m/s")
    print(f"Maximum divergence={np.max(abs(channel_divergence(mesh, u, v))):.3e} 1/s")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    image = axes[0].pcolormesh(mesh.x_faces, mesh.y_faces, u)
    fig.colorbar(image, ax=axes[0], label="Axial velocity [m/s]")
    axes[0].axhline(0, color="black", linewidth=3)
    axes[0].axhline(1, color="black", linewidth=3)
    axes[0].set(xlabel="x [m] (periodic)", ylabel="y [m]", title="Channel with no-slip walls")
    y = np.linspace(0, 1, 200)
    axes[1].plot(acceleration*y*(1-y)/(2*nu), y, label="Exact steady profile")
    axes[1].plot(np.r_[0, u.mean(axis=1), 0], np.r_[0, mesh.y_centers, 1], "o", label="Computed")
    axes[1].set(xlabel="Axial velocity [m/s]", ylabel="y [m]")
    axes[1].legend()
    fig.tight_layout()
    if args.save:
        fig.savefig(args.save, dpi=150)
    else:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
