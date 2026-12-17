"""Fully developed laminar flow of a Newtonian fluid in a circular pipe."""

from dataclasses import dataclass
from math import isfinite, log10, pi

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import brentq


@dataclass(frozen=True)
class PipeFlow:
    """Pressure loss, velocities and Reynolds number, in SI units."""

    pressure_drop: float
    mean_speed: float
    max_speed: float
    reynolds: float
    radius: float

    def velocity(self, radius: NDArray[np.float64]) -> NDArray[np.float64]:
        """Evaluate axial speed at radial distances in [0, radius]."""
        return self.max_speed * (1 - (radius / self.radius)**2)


def solve_pipe_flow(length: float, diameter: float, viscosity: float,
                    density: float, flow_rate: float) -> PipeFlow:
    """Use Hagen-Poiseuille with dynamic viscosity and volumetric flow in SI."""
    for name, value in (("length", length), ("diameter", diameter),
                        ("viscosity", viscosity), ("density", density)):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive")
    if not isfinite(flow_rate) or flow_rate < 0:
        raise ValueError("flow rate must be finite and nonnegative")
    radius = diameter / 2
    mean = flow_rate / (pi * radius**2)
    reynolds = density * mean * diameter / viscosity
    if reynolds >= 2300:
        raise ValueError(f"Re = {reynolds:.0f}. Pipe flow requires Re < 2300.")
    return PipeFlow(8 * viscosity * length * mean / radius**2, mean, 2 * mean,
                    reynolds, radius)


@dataclass(frozen=True)
class PipeLosses:
    """Darcy friction factor and pressure losses in pascals."""

    reynolds: float
    mean_speed: float
    friction_factor: float
    distributed: float
    local: float
    regime: str


def solve_pipe_losses(length: float, diameter: float, viscosity: float,
                      density: float, flow_rate: float, roughness: float,
                      loss_coefficient: float) -> PipeLosses:
    """Calculate Darcy-Weisbach and local losses at a prescribed SI flow rate."""
    for value in (length, diameter, viscosity, density):
        if not isfinite(value) or value <= 0:
            raise ValueError("Length, diameter, viscosity and density must be finite and positive")
    for name, value in (("flow rate", flow_rate), ("roughness", roughness),
                        ("loss coefficient", loss_coefficient)):
        if not isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and nonnegative")
    relative = roughness / diameter
    if relative > .05:
        raise ValueError("Relative roughness must be at most 0.05")
    speed = flow_rate / (pi * (diameter/2)**2)
    reynolds = density * speed * diameter / viscosity
    if speed == 0:
        return PipeLosses(0, 0, 0, 0, 0, "No flow")
    if reynolds < 2300:
        factor = 64 / reynolds
        regime = "Laminar"
    elif reynolds < 4000:
        raise ValueError(f"Re = {reynolds:.0f}: transitional flow (2300 <= Re < 4000)")
    else:
        def colebrook(inverse_sqrt: float) -> float:
            return inverse_sqrt + 2*log10(relative/3.7 + 2.51*inverse_sqrt/reynolds)

        factor = brentq(colebrook, 1, 100)**-2
        regime = "Turbulent"
    dynamic_pressure = .5 * density * speed**2
    return PipeLosses(reynolds, speed, factor, factor*length/diameter*dynamic_pressure,
                      loss_coefficient*dynamic_pressure, regime)
