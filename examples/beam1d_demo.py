"""Beam diagrams: python -m examples.beam1d_demo [--save path.png]."""

import argparse

import matplotlib.pyplot as plt
import numpy as np

from src.solver.beam1d import solve_beam, tube_properties


def main() -> None:
    """Plot the 2 m steel tube carrying 100 kg at midspan."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", help="Save the plot instead of opening a window")
    for side, default in (("left", "pin"), ("right", "roller")):
        parser.add_argument(f"--{side}", choices=("pin", "roller", "fixed", "free"),
                            default=default)
    args = parser.parse_args()
    area, inertia = tube_properties(0.04, 0.06, 0.003)
    q = area * 7850 * 9.81
    beam = solve_beam(2.0, 200e9, inertia, ((1.0, 981.0),), q,
                      left_support=args.left, right_support=args.right)
    print(f"Support reactions: {beam.reaction_left:.3f}, {beam.reaction_right:.3f} N")
    print(f"Support moments: {beam.moment_left:.3f}, {beam.moment_right:.3f} N m")
    print(f"Maximum |moment|: {np.max(np.abs(beam.moment)):.3f} N m")
    print(f"Maximum |stress|: {np.max(np.abs(beam.moment))*0.03/inertia/1e6:.3f} MPa")
    print(f"Maximum sampled |rotation|: {np.max(np.abs(beam.rotation))*180/np.pi:.4f} deg")
    print(f"Maximum sampled |deflection|: {np.max(np.abs(beam.deflection))*1000:.4f} mm")
    fig, axes = plt.subplots(5, 1, figsize=(10, 12), sharex=True)
    axes[0].plot([0, 2], [q, q], label=f"Self weight: {q:.2f} N/m")
    axes[0].legend(loc="upper right")
    axes[0].set_ylabel("q [N/m]")
    force_axis = axes[0].twinx()
    force_axis.vlines(1, 0, 981, color="tab:red")
    force_axis.plot(1, 981, "rv")
    force_axis.set_ylabel("Point force [N]", color="tab:red")
    force_axis.set_ylim(0, 1300)
    for ax, values, label in zip(axes[1:],
            (beam.shear, beam.moment, beam.rotation*180/np.pi, beam.deflection*1000),
            ("V [N]", "M [N m]", "Rotation [deg]", "Deflection [mm]"), strict=True):
        if label == "V [N]":
            # Duplicate the force location to draw the exact shear jump.
            idx = np.searchsorted(beam.x, 1.0)
            xx = np.insert(beam.x, idx, 1.0)
            yy = np.insert(values, idx, values[idx] + 981)
            ax.plot(xx, yy)
        else:
            ax.plot(beam.x, values)
        ax.set_ylabel(label)
        ax.axhline(0, color="black", linewidth=0.5)
        ax.grid(alpha=0.3)
    axes[-1].invert_yaxis()
    axes[-1].set_xlabel("x [m]")
    fig.suptitle(f"{args.left} / {args.right}: steel tube 60 x 40 x 3 mm; L=2 m; 100 kg")
    fig.tight_layout()
    if args.save:
        fig.savefig(args.save, dpi=150)
    else:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
