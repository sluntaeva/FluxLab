"""Experimental D3Q19 BGK flow with bounce-back on solid voxels."""

from itertools import product

import numpy as np

DIRECTIONS = tuple(c for c in product((-1, 0, 1), repeat=3) if sum(map(abs, c)) <= 2)
WEIGHTS = np.array([((1/3, 1/18, 1/36)[sum(map(abs, c))]) for c in DIRECTIONS])
OPPOSITE = [DIRECTIONS.index(tuple(-v for v in c)) for c in DIRECTIONS]


X_PLUS = [i for i, c in enumerate(DIRECTIONS) if c[0] > 0]
X_MINUS = [i for i, c in enumerate(DIRECTIONS) if c[0] < 0]


class Airflow3D:
    """Velocity inlet, density outlet and periodic transverse boundaries."""

    lattice_speed = .04
    air_density = 1.204
    air_viscosity = 1.5e-5

    def __init__(self, solid: np.ndarray, spacing: float, speed: float):
        if np.any(solid[[0, -1]]):
            raise ValueError("The inlet and outlet planes must contain only fluid")
        self.solid = solid
        self.scale = speed/self.lattice_speed
        self.dt = spacing/self.scale
        self.mass_scale = self.air_density*spacing**3
        self.mass_balance = None
        self.tau = .5+3*self.air_viscosity/(spacing*self.scale)
        if not .53 <= self.tau <= 2:
            low = .08*self.air_viscosity/spacing
            high = 4*self.air_viscosity/spacing
            raise ValueError(f"Choose an inlet speed between {low:.4g} and {high:.4g} m/s for this grid")
        self.fluid = ~solid
        self.blocked = [np.roll(solid, tuple(-v for v in c), axis=(0, 1, 2)) & self.fluid
                        for c in DIRECTIONS]
        u = np.zeros((3, *solid.shape))
        u[0, self.fluid] = self.lattice_speed
        self.f = self.equilibrium(np.ones(solid.shape), u)

    @staticmethod
    def equilibrium(rho, velocity):
        norm = np.sum(velocity*velocity, axis=0)
        populations = []
        for (x, y, z), weight in zip(DIRECTIONS, WEIGHTS, strict=True):
            dot = x*velocity[0]+y*velocity[1]+z*velocity[2]
            populations.append(weight*rho*(1+3*dot+4.5*dot**2-1.5*norm))
        return np.stack(populations)

    @staticmethod
    def moments(populations):
        rho = populations.sum(axis=0)
        momentum = np.einsum("ik,i...->k...", DIRECTIONS, populations, optimize=False)
        return rho, momentum/rho

    def step(self):
        """Stream only within the domain; replace end planes with open BCs."""
        rho, velocity = self.moments(self.f)
        post = self.f+(self.equilibrium(rho, velocity)-self.f)/self.tau
        f = np.empty_like(post)
        for i, direction in enumerate(DIRECTIONS):
            streamed = np.roll(np.where(self.blocked[i] | self.solid, 0, post[i]),
                               direction, axis=(0, 1, 2))
            f[i] = streamed
        # Discard x-wrap before imposing end-plane conditions. On each end,
        # count the outgoing populations and the signed reconstruction change.
        escaped_inlet = post[X_MINUS, 0].sum()
        escaped_outlet = post[X_PLUS, -1].sum()
        f[X_PLUS, 0] = 0
        f[X_MINUS, -1] = 0
        for i, opposite in enumerate(OPPOSITE):
            mask = self.blocked[i]
            f[opposite, mask] = post[i, mask]
        f[:, self.solid] = WEIGHTS[:, None]
        inlet_rho, _ = self.moments(f[:, 1])
        inlet_velocity = np.zeros_like(velocity[:, 0])
        inlet_velocity[0] = self.lattice_speed
        _, outlet_velocity = self.moments(f[:, -2])
        inlet = self.equilibrium(inlet_rho, inlet_velocity)
        outlet = self.equilibrium(np.ones_like(inlet_rho), outlet_velocity)
        entry = (inlet-f[:, 0]).sum()-escaped_inlet
        exit_ = escaped_outlet-(outlet-f[:, -1]).sum()
        f[:, 0], f[:, -1] = inlet, outlet
        if not np.all(np.isfinite(f)) or np.any(f.sum(axis=0) <= 0):
            raise ValueError("Flow became unstable. Check the grid and inlet speed.")
        storage = (f-self.f).sum()
        rate = self.mass_scale/self.dt
        self.mass_balance = (float(entry*rate), float(exit_*rate), float(storage*rate))
        self.f = f

    def fields(self):
        rho, velocity = self.moments(self.f)
        velocity[:, self.solid] = 0
        pressure = (rho-1)*self.air_density*self.scale**2/3
        flux = (rho[[0, -1]]*velocity[0, [0, -1]]).sum(axis=(1, 2))
        mismatch = abs(flux[0]-flux[1])/abs(flux[0])
        return velocity*self.scale, pressure, float(mismatch)
