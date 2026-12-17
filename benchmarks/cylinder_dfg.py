"""Compare D2Q9 cylinder wake with the Schäfer–Turek DFG 2D-1 reference.

Run python -m benchmarks.cylinder_dfg --rows 41 82. The pressure outlet
approximates the benchmark traction outlet. Surface pressure is extrapolated
from the two nearest fluid centers, so it is sensitive to the stair-step wall.
"""

import argparse

import numpy as np

from src.solver.obstacle2d import ObstacleFlow


def run(ny, duration):
    """Return the centerline wake length, pressure difference and balance error."""
    dx = .41/ny
    nx = round(2.2/dx)
    x, y = (np.arange(nx)+.5)*dx, (np.arange(ny)+.5)*dx
    solid = (x[None, :]-.2)**2+(y[:, None]-.2)**2 < .05**2
    dt = .04*dx/.2
    solver = ObstacleFlow(solid, .04, .001*dt/dx**2)
    error = 0.
    for _ in range(int(np.ceil(duration/dt))):
        inlet, outlet, storage = solver.step()
        error = max(error, abs(inlet-outlet-storage)*dx**2/dt)
    density, u, _ = solver.fields()
    j = np.searchsorted(y, .2)
    fraction = (.2-y[j-1])/dx
    line = u[j-1]*(1-fraction)+u[j]*fraction
    crossings = np.flatnonzero((x[:-1] > .25) & (line[:-1] < 0) & (line[1:] >= 0))
    wake = float("nan")
    if crossings.size:
        k = crossings[0]
        wake = x[k]-dx*line[k]/(line[k+1]-line[k])-.25
    p = (density-1)*(dx/dt)**2/3
    centerline_p = p[j-1]*(1-fraction)+p[j]*fraction
    front = np.flatnonzero((x < .15) & ~solid[j] & ~solid[j-1])[-2:]
    rear = np.flatnonzero((x > .25) & ~solid[j] & ~solid[j-1])[:2]

    def extrapolate(indices, location):
        a, b = indices
        return centerline_p[a]+(location-x[a])*(centerline_p[b]-centerline_p[a])/dx

    return wake, extrapolate(front, .15)-extrapolate(rear, .25), error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, nargs="+", default=[41, 82])
    parser.add_argument("--time", type=float, default=10.)
    args = parser.parse_args()
    print("DFG Re=20 reference: wake length 0.0842–0.0852 m; pressure difference 0.11752 Pa")
    for n in args.rows:
        wake, pressure, error = run(n, args.time)
        print(f"Rows={n}: wake={wake:.5f} m, dp={pressure:.5f} Pa, closed balance error={error:.3e}",
              flush=True)


if __name__ == "__main__":
    main()
