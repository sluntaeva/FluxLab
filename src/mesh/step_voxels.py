"""Import one STEP solid and classify cells on a Cartesian air domain."""

from pathlib import Path

import numpy as np


def load_step_grid(path: Path, resolution: int):
    """Return solid mask and cell-center coordinates in STEP model axes (meters)."""
    try:
        import gmsh
    except (ImportError, OSError) as error:
        raise ValueError("Install the optional STEP dependency: pip install gmsh==4.15.2") from error
    if path.suffix.lower() not in {".step", ".stp"} or not path.is_file():
        raise ValueError("Choose an existing STEP or STP file")
    gmsh.initialize(interruptible=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setString("Geometry.OCCTargetUnit", "M")
        gmsh.model.add("step_airflow")
        imported = gmsh.model.occ.importShapes(str(path))
        bodies = [tag for dim, tag in imported if dim == 3]
        if len(bodies) != 1:
            raise ValueError("The STEP file must contain one closed solid")
        gmsh.model.occ.synchronize()
        tag = bodies[0]
        bounds = np.array(gmsh.model.getBoundingBox(3, tag)).reshape(2, 3)
        size = bounds[1]-bounds[0]
        if gmsh.model.occ.getMass(3, tag) <= 0 or np.any(size <= 0):
            raise ValueError("The STEP solid has no positive volume")
        dx = max(size)/resolution
        # Keep far-field dimensions proportional to the part, not to cell size.
        counts = np.ceil(size/dx + 4*resolution/3 - 1e-10).astype(int)
        origin = bounds[0]-max(size)*np.array([7/15, 2/3, 2/3])
        axes = tuple(origin[i]+dx*(np.arange(n)+.5) for i, n in enumerate(counts))
        solid = np.zeros(tuple(counts), dtype=bool)
        candidates = [np.flatnonzero((a >= lo) & (a <= hi))
                      for a, lo, hi in zip(axes, bounds[0], bounds[1], strict=True)]
        for i in candidates[0]:
            for j in candidates[1]:
                for k in candidates[2]:
                    solid[i, j, k] = gmsh.model.isInside(3, tag, [axes[0][i], axes[1][j], axes[2][k]]) > 0
        if np.count_nonzero(solid) < 8:
            raise ValueError("The grid does not resolve the solid. Increase resolution.")
        return solid, axes, dx
    except (OSError, RuntimeError) as error:
        raise ValueError(f"STEP import failed: {error}") from error
    finally:
        gmsh.finalize()
