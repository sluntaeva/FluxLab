"""Re=100 cavity benchmark against Ghia et al. (1982), Tables I and II.

Primary reference: Journal of Computational Physics 48, 387-411,
https://doi.org/10.1016/0021-9991(82)90058-4, pp. 398-399.
The tabulated dimensionless velocities below were transcribed from the paper.
Run from the root with python -m benchmarks.cavity_ghia [--save path.png].
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.mesh.mesh2d import Mesh2D
from src.solver.cavity2d import cavity_divergence, step_cavity2d

Y = np.array([0, .0547, .0625, .0703, .1016, .1719, .2813, .4531,
              .5, .6172, .7344, .8516, .9531, .9609, .9688, .9766, 1])
U = np.array([0, -.03717, -.04192, -.04775, -.06434, -.10150, -.15662,
              -.21090, -.20581, -.13641, .00332, .23151, .68717, .73722,
              .78871, .84123, 1])
X = np.array([0, .0625, .0703, .0781, .0938, .1563, .2266, .2344,
              .5, .8047, .8594, .9063, .9453, .9531, .9609, .9688, 1])
V = np.array([0, .09233, .10091, .10890, .12317, .16077, .17507, .17527,
              .05454, -.24533, -.22445, -.16914, -.10313, -.08864, -.07391, -.05906, 0])


def run(n=32, end=25.):
    """Integrate startup, then compare both centerline profiles and stationarity."""
    mesh = Mesh2D(1, 1, n, n)
    u, v = np.zeros((n, n+1)), np.zeros((n+1, n))
    steps = int(np.ceil(end*(2*n+4*.01*n*n)/.3))
    dt = end/steps
    for _ in range(steps):
        previous_u, previous_v = u, v
        state = step_cavity2d(mesh, u, v, dt, .01)
        u, v = state.u, state.v
    uline = np.array([np.interp(.5, mesh.x_faces, row) for row in u])
    vline = np.array([np.interp(.5, mesh.y_faces, column) for column in v.T])
    error_u = np.max(abs(np.interp(Y, np.r_[0, mesh.y_centers, 1], np.r_[0, uline, 1])-U))
    error_v = np.max(abs(np.interp(X, np.r_[0, mesh.x_centers, 1], np.r_[0, vline, 0])-V))
    rate = max(np.max(abs(u-previous_u)), np.max(abs(v-previous_v)))/dt
    div = np.max(abs(cavity_divergence(mesh, u, v)))
    return mesh, uline, vline, float(error_u), float(error_v), float(rate), float(div)


def main():
    """Print reproducible errors and plot both centerline comparisons."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save")
    parser.add_argument("--grids", type=int, nargs="+", default=[16, 32])
    args = parser.parse_args()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(U, Y, "ko", label="Ghia 1982, Re=100")
    axes[1].plot(X, V, "ko", label="Ghia 1982, Re=100")
    previous = None
    for n in args.grids:
        mesh, ul, vl, eu, ev, rate, div = run(n)
        print(f"N={n}: max u error={eu:.6e}, max v error={ev:.6e}, "
              f"velocity change/dt={rate:.3e}, divergence={div:.3e}")
        current = (np.interp(Y, np.r_[0, mesh.y_centers, 1], np.r_[0, ul, 1]),
                   np.interp(X, np.r_[0, mesh.x_centers, 1], np.r_[0, vl, 0]))
        if previous is not None:
            difference = max(np.max(abs(current[0]-previous[0])), np.max(abs(current[1]-previous[1])))
            print(f"  Change from previous grid at reference positions: {difference:.6e}")
        previous = current
        axes[0].plot(np.r_[0, ul, 1], np.r_[0, mesh.y_centers, 1], label=f"FluxLab {n}x{n}")
        axes[1].plot(np.r_[0, mesh.x_centers, 1], np.r_[0, vl, 0], label=f"FluxLab {n}x{n}")
    axes[0].set(xlabel="u/U at x/L=0.5", ylabel="y/L")
    axes[1].set(xlabel="x/L", ylabel="v/U at y/L=0.5")
    for ax in axes:
        ax.legend()
        ax.grid(alpha=.3)
    fig.tight_layout()
    if args.save:
        fig.savefig(args.save, dpi=150)
    else:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
