"""Measure transient and grid sensitivity for the same STEP sphere in SI units."""

import argparse
from pathlib import Path

import numpy as np

from src.mesh.step_voxels import load_step_grid
from src.solver.airflow3d import Airflow3D


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path)
    args = parser.parse_args()
    speed = .0027
    for n in (9, 12, 15):
        solid, _, dx = load_step_grid(args.step, n)
        solver = Airflow3D(solid, dx, speed)
        targets = {round(t/solver.dt) for t in (400/27, 800/27)}
        error = 0.
        for step in range(1, max(targets)+1):
            solver.step()
            inlet, outlet, storage = solver.mass_balance
            error = max(error, abs(inlet-outlet-storage))
            if step in targets:
                velocity, _, mismatch = solver.fields()
                maximum = np.linalg.norm(velocity, axis=0).max()
                print(f"N={n}, grid={solid.shape}, t={step*solver.dt:.3f}s: "
                      f"endpoint={mismatch:.3%}, boundary={(inlet-outlet)/inlet:+.3%}, "
                      f"storage={storage/inlet:+.3%}, residual={error:.2e} kg/s, "
                      f"Umax={maximum:.6f} m/s", flush=True)


if __name__ == "__main__":
    main()
