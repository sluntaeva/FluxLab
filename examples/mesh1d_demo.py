"""Plot control volumes: run python -m examples.mesh1d_demo."""

import matplotlib.pyplot as plt

from src.mesh.mesh1d import Mesh1D


def main() -> None:
    """Display faces, centers, and control-volume widths."""
    mesh = Mesh1D(1.0, 5)
    fig, ax = plt.subplots(figsize=(10, 3))
    ax.vlines(mesh.faces, -0.15, 0.15, color="tab:blue", label="Faces")
    ax.scatter(mesh.centers, [0] * mesh.n_cells, color="tab:red", label="Centers")
    for left, right, center in zip(
        mesh.faces[:-1], mesh.faces[1:], mesh.centers, strict=True
    ):
        ax.annotate("", (left, -0.23), (right, -0.23),
                    arrowprops={"arrowstyle": "<->"})
        ax.text(center, -0.35, f"dx = {mesh.dx:g}", ha="center")
    ax.set(xlabel="x", ylim=(-0.5, 0.4), title="Uniform 1D control volumes")
    ax.set_yticks([])
    ax.legend()
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
