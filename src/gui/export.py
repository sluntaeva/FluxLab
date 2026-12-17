"""Export plotted cell-center result fields to an explicit CSV schema."""

import os
import tempfile
from pathlib import Path

import numpy as np


def export_csv(path: str | Path, result: dict) -> None:
    """Atomically save SI coordinates and applicable fields; no invented zeros.

    Velocities are interpolated to cell centers. Pressure is the zero-mean
    step-average projection pressure, not an absolute pressure measurement.
    """
    kind = result["kind"]
    if kind == "obstacle":
        mesh = result["mesh"]
        active = ~result["solid"]
        header = "x_m,y_m,u_m_per_s,v_m_per_s,gauge_pressure_Pa"
        matrix = np.column_stack([field[active] for field in
                                  (mesh.X, mesh.Y, result["u"], result["v"], result["pressure"])])
    elif kind == "pipe_series":
        header = "section,straight_pipe_Pa,fittings_Pa,total_loss_Pa,mean_speed_m_per_s,Re"
        matrix = result["field"]
    elif kind == "pump_point":
        header = "operating_flow_L_per_min,operating_head_m,estimated_shaft_power_W"
        matrix = result["field"][None, :]
    elif kind == "pump":
        header = ("straight_pipe_Pa,fittings_Pa,static_Pa,net_Pa,required_head_m,"
                  "hydraulic_power_W,shaft_power_W")
        matrix = np.array([np.r_[result["field"], result["head"],
                                 result["hydraulic_power"], result["shaft_power"]]])
    elif kind == "pipe_losses":
        header = "straight_pipe_Pa,fittings_Pa,total_Pa"
        matrix = result["field"][None, :]
    elif kind == "pipe":
        header = "radius_m,axial_speed_m_per_s"
        matrix = np.column_stack((result["x"], result["field"]))
    elif kind == "heat":
        header = "x_m,temperature_C"
        matrix = np.column_stack((result["x"], result["field"]))
    else:
        mesh = result["mesh"]
        if kind == "diffusion":
            header = "x_m,y_m,temperature_C"
            fields = (mesh.X, mesh.Y, result["field"])
        else:
            header = "x_m,y_m,u_m_per_s,v_m_per_s,pressure_step_average_Pa"
            fields = (mesh.X, mesh.Y, result["u"], result["v"], result["pressure"])
        matrix = np.column_stack([field.ravel() for field in fields])
    if not np.all(np.isfinite(matrix)):
        raise ValueError("Cannot export nonfinite results")
    target, temporary = Path(path), None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                dir=target.parent, prefix=".fluxlab-csv-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            np.savetxt(handle, matrix, delimiter=",", header=header, comments="", fmt="%.16g")
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
