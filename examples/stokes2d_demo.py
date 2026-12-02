"""Periodic viscous vortex decay and a pressure-projection diagnostic."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh2d import Mesh2D
from src.solver.incompressible2d import divergence, project_velocity, step_stokes2d


def main() -> None:
    """Plot flow speed and streamlines; optionally save with --save path.png."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save")
    args = parser.parse_args()
    mesh = Mesh2D(1, 1, 32, 32)
    xu, yu = np.meshgrid(mesh.x_faces[:-1], mesh.y_centers)
    xv, yv = np.meshgrid(mesh.x_centers, mesh.y_faces[:-1])
    u = np.sin(2*np.pi*xu)*np.cos(2*np.pi*yu)
    v = -np.cos(2*np.pi*xv)*np.sin(2*np.pi*yv)
    # Add a known gradient, then verify the projection removes it.
    seed = .1*np.cos(2*np.pi*mesh.X)*np.cos(2*np.pi*mesh.Y)
    gx = (seed-np.roll(seed, 1, axis=1))/mesh.dx
    gy = (seed-np.roll(seed, 1, axis=0))/mesh.dy
    print(f"Before projection: max divergence={np.max(abs(divergence(mesh, u+gx, v+gy))):.3e}")
    projected = project_velocity(mesh, u+gx, v+gy, 1)
    print(f"After projection: max divergence={np.max(abs(divergence(mesh, projected.u, projected.v))):.3e}")
    initial_u, initial_v = u.copy(), v.copy()
    dt, nu, steps = .002, .01, 100
    for _ in range(steps):
        state = step_stokes2d(mesh, u, v, dt, nu)
        u, v = state.u, state.v
    decay = np.exp(-8*np.pi**2*nu*dt*steps)
    error = max(np.max(abs(u-initial_u*decay)), np.max(abs(v-initial_v*decay)))
    print(f"t={dt*steps:g} s: max velocity error vs exact Stokes decay={error:.3e} m/s")
    uc, vc = .5*(u+np.roll(u, -1, axis=1)), .5*(v+np.roll(v, -1, axis=0))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    image = axes[0].pcolormesh(mesh.x_faces, mesh.y_faces, np.hypot(uc, vc))
    fig.colorbar(image, ax=axes[0], label="Speed [m/s]")
    axes[0].streamplot(mesh.x_centers, mesh.y_centers, uc, vc, color="white", density=.8)
    axes[0].set_title(f"Stokes vortices at t={dt*steps:g} s")
    image = axes[1].pcolormesh(mesh.x_faces, mesh.y_faces, projected.pressure)
    fig.colorbar(image, ax=axes[1], label="Projection pressure [Pa]")
    axes[1].set_title("Pressure removing the added gradient")
    for ax in axes:
        ax.set(xlabel="x [m]", ylabel="y [m]", aspect="equal")
    fig.tight_layout()
    if args.save:
        fig.savefig(args.save, dpi=150)
    else:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
