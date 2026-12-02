"""Periodic Taylor-Green vortex: velocity, pressure and analytic errors."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh2d import Mesh2D
from src.solver.incompressible2d import divergence, step_navier_stokes2d


def main() -> None:
    """Run the nonlinear solver; optionally save plots with --save path.png."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save")
    args = parser.parse_args()
    mesh = Mesh2D(1, 1, 32, 32)
    xu, yu = np.meshgrid(mesh.x_faces[:-1], mesh.y_centers)
    xv, yv = np.meshgrid(mesh.x_centers, mesh.y_faces[:-1])
    u0 = np.sin(2*np.pi*xu)*np.cos(2*np.pi*yu)
    v0 = -np.cos(2*np.pi*xv)*np.sin(2*np.pi*yv)
    u, v = u0.copy(), v0.copy()
    dt, nu, steps = .001, .01, 200
    for _ in range(steps):
        state = step_navier_stokes2d(mesh, u, v, dt, nu)
        u, v = state.u, state.v
    time = steps*dt
    decay = np.exp(-8*np.pi**2*nu*time)
    exact_pressure = .25*(np.cos(4*np.pi*mesh.X)+np.cos(4*np.pi*mesh.Y))
    exact_pressure *= np.exp(-16*np.pi**2*nu*(time-dt/2))
    print(f"t={time:g} s: velocity error={max(np.max(abs(u-u0*decay)), np.max(abs(v-v0*decay))):.6e} m/s")
    print(f"Step-average pressure error vs midpoint exact={np.max(abs(state.pressure-exact_pressure)):.6e} Pa")
    print(f"Maximum divergence={np.max(abs(divergence(mesh, u, v))):.3e} 1/s")
    uc, vc = .5*(u+np.roll(u, -1, axis=1)), .5*(v+np.roll(v, -1, axis=0))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    speed = axes[0].pcolormesh(mesh.x_faces, mesh.y_faces, np.hypot(uc, vc))
    fig.colorbar(speed, ax=axes[0], label="Speed [m/s]")
    axes[0].streamplot(mesh.x_centers, mesh.y_centers, uc, vc, color="white", density=.8)
    pressure = axes[1].pcolormesh(mesh.x_faces, mesh.y_faces, state.pressure)
    fig.colorbar(pressure, ax=axes[1], label="Step-average pressure [Pa]")
    axes[0].set_title(f"Taylor-Green vortex at t={time:g} s")
    axes[1].set_title("Nonlinear pressure")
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
